# S-05 Operations room: reports map

**Status:** READY · 28 Nov 2026 · Screen: S-05 Operations room (`/s/ops`), section "Reports by LGA". Binding: [design-contract.md](../design-contract.md), [DESIGN-SPEC.md §42](DESIGN-SPEC.md). Data: OPS-01 in [api-contracts.md](../api-contracts.md). No backend change.

## 1. Why

DESIGN-SPEC §42 asks for "a table, and a choropleth map of LGAs only, with no finer markers". The table is built (`ByLga` in `frontend/app/(staff)/s/_views/OpsView.tsx`); the map is not. A coordinator should see in two seconds where reports are piling up, then read the exact numbers in the table. It is also the clearest picture of the whole system for the demo video.

## 2. What we found in the code (checked, not guessed)

| Fact | Where | Consequence |
|---|---|---|
| OPS-01 already returns `by_lga: [{ state_code, lga_code, lga_name, count, urgent }]`, filtered by the page's date range and kind. | `backend/reports/operations_views.py`, `api-contracts.md` OPS-01 | No new endpoint. State totals are a sum over `by_lga` by `state_code`. |
| The active area release has 20 **real** states (AD, AN, BA … SO) but **fictional** LGAs ("Kano LGA-1"). | `data/reference/official-synthetic-areas.json` (`source: synthetic`) | Fictional LGAs have no real outline. Drawing them inside real LGA shapes would invent geography, so we will not. |
| The older `synthetic-areas.json` uses `SYN-KN` / `SYN-LA` state codes. | `data/reference/synthetic-areas.json` | Codes with no shape go to an "Unmapped" line (see 5.6), never dropped. |

**So the map has two levels, chosen by the data, not by a switch:**
- **State level** (works today): every state is shaded by the sum of its LGA counts.
- **LGA level** (turns on by itself when an `official` area release is loaded and every one of its `lga_code`s has a boundary in the crosswalk, 4.3): clicking a state shows its LGAs shaded.

## 3. Libraries: what we use and why

| Choice | Used | Reason |
|---|---|---|
| **Plain SVG at runtime** | Yes | 37 states and 774 LGAs are small, static shapes. SVG is sharp, prints, works in dark mode with our tokens, needs no WebGL, works offline in an operations room with poor internet, and adds no runtime dependency. |
| **mapshaper** (MPL-2.0), **d3-geo** (ISC) | Yes, **build time only** (`devDependencies`) | mapshaper simplifies and cleans the boundary files; d3-geo projects them once into SVG path strings. Neither ships to the browser. |
| MapLibre GL JS / mapcn | No | About 220 KB gzip and WebGL for a map with no streets and no zooming beyond one state. It also needs a tile server, which would send staff locations to a third party. mapcn also needs Tailwind, which this app does not use. |
| Any basemap tiles (OpenStreetMap, OpenFreeMap) | No | Same privacy and offline reason. Outlines on paper are enough for counts by area. |

## 4. Data pipeline (build time)

### 4.1 Source
Nigeria subnational boundaries ADM1 (states) and ADM2 (LGAs) from the Humanitarian Data Exchange, dataset "Nigeria - Subnational Administrative Boundaries" (GRID3, 2022). Before committing any file, open the download page, record the exact licence and attribution text in `data/maps/SOURCE.md` (dataset URL, version, download date, licence, attribution line). If the licence does not allow commercial redistribution, stop and report; the fallback is the GRID3 operational LGA boundaries, checked the same way.

