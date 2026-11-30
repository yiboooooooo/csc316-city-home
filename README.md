# Two ways to call a city home

CSC316 team project by **Xuanang Ren, Yibo Sun and Harris Ahmed**.

A Svelte + D3 data story about renting and buying relative to local income, for people who may rent in a new city first and hope to buy later.

- **Live website:** https://yiboooooooo.github.io/csc316-city-home/
- **Code:** https://github.com/yiboooooooo/csc316-city-home (this repo; it continues the team's M7 repository, JanosRenAI/csc316-city-home, with full history)
- **Video (2 min):** [FILE NAME IN THE ZIP, OR GOOGLE DRIVE LINK]
- **Process book:** `ProcessBook.pdf` in the submission ZIP (source: Google Doc linked below)

## Run locally

Requirements: **Node.js 22.12+** (Node 22 recommended), npm and **Python 3**. With nvm installed, run `nvm use` first.

```sh
npm ci
npm run data
npm run dev
```

Open the local address printed by Vite. Keep that terminal running. `npm ci` requires internet access for the initial dependency installation. The website itself uses bundled files and does not require an API key.

The generated JSON/CSV files are already committed. `npm run data` regenerates them from the included original CSV and verifies the expected calculations.

## Build and preview

```sh
npm run build
npm run preview
```

Open the preview address printed by Vite. The build writes a deployable site to `dist/`. Do not double-click `index.html`: data loading needs an HTTP server.

`dist/` and `node_modules/` are generated locally and are not committed. To serve an existing build using Python:

```sh
python3 -m http.server 8000 --directory dist
```

Then open `http://localhost:8000`.

## What the site contains

1. **Two-city comparison (Figure 1):** a Tokyo/Chicago rental hook, a purchase reveal, selectors for 901 complete cities, reset, hover details and a table alternative. The renting and buying panels together count as one visualization. The intro text follows the selected cities.
2. **Within-country spread (Figure 2):** 22 countries / 578 matched cities, renting and buying P90/P10 spreads, three sort orders, country selection (dropdown or click a row), details and a table alternative.
3. **World map (innovative view, `src/lib/WorldMap.svelte`):** at world scale, countries are shaded by the median of their sampled cities, with a kernel-density glow showing where the sampled cities cluster. When you zoom in, individual cities appear as dots coloured by their own value. It has a renting/buying toggle, layer toggles, city search, click-to-zoom, pinch / ⌘-scroll zoom and drag-to-pan, tooltips, and a side panel with country medians, rank and a city list.

4. **Your shortlist (section 04):** one sticky city picker drives three views:
   - **Rent ranking** (`src/lib/RentRanking.svelte`): a histogram plus a window of ranked lollipops around the city, with a country filter and sort order. Ranks always state their denominator.
   - **Rent peers** (`src/lib/RentPeers.svelte`): up to six cities within ±N percentage points of the city's rent burden (tolerance slider), with aligned rent-difference and purchase-multiple columns. Click a peer to make it the reference.
   - **Centre vs outside** (`src/lib/CentreOutside.svelte`): dumbbells of centre and outside-centre rent burden, a country filter, three sort orders and paging. Cases where outside costs more are flagged.

**Linked views:** clicking a city in any shortlist view, or on the map, changes the shared city. The map and Figure 2 share the selected country. On the map, "Compare as city A/B" sends a city into Figure 1, and Figure 1's two cities are ringed on the map.

## Deploying (GitHub Pages)

`.github/workflows/deploy.yml` builds the site and publishes `dist/` to https://yiboooooooo.github.io/csc316-city-home/ on every push to `main` (Pages source: GitHub Actions, already enabled). The site uses relative asset paths (`base: './'`), so it works under `https://<owner>.github.io/csc316-city-home/` without changes.

## Building the submission ZIP

```sh
bash scripts/package_submission.sh path/to/ProcessBook.pdf path/to/video.mp4
```

This rebuilds the data and site, then zips the process book, the video, the README, all tracked code/data/docs and the prebuilt `dist/`. Pass `-` instead of the video path if the video is shared by link. The storyboard and narration are in [docs/VIDEO_SCRIPT.md](docs/VIDEO_SCRIPT.md).

## Team development

Read [Team handoff](docs/TEAM_HANDOFF.md) for the proposed task, acceptance criteria and final-submission checklist. Read [AGENTS.md](AGENTS.md) before using a coding agent.

Work on a feature branch and open a pull request. Prefer a separate component over rewriting the whole page. Do not push unfinished changes directly to `main`.

