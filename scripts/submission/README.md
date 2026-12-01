# Two ways to call a city home

CSC316 final project by **Xuanang Ren, Yibo Sun and Harris Ahmed**. An interactive data story on renting versus buying relative to local income across 923 cities.

- **Website:** https://yiboooooooo.github.io/csc316-city-home/
- **Video (2 min):** `video/CSC316-Video.mp4`, also at https://drive.google.com/file/d/1AOBe95qQX7cjCTsZENvdkVVGIt_-YA0k/view?usp=sharing
- **Process book:** `ProcessBook.pdf`
- **Code repository:** https://github.com/yiboooooooo/csc316-city-home

## What's in this folder

| Folder | Contents |
|---|---|
| `ProcessBook.pdf` | Process book: all milestones, the final design and the website link |
| `video/` | The 2-minute narrated screencast and its storyboard |
| `website/` | The finished website, already built (see "View the website" below) |
| `data/` | All data: the original dataset, city coordinates, the cleaned data the site uses, and `DATA_DICTIONARY.md` describing every field |
| `code/` | The complete source code (Svelte + D3 site and Python data pipeline), runnable on its own |

## View the website

Open the public link above, or serve the `website/` folder locally (opening `index.html` directly won't load the data):

```sh
python3 -m http.server 8000 --directory website
```

Then open http://localhost:8000.

## Run the code

Requires **Node.js 22+**, npm and **Python 3**.

```sh
cd code
npm ci          # install dependencies
npm run data    # rebuild the cleaned data from the raw CSV and run the checks
npm run dev     # start a local server, then open the address it prints
```

`npm run build` writes a production build to `code/dist/` (the same as `website/`).

## Libraries

- **D3 7**: data loading, scales, map projection, zoom and number formatting
- **Svelte 5**: page state and SVG rendering
- **world-atlas 2** and **topojson-client 3**: country borders for the map (Natural Earth)
- **@fontsource-variable/inter**: the Inter typeface
- **Vite 8**: development server and build
- **Python 3** (standard library only): data preparation

Exact versions are pinned in `code/package-lock.json`.

## Data

| File | Contents |
|---|---|
| `data/raw/kaggle_cost_of_living_2022.csv` | Original 2022 Numbeo city data (via Kaggle) |
| `data/raw/kaggle_columns_2022.csv` | Source column dictionary |
| `data/reference/city_coords.csv` | City coordinates from GeoNames (CC BY 4.0) |
| `data/cleaned/cities.json`, `cities.csv` | Cleaned city data used by the site |
| `data/cleaned/countries.json` | Country spreads (P90 ÷ P10) |
| `data/cleaned/audit.json` | Sample counts and reproduction checks |
| `data/DATA_DICTIONARY.md` | Description of every data field |

## Code

| Path | Purpose |
|---|---|
| `code/scripts/prepare_data.py` | Cleans the raw data and computes the indicators |
| `code/scripts/geocode_cities.py` | Matches cities to GeoNames coordinates |
| `code/src/App.svelte` | The page: story sections, the two-city comparison and the country spreads |
| `code/src/lib/WorldMap.svelte` | Interactive world map |
| `code/src/lib/ComparePanel.svelte` | Inline city A vs B comparison |
| `code/src/lib/RentRanking.svelte`, `RentPeers.svelte`, `CentreOutside.svelte` | Shortlist views |