### 4.2 Script
`frontend/scripts/maps/build-maps.mjs`, run with `npm run maps:build`, output committed:
1. Read the ADM1 and ADM2 files from `data/maps/raw/` (raw files are **not** committed; `SOURCE.md` says how to get them).
2. mapshaper: repair, simplify to keep shapes recognisable at 600 px wide (target: states ≤ 25 KB gzip; each state's LGA file ≤ 12 KB gzip), keep only the id and name fields.
3. d3-geo: one fixed projection for Nigeria (`geoMercator().fitExtent` to a 1000 × 820 box); each state's LGA file is fitted to its own 1000 × 820 box.
4. Write:
   - `frontend/public/maps/ng-states.json`: `{ "version", "attribution", "viewBox", "states": [{ "code", "name", "d", "labelAt": [x, y] }] }`, where `code` is the two-letter code our area releases use (AD, AN … FC for Abuja). The script holds the 37-row table from boundary names to these codes; it fails if any boundary does not get a code.
   - `frontend/public/maps/ng-lga-{STATE}.json`: `{ "state", "viewBox", "lgas": [{ "boundaryId", "name", "d" }] }`.
5. Print each file's gzip size and fail if a budget in step 2 is broken.

### 4.3 LGA crosswalk
`data/maps/lga-crosswalk.json`: `{ "<area-release lga_code>": "<boundaryId>" }`. It is written when an official area release is imported, by matching official LGA codes, then exact normalised names within the same state. Anything that does not match exactly is listed in the script's output for a person to resolve. **No fuzzy matching by name is ever applied silently.** The synthetic release has no crosswalk, so it stays at state level.

## 5. Screen

### 5.1 Place
Inside the existing "Reports by LGA" card, above the table. The card title becomes "Reports by area" (`s05.lgaBreakdown.title`, all five languages). At 1280 the card keeps its place in `styles.split`; the map is the full card width, height `min(420px, 60vw)`. Under 1024 the map and table stack. On a phone (read-only) the map shows at full width above the table.

### 5.2 Look
- Shapes filled on a five-step ink ramp, built from tokens so dark mode works: step 0 (no reports) `--paper-raised` with a `--rule` outline; steps 1–4 `color-mix(in oklab, var(--ink) 18% / 36% / 58% / 82%, var(--paper))`. No other colour except status.
- **Urgent:** any area with `urgent > 0` gets a 2 px `--danger` outline and is listed first in the tooltip. This is the only colour on the map, because urgent is a status.
- Steps are quantiles of non-zero counts in the current range (at most 4 bins; fewer when there are few distinct values). The legend under the map shows each step's real range ("1–3", "4–9" …) and a "Has urgent reports" sample, plus "No reports".
- State names are not printed on the map (too crowded); the selected or hovered area's name shows in the tooltip and in a caption line under the map: "Kano: 22 reports, 2 urgent".
- No animation except a `--dur-fade` fill transition when the date range changes; none under `prefers-reduced-motion`.

### 5.3 Interaction
- Hover or tap on a shape: tooltip with name, reports, urgent. Pointer only; the table carries the same data for keyboard and screen-reader users.
- Click a state (state level): the table filters to that state's LGAs and the row group is announced in the live region ("Showing 3 LGAs in Kano"). A "All states" button clears it. At LGA level, the click also swaps the map to that state's LGA file (loaded on demand, cached).
- Selecting a table row highlights its shape (thicker `--ink` outline) and the reverse.
- The page's date filter and kind filter drive the map; there is no second filter.

### 5.4 Accessibility
- The SVG has `role="img"` and an `aria-label` written from the data: "Map of reports by state for 5 December. Most reports: Kano 22, Lagos 18, Rivers 11. 2 states have urgent reports." Shapes are not individually focusable (774 tab stops would be unusable); the table is the accessible equivalent and stays the source of exact numbers.
- Contrast: step 4 against step 0 and the urgent outline against both neighbours meet 3:1 (non-text contrast), measured in both themes.
- Forced colours: shapes fall back to `CanvasText` outlines, urgent to `Mark`.

### 5.5 States
Loading: the outline file loads with the page data; until both arrive, show the existing static `Skeleton` block at map size (no shimmer). Error loading the map file: hide the map, keep the table, show one line "The map could not load. The table below has every number." Empty range: all shapes at step 0 and "No reports in this range."

### 5.6 Unmapped and footnote
Rows whose `state_code` has no shape (for example `SYN-KN`) are summed into one line under the legend: "Not on the map: 4 reports (areas with no boundary)". Footnote under the card, after the existing synthetic-data note: the attribution line from `ng-states.json`.

## 6. Privacy and red lines
- State and LGA totals only. No ward, polling-unit or point markers, now or later (DESIGN-SPEC §42 and Track 5 red lines).
- Staff-only: lives on `/s/ops` behind the coordinator role like the rest of OPS-01. The map component must not be imported by public, citizen or observer routes.
- No requests to any host except our own (the map files are in `public/`).

## 7. Weight
- `/s/ops` JavaScript grows by at most 6 KB gzip (one component, no dependency). `ng-states.json` ≤ 25 KB gzip, fetched only on `/s/ops`.
- Observer first-load budget (≤ 300 KB) unchanged: the build's route size report for `/o` must be identical before and after.

## 8. Files
- New: `frontend/ui/AreaMap/AreaMap.tsx`, `AreaMap.module.css`, `bins.ts` (+ `bins.test.ts`), `frontend/scripts/maps/build-maps.mjs`, `frontend/public/maps/*.json`, `data/maps/SOURCE.md`.
- Changed: `OpsView.tsx` (`ByLga` gets the map, state filter and row highlight), `frontend/messages/{en,pcm,ha,yo,ig}.json` (`s05.map.*`), `frontend/package.json` (devDependencies and the `maps:build` script), `/dev/staff` preview for S-05.

## 9. Done when (each one checked and shown)
1. `npm run maps:build` succeeds from the raw files and prints sizes within budget; `SOURCE.md` names the licence and attribution.
2. With the synthetic release and seeded reports, the 20 states with data are shaded; every state's number in the tooltip equals the sum of its rows in the table (an end-to-end test checks Kano and Lagos).
3. A state with an urgent report has the `--danger` outline; a state without one does not (end-to-end test).
4. Clicking Kano filters the table to Kano's LGAs; "All states" restores it; table row selection highlights the shape.
5. Changing the date range updates the map and the legend ranges.
6. `SYN-*` rows appear in the "Not on the map" line, and the totals still add up to `totals.reports` minus withdrawn.
7. Network log on `/s/ops` shows no request to any outside host.
8. Route size report: `/o` unchanged; `/s/ops` within 7.
9. Screenshots at 1280 × 800 and 360 × 800, light and dark, saved next to the existing S-05 shots in `docs/design/staff-screens-shots/`; contrast measurements for 5.4 written in the pull request.
10. Unit tests for `bins.ts`: one value, all equal values, zeros only, 37 distinct values.
