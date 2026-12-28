# Epic Universe route finder

Unofficial walking map of Universal Epic Universe. Static site, no build step. `index.html` is the source: edit it directly.
Live at https://zillifam.github.io/epic-universe-map/ (GitHub Pages, `main`, root). A push to `main` deploys in about a minute.
It is used on iPhones from the Home Screen, often outdoors with weak signal.

## Files
- `index.html`: styles, map data, routing, UI
- `sw.js`: offline cache, network first, saved copy after 2.5 s. Bump `epic-N` when cached files change
- `outfit.woff2`, `outfit-OFL.txt`: the Outfit font and its license, self-hosted so it works offline
- `manifest.json`, `icon.png`: Home Screen app
- `tests/check.py`: Playwright check with simulated GPS. Run `python3 tests/check.py`
- `tests/offline.py`: slow, stalled and no network. Run `python3 tests/offline.py`

## How it works
- Map space is 1270 x 1260 units, 1 unit = 0.66 m. North is up.
- lon/lat to map: `x = (lon + 81.446999) * 148257 + 759.5`, `y = (28.440202 - lat) * 168608 + 806`
- `MAP.layers` holds SVG paths. `MAP.grid` is a run-length walkway grid (base 36, 635 x 630 cells, 2 units a cell, first run is not walkable). `MAP.inner` holds the Super Nintendo World paths.
- `P` is the list of places: `n` name, `k` kind, `w` world, `x`,`y` position, `a:1` when the entrance is approximate.
- `SIDE` lists walkways beside a portal that cost more, so routes go through the portal.
- `flood()` is Dijkstra on the grid. `order()` finds the shortest order for up to 7 stops, then nearest next stop.
- `steps()` writes the directions. `S` is the saved state (localStorage key `epic1`). `S.by` is `live`, `tap` or `gps`.
- Tapping the map stops live following. The Me button restarts it.

## Known gaps
- Never tested on a real iPhone in the park by the author of this code
- The Untrainable Dragon, Toothless and Viking Training Camp restroom entrances are approximate
- No wait times or closures
- Ride pins are matched from the park app's map, so queue entrances can be slightly off

## Rules
- Keep the "© OpenStreetMap" credit (ODbL) and the "Unofficial" wording. No Universal logos or artwork.
- This repo is public: commit no one's real location or personal details.
