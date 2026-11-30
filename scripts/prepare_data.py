#!/usr/bin/env python3
"""Reproduce the M6 housing analysis using only Python's standard library."""
import csv, json, math, hashlib
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw/kaggle_cost_of_living_2022.csv'
COLS=ROOT/'data/raw/kaggle_columns_2022.csv'
OUT=ROOT/'public/data'; OUT.mkdir(parents=True,exist_ok=True)
# Map coordinates come from scripts/geocode_cities.py (GeoNames, CC BY 4.0); they do not alter any indicator.
COORDS={r['id']:r for r in csv.DictReader((ROOT/'data/reference/city_coords.csv').open())}
lookup={r['kaggle_column']:r['column'] for r in csv.DictReader(COLS.open())}
fields={'rent_c':'x48','rent_o':'x49','price_m2_c':'x52','price_m2_o':'x53','salary':'x54'}
raw=list(csv.DictReader(RAW.open(encoding='utf-8-sig')))
def number(v):
    try:
        n=float(v)
        return n if math.isfinite(n) and n>0 else None
    except (TypeError, ValueError): return None
def quantile(values,p):
    a=sorted(values); x=(len(a)-1)*p; lo=math.floor(x); hi=math.ceil(x)
    return a[lo]+(a[hi]-a[lo])*(x-lo)
quality=[r for r in raw if r['data_quality'].strip()=='1']
keys=[(r['country'].strip(),r['city'].strip()) for r in quality]
assert len(keys)==len(set(keys)), 'Duplicate country/city identifiers require review'
cities=[]; excluded=Counter()
for r in quality:
    d={k:number(r[lookup[v]]) for k,v in fields.items()}
    for k,v in d.items():
        if v is None: excluded[k]+=1
    d.update(city=r['city'].strip(),country=r['country'].strip())
    d['id']=d['country']+'|'+d['city']
    d['rent_burden']=100*d['rent_c']/d['salary'] if d['rent_c'] and d['salary'] else None
    d['rent_outside_burden']=100*d['rent_o']/d['salary'] if d['rent_o'] and d['salary'] else None
    d['purchase_multiple']=90*d['price_m2_c']/(12*d['salary']) if d['price_m2_c'] and d['salary'] else None
    d['rent_reduction_pct']=100*(1-d['rent_o']/d['rent_c']) if d['rent_o'] and d['rent_c'] else None
    geo=COORDS.get(d['id'])
    d.update(lat=float(geo['lat']) if geo else None,lon=float(geo['lon']) if geo else None,iso_n3=geo['iso_n3'] if geo else None)
    cities.append(d)
matched=[d for d in cities if d['rent_burden'] is not None and d['purchase_multiple'] is not None]
groups=defaultdict(list)
for d in matched: groups[d['country']].append(d)
countries=[]
for country,g in sorted(groups.items()):
    if len(g)<10: continue
    rent=[d['rent_burden'] for d in g]; buy=[d['purchase_multiple'] for d in g]
    d={'country':country,'n':len(g)}
    for label,values in [('rent',rent),('buy',buy)]:
        for p in [.1,.25,.5,.75,.9]: d[f'{label}_p{int(p*100)}']=quantile(values,p)
        d[f'{label}_spread']=quantile(values,.9)/quantile(values,.1)
        d[f'{label}_iqr_ratio']=quantile(values,.75)/quantile(values,.25)
    countries.append(d)
cases=[next(d for d in cities if d['city']==city and d['country']==country) for city,country in [('Tokyo','Japan'),('Chicago','United States')]]
can=next(d for d in countries if d['country']=='Canada')
assert len(matched)==901 and len(countries)==22 and sum(d['n'] for d in countries)==578
assert [round(d['rent_burden'],1) for d in cases]==[39.8,40.9]
assert [round(d['purchase_multiple'],2) for d in cases]==[23.91,5.44]
assert [round(can[k],2) for k in ['buy_spread','rent_spread']]==[3.48,1.92]
assert all(d['buy_spread']>d['rent_spread'] for d in countries)
assert sum(d['buy_iqr_ratio']>d['rent_iqr_ratio'] for d in countries)==19
outmatched=[d for d in cities if all(d[k] is not None for k in ['rent_burden','rent_outside_burden'])]
assert len(outmatched)==922
# Preserve extremes; no statistical trimming or imputation is performed.
audit={'snapshot':'2022','raw_sha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),'raw_rows':len(raw),'quality_rows':len(quality),'excluded_quality_rows':len(raw)-len(quality),'duplicate_city_country_keys':0,'missing_or_nonpositive_by_field':dict(excluded),'rent_complete':sum(d['rent_burden'] is not None for d in cities),'rent_buy_complete':len(matched),'centre_outside_complete':len(outmatched),'countries_plotted':len(countries),'cities_in_country_chart':sum(d['n'] for d in countries),'buy_wider_p90p10':sum(d['buy_spread']>d['rent_spread'] for d in countries),'buy_wider_p75p25':sum(d['buy_iqr_ratio']>d['rent_iqr_ratio'] for d in countries),'cases':cases,'canada':can,'geocoded':sum(d['lat'] is not None for d in cities),'checks':'All M6 reproduction assertions passed.'}
for name,data in [('cities',cities),('countries',countries),('audit',audit)]:
    (OUT/f'{name}.json').write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
with (OUT/'cities.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(cities[0])); w.writeheader(); w.writerows(cities)
print(json.dumps({k:v for k,v in audit.items() if k not in ['cases','canada']},indent=2))
