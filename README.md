# Two ways to call a city home

CSC316 final project by **Xuanang Ren, Yibo Sun and Harris Ahmed**. An interactive data story on renting versus buying relative to local income across 923 cities.

- **Website:** https://yiboooooooo.github.io/csc316-city-home/
- **Video (2 min):** https://drive.google.com/file/d/1AOBe95qQX7cjCTsZENvdkVVGIt_-YA0k/view?usp=sharing
- **Process book:** `ProcessBook.pdf` (in the submission ZIP)
- **Code:** https://github.com/yiboooooooo/csc316-city-home

## How to run

Requires **Node.js 22+**, npm and **Python 3**.

```sh
npm ci          # install dependencies
npm run data    # rebuild the cleaned data from the raw CSV and run the checks
npm run dev     # start a local server, then open the address it prints
```

To build the static site: `npm run build` writes it to `dist/`. Serve it over HTTP (for example `python3 -m http.server 8000 --directory dist`); opening `index.html` directly won't load the data. A prebuilt `dist/` is included in the submission ZIP.

## Libraries

- **D3 7**: data loading, scales, map projection, zoom and number formatting
- **Svelte 5**: page state and SVG rendering
- **world-atlas 2** and **topojson-client 3**: country borders for the map (Natural Earth)
- **@fontsource-variable/inter**: the Inter typeface
- **Vite 8**: development server and build
- **Python 3** (standard library only): data preparation

Exact versions are pinned in `package-lock.json`.

## Data

| File | Contents |
|---|---|
| `data/raw/kaggle_cost_of_living_2022.csv` | Original 2022 Numbeo city data (via Kaggle) |
| `data/raw/kaggle_columns_2022.csv` | Source column dictionary |
| `data/reference/city_coords.csv` | City coordinates from GeoNames (CC BY 4.0) |
| `public/data/cities.json`, `cities.csv` | Cleaned city data used by the site |
| `public/data/countries.json` | Country spreads (P90 ÷ P10) |
| `public/data/audit.json` | Sample counts and reproduction checks |

Every field is described in [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md).

## Code

| Path | Purpose |
|---|---|
| `scripts/prepare_data.py` | Cleans the raw data and computes the indicators |
| `scripts/geocode_cities.py` | Matches cities to GeoNames coordinates |
| `src/App.svelte` | The page: story sections, the two-city comparison and the country spreads |
| `src/lib/WorldMap.svelte` | Interactive world map |
| `src/lib/ComparePanel.svelte` | Inline city A vs B comparison |
| `src/lib/RentRanking.svelte`, `RentPeers.svelte`, `CentreOutside.svelte` | Shortlist views |
