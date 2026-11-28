# Map outlines: source and licence

The staff Operations room map (`/s/ops`) draws Nigeria's states from these files. They are
built once, at build time, with `npm run maps:build` in `frontend/`, and served from
`frontend/public/maps/`. The browser never contacts any other server for the map.

| | |
|---|---|
| Dataset | geoBoundaries gbOpen, Nigeria (NGA), ADM1 (37 states incl. the FCT) and ADM2 (774 LGAs), simplified GeoJSON |
| Original source | GRID3 Nigeria state boundaries (2022) and GRID3 operational LGA boundaries (updated 23 Feb 2024) |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Attribution (printed under the map) | Boundaries: GRID3 via geoBoundaries (CC BY 4.0). |
| Snapshot | `https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/NGA/` |
| API record checked | `https://www.geoboundaries.org/api/current/gbOpen/NGA/ADM1/` and `.../ADM2/`, 28 Nov 2026 |
| Downloaded | 28 Nov 2026 |

## Rebuild

1. Download `geoBoundaries-NGA-ADM1_simplified.geojson` and `geoBoundaries-NGA-ADM2_simplified.geojson`
   from the snapshot folder above (`ADM1/` and `ADM2/`) into `data/maps/raw/` (not committed).
2. In `frontend/`, run `npm run maps:build`. It prints each file's gzip size and fails if a budget
   is broken (states 25 KB, each state's LGA file 12 KB).

## State codes

A state's code is the ISO 3166-2 suffix of its boundary (`NG-KN` becomes `KN`), the same two
letters our area releases use. All 20 states of the current synthetic area release match.

## LGA level

The current area release is synthetic: its states are real, its LGAs ("Kano LGA-1") are not. The
map therefore shades states only and never draws an invented LGA inside a real one.

LGA outlines (`ng-lga-XX.json`) are built and ready. A state switches to LGA shading by itself
when every LGA reported for it has an entry in `lga-crosswalk.json`, which maps an area-release
`lga_code` to a boundary `shapeID`. Fill that file when an official area release is imported,
by exact LGA code or exact normalised name within the same state; never by fuzzy matching. Then
rerun `npm run maps:build` so the crosswalk is written into `ng-states.json`.