## Data and calculations

This is the **2022 Numbeo-based, Kaggle-derived snapshot** carried forward from M6. It is not the earlier 2026 property-index dataset, and M7 did not perform new scraping.

Team source: [source CSV in Yibo's repository](https://github.com/yiboooooooo/numbeo-scraper/blob/main/data/kaggle_cost_of_living_2022.csv).

The exact original Kaggle listing and upstream redistribution terms are not recorded in the available project material. Preserve attribution. No new license is granted for third-party data by this repository. The initial collaboration repository is intended to be private; confirm the appropriate data-publication arrangement before the final public website release.

See [Data dictionary](docs/DATA_DICTIONARY.md) for source aliases, units and formulas.

City coordinates for the world map come from [GeoNames](https://www.geonames.org/) (CC BY 4.0) and are committed in `data/reference/city_coords.csv`, so `npm run data` needs no download. To regenerate them, download `cities5000.zip` (unzip it) and `countryInfo.txt` from https://download.geonames.org/export/dump/ into one folder and run `python3 scripts/geocode_cities.py <folder>`. All 923 quality-filtered cities match. Name matches use the most populous place with that name in the country; four aliases and one manual point are listed in the script.

- Rent burden = 100 × centre one-bedroom monthly rent / average monthly net salary.
- Purchase multiple = 90 × centre purchase price per m² / (12 × average monthly net salary).
- Country spread = P90 / P10 of each city-level indicator, using the same cities for both indicators within a country.
- Raw rows: 4,956; quality flag = 1: 923; complete rent/salary: 922; complete rent/buy/salary: 901.
- Countries require at least 10 matched cities, giving 22 countries and 578 cities.
- Missing inputs are not imputed. Extreme positive values are retained, but are not thereby independently verified. Some unusual records need review.
- Purchase multiples are not mortgage payments or years needed to save. Rental and purchase observations are not matched properties.

`scripts/prepare_data.py` reproduces the M6 values and checks uniqueness, sample counts and alternate spread definitions. `public/data/audit.json` records results and the original source hash.

## Project layout

```text
src/App.svelte            Current page and working visualizations
src/style.css             Current styles
public/data/              Derived JSON/CSV loaded by the website
public/drafts/            Static illustrations of earlier design drafts (documented in the process book; not shown on the site)
data/raw/                 Original CSV and source column dictionary
scripts/prepare_data.py   Data preparation and reproduction checks
scripts/geocode_cities.py Matches cities to GeoNames coordinates (writes data/reference/city_coords.csv)
src/lib/WorldMap.svelte   World map view (linked to Figures 1 and 2)
docs/DATA_DICTIONARY.md   Field definitions and methods
docs/Milestone7.md        Historical M7 implementation record
docs/TEAM_HANDOFF.md      Team task notes and delivery checklist
docs/VIDEO_SCRIPT.md      Storyboard and narration for the 2-minute video
docs/PROCESS_BOOK_FINAL_CHAPTER.md  Draft final chapter to paste into the Process Book
scripts/package_submission.sh       Builds the final submission ZIP
.github/workflows/deploy.yml        GitHub Pages deployment
```

## Libraries

- Svelte 5 for interface state and SVG rendering.
- D3 7 for JSON loading, scales, number formatting, map projection, zoom and density contours.
- world-atlas 2 (Natural Earth 1:50m country borders) and topojson-client 3 for the world map.
- @fontsource-variable/inter for the Inter typeface (bundled, no external font requests).
- Vite 8 and the Svelte Vite plugin for development/building.
- Python standard library for data preparation.

Exact dependency versions are pinned in `package-lock.json`.

## Process book and final delivery

- [Team Process Book — M7](https://docs.google.com/document/d/1gQluMHe-jpNIDq2YrdpdgfItbiW4834pI38rLyQYTaI/edit?tab=t.iblz9v3vdaxg)
- [M8 presentation and questions](https://docs.google.com/document/d/1wBY78RQ5QdAPZNlin7PXDtn9vDdE85bej-sqWdL3FrE/edit)

Keep the Process Book in its existing Google Doc. The historical M7 record is retained here for context; it must not be mistaken for the final implementation status. A final PDF, narrated video and public website link still need to be assembled for submission.

AI assistance (ChatGPT/Codex in M7; Claude Code for the world map, view linking, deployment workflow and documentation drafts) is recorded in the Process Book. Team members must understand and review the work they submit.
