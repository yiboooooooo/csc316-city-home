# Draft: Process Book final chapter (paste into the Google Doc)

> **How to use this file.** Paste the text below into a new "Final Project" tab of the Process Book. Anything in **[BRACKETS]** must be filled in by the team with real information. Do not invent TA feedback, think-aloud results or votes. Delete this box before exporting the PDF.

---

## Final Project | Two ways to call a city home

**Team (all active members):** Xuanang Ren (ang.ren@mail.utoronto.ca), Yibo Sun (yibos.sun@mail.utoronto.ca), Harris Ahmed (harriss.ahmed@mail.utoronto.ca)

**Public website:** https://yiboooooooo.github.io/csc316-city-home/
**Code repository:** https://github.com/yiboooooooo/csc316-city-home (continues the M7 team repository JanosRenAI/csc316-city-home with its full history)
**Video:** [FILE NAME IN ZIP, OR GOOGLE DRIVE LINK]

### Audience, message and hook (unchanged from M6)
- **Audience:** working-age people considering a long-term move, who may rent first and hope to buy later.
- **Main message:** cities with similar rent burdens can have very different home prices relative to local income, so compare both.
- **Hook:** Tokyo and Chicago have almost the same centre rent burden (39.8% vs 40.9% of monthly net salary), but a 90 m² centre apartment costs 23.9× vs 5.4× average annual net salary.

### What changed after Prototype 1 (M7)

| Area | Prototype 1 (M7) | Final | Why |
|---|---|---|---|
| Coordinated views | Two independent charts | Six linked views: map ↔ two-city comparison, map ↔ country spread, map → shortlist, and three shortlist views sharing one selected city | Course requirement; lets readers move from overview to a specific city and back |
| Innovative view | "Rent peers" design draft only | Interactive world map with semantic zoom (see below) | The M4 plan included a geographic view (HA2a); a map gives the overview the story lacked and is the natural hub for linking. The rent-peers design was also implemented (see Shortlist views). |
| Figure 1 heading | "Similar rent." | "Same rent burden. Different future." | The comparison is about rent relative to salary, not equal dollar rents |
| Figure 1 intro | Always described Tokyo/Chicago | Updates to describe the selected cities | Text no longer contradicts the chart after the reader explores |
| Figure 2 | Country chosen from a dropdown | Also click a row; selection is shared with the map | Linked selection |
| "Next in the prototype" drafts | Three static drafts (ranking, centre/outside, rent peers) | All three implemented as interactive views in a new "Your shortlist" section driven by one shared city picker | Completes the M4/M7 plan (map, ranking, country comparison, peers, centre/outside) |
| Credits | Source link only | Authors in the header and footer; a "Sources and credits" note (Numbeo/Kaggle, GeoNames, Natural Earth) | Rubric: data sources and authors clearly identified |
| Deployment | Local only | Public on GitHub Pages: https://yiboooooooo.github.io/csc316-city-home/ (auto-deploys on push) | Public website requirement |

**Screenshots:** [INSERT BEFORE (M7) AND AFTER (FINAL) SCREENSHOTS OF EACH SECTION]

### Innovative visualization: world map with semantic zoom

**Question:** Where in the world do rents and home prices take the biggest share of local income, and how do individual cities differ from their country?

**Data:** all 923 quality-filtered cities in the 2022 snapshot, placed using GeoNames coordinates (CC BY 4.0). Every city matched: 918 by exact name within its country, 4 through listed spelling aliases (e.g. Joinvile → Joinville), and 1 manual point (Southwick, UK, assumed to be West Sussex). Coordinates mark a city only; they are not housing-market boundaries. Country borders come from Natural Earth (1:50m) via world-atlas.

**Encodings**
- *World scale:* each country is filled by the **median** of its sampled cities, using a six-class sequential colour scale. Class breaks are the city-level sextiles, so each class holds about one-sixth of cities. Buying uses a warm orange ramp and renting a cool blue ramp, so the two measures are never confused. Countries with only 1–2 sampled cities are drawn paler. Countries with no sampled cities are grey and labelled "no cities sampled" (not "cheap").
- **Small neutral city dots** are shown even at world scale (Cities layer), so readers see how many cities each country and region contributes. They reveal the dataset's uneven coverage (dense in Europe and North America, sparse in Africa), so readers do not mistake coverage for affordability. (An earlier kernel-density layer was removed after review because it added clutter without adding information beyond the dots.)
- *Zoomed in (semantic zoom):* countries turn neutral and each **city appears as a dot** coloured on the same scale by its own value. The colour "moves" from the country to the city. This shows the within-country variation that Figure 2 summarises with P90/P10.

