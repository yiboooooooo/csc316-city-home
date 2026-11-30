#!/usr/bin/env python3
"""Attach approximate coordinates to each city in the 2022 snapshot.

Reference data: GeoNames (CC BY 4.0, https://www.geonames.org/) files
cities5000.txt and countryInfo.txt. They are large, so they are not committed;
download them into a folder and pass that folder as the first argument:

    python3 scripts/geocode_cities.py /path/to/geonames

The output, data/reference/city_coords.csv, is committed so that
`npm run data` works without the GeoNames download.

Matching rule: same country (ISO code via countryInfo name, plus aliases below),
then exact normalised name match on the GeoNames name, ASCII name or an alternate
name. Ties go to the most populous place. Manual overrides are listed explicitly.
Coordinates mark a city point for mapping only; they are not market boundaries.
"""
import csv, json, sys, unicodedata, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
GEO = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/reference/geonames'
OUT = ROOT / 'data/reference/city_coords.csv'

COUNTRY_ALIASES = {'Czech Republic': 'CZ', 'Kosovo (Disputed Territory)': 'XK'}  # dataset name -> ISO2
CITY_ALIASES = {      # (country, city) -> GeoNames name to search instead
    ('Brazil', 'Joinvile'): 'Joinville',
    ('Iraq', 'As Sulaymaniyah'): 'Sulaymaniyah',
    ('Pakistan', 'Sialkot City'): 'Sialkot',
    ('United Kingdom', 'Walton upon Thames'): 'Walton-on-Thames',
}
MANUAL = {            # (country, city) -> (lat, lon) when no GeoNames match fits
    # Below the cities5000 population cut-off; assumed to be Southwick, West Sussex.
    ('United Kingdom', 'Southwick'): (50.8333, -0.2333),
}

def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[^a-z0-9]+", ' ', s).strip()
    return re.sub(r'^(the|saint|st)\s+', lambda m: 'saint ' if m.group(1) != 'the' else '', s)

countries = {}
for line in (GEO / 'countryInfo.txt').open(encoding='utf-8'):
    if line.startswith('#'): continue
    p = line.rstrip('\n').split('\t')
    countries[p[0]] = {'iso2': p[0], 'iso_n3': p[2].zfill(3), 'name': p[4]}
by_name = {norm(v['name']): k for k, v in countries.items()}

places = {}
for line in (GEO / 'cities5000.txt').open(encoding='utf-8'):
    p = line.rstrip('\n').split('\t')
    rec = (int(p[14] or 0), float(p[4]), float(p[5]), p[0], p[1])
    names = {norm(p[1]), norm(p[2])} | {norm(a) for a in p[3].split(',') if a}
    for n in names:
        if n: places.setdefault((p[8], n), []).append(rec)

cities = json.loads((ROOT / 'public/data/cities.json').read_text())
rows, missing = [], []
for d in cities:
    key = (d['country'], d['city'])
    iso2 = COUNTRY_ALIASES.get(d['country']) or by_name.get(norm(d['country']))
    if not iso2:
        missing.append(('country', *key)); continue
    if key in MANUAL:
        lat, lon = MANUAL[key]; gid, method = '', 'manual'
    else:
        target = CITY_ALIASES.get(key, d['city'])
        cands = places.get((iso2, norm(target))) or places.get((iso2, norm(target.split(',')[0].split('(')[0])))
        if not cands:
            missing.append(('city', *key)); continue
        pop, lat, lon, gid, gname = max(cands)
        method = 'alias' if key in CITY_ALIASES else 'name'
    rows.append({'id': d['id'], 'iso2': iso2, 'iso_n3': countries[iso2]['iso_n3'],
                 'lat': round(lat, 4), 'lon': round(lon, 4), 'geonames_id': gid, 'method': method})

with OUT.open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f'matched {len(rows)} / {len(cities)}; unmatched {len(missing)}')
for m in missing: print('  ', *m, sep=' | ')