**Interactions:** Renting/Buying toggle; layer toggles (country medians, city dots); breadcrumb (World › Country › City) to step back out; keyboard zoom and pan; city search; click a country to zoom to its cities (fitted to the cities, so Alaska or overseas territories don't shrink the view); pinch or ⌘/Ctrl-scroll to zoom and drag to pan; ordinary scrolling still scrolls the page; hover tooltips for countries and cities; a full-width detail panel beneath the map (selected city, country medians with rank among countries with ≥3 cities and a dot strip, and a ranked city list); "Set as city A / B" opens an inline comparison panel directly under the map, without leaving the map.

**Linked (coordinated) views**
- Map → Figure 1: "Set as city A/B" updates the shared A/B pair used by Figure 1 and shows an inline A-vs-B panel under the map (no page jump; an "Open full comparison" link goes to Figure 1 if wanted). Figure 1's two cities are ringed on the map (dark ring = city A, grey ring = city B).
- Map ↔ Figure 2: selecting a country in either view selects it in the other. The map zooms to it and Figure 2 highlights its row. If the country has fewer than 10 matched cities, Figure 2 says so instead of silently ignoring it.

**Why this design:** a single map of 900 dots at world scale is cluttered and overplotted in Europe. Showing country medians first and revealing cities only on zoom keeps the overview clean while keeping every city reachable. Labels are placed greedily with collision avoidance and limited to about 10 per view.

**Example finding the map surfaces:** South Korea (3 cities) has the lowest median rent burden of any country with ≥3 cities (about 22%), but one of the highest median purchase multiples (about 40×). Toggling Renting ↔ Buying makes it switch from the lightest to among the darkest. *(Small sample; present it as an illustration.)*

**Limitations:** country shades are medians of sampled cities, not national statistics. Some source values are extreme and probably reporting errors (e.g. Hargeysa 1,464×, Mogadishu 1,238×). They are kept as published and flagged in the side panel. Name-based geocoding chooses the most populous place with that name in the country.

### Shortlist views (implemented from the M7 drafts)
- **Rent ranking** (from YS1 / M7 draft 1): a histogram of the active subset with the selected city marked and its percentile, plus a 10-row window of ranked lollipops around the city. It has a country filter and highest/lowest order. Ranks are within the active subset, and the denominator is always shown.
- **Rent peers** (from HA3 → HA3-R → M7 novel-view draft): implements the M7 rule exactly. It uses the 901 complete cities, excludes the selected city, keeps cities within ±tolerance percentage points (slider 1–10, default 5), sorts by absolute difference with ties broken by ID, and shows up to six. Aligned rows show the signed rent difference (left) and the purchase multiple (right, with a reference line at the selected city). Clicking a peer re-centres the view on it.
- **Centre vs outside** (from HA4 / M7 draft 2): dumbbells of centre (filled) vs outside-centre (hollow) rent burden on one % axis, with a 50% reference line. It defaults to the selected city's country and offers sort by centre rent / biggest saving / A–Z. Exceptions where outside costs more are drawn in orange and labelled. The side panel adds dataset context: outside rent is lower in 898 of 922 cities, with a median saving of 24.4%; of 343 cities above 50%, 156 stay above it outside.
- **Not built:** the M4 price-to-income vs mortgage scatterplot (XR3) and the historical animation (YS4). The 2022 dataset has no mortgage or time-series fields.

### Hero visualization
The page opens with a live scatterplot of all 901 complete cities (x = rent burden, y = purchase multiple, both log scales). A shaded band marks cities whose rent burden is 36–44% (189 cities), and Tokyo and Chicago are labelled with a bracket showing the 4.4× buying gap. It states the main message visually before any scrolling. Extreme values are pinned to the plot edges and counted.

### Visual redesign for the final version
- **One colour system across all views:** blue always means renting and orange always means buying. In Figure 1, city A is the full colour and city B a lighter tint of the same colour, so the panels never use a third colour scheme.
- **Shorter copy:** text was cut so that each section has one headline and one sentence. Caveats moved to hover tooltips and the Method section.
- **Consistent interaction:** every chart has hover tooltips with exact values (bars, rows, histogram bins, map countries and cities). The rent histogram is clickable, and dragging on it filters the ranking to a rent range. Rows animate to new positions, and arrow keys move through the lists.
- **Rent twins scatter:** the peers view adds a scatter of all 901 cities with a band showing ±tolerance around the selected city, the six peers in orange; clicking a dot re-centres the view.
- **Centre vs outside:** a toggle between percentage points and % saving, plus a small savings histogram for the selected country.
- Typography is Inter, with card-based layout, pill controls and a sticky navigation bar. The layout is responsive, and charts scroll inside their cards on phones.

### Testing (think-aloud)
[REQUIRED BY RUBRIC: copy in the Lab 8 think-aloud notes, including the test subject's name and email, the main findings, the list of improvement ideas, and which of those the final version addresses. If no think-aloud was run for this project, say so honestly.]

### TA feedback (Milestone 8 check-in)
[WHAT THE TA SAID, AND WHAT WAS CHANGED IN RESPONSE.]

### Team contributions (final)
[UPDATE: who did what for the final submission.] AI assistance (ChatGPT/Codex in M7; Claude Code for the final map view, linking, deployment workflow and documentation drafts) was used. Team members reviewed and are responsible for the submitted work.

### Before exporting the PDF
- [ ] The M4 section says its discussion and votes are **simulated**. Replace them with the team's real votes, or keep the clear "simulated" label and explain why.
- [ ] Rename the document title from "Milestone 2: Map" to the project title.
- [ ] Make sure M5 and M8 sections exist.
- [ ] Add the public website link (https://yiboooooooo.github.io/csc316-city-home/) at the top of the book.
