# Map outlines: source and licence

The staff Operations room map (`/s/ops`) draws Nigeria's states from these files. They are
built once, at build time, with `npm run maps:build` in `frontend/`, and served from
`frontend/public/maps/`. The browser never contacts any other server for the map.

| | |
|---|---|
| Dataset | geoBoundaries gbOpen, Nigeria (NGA), ADM1 (37 states incl. the FCT), simplified GeoJSON |
| Original source | GRID3 Nigeria state boundaries (2022) |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Attribution (printed under the map) | Boundaries: GRID3 via geoBoundaries (CC BY 4.0). |
| Snapshot | `https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/NGA/` |
| API record checked | `https://www.geoboundaries.org/api/current/gbOpen/NGA/ADM1/`, 28 Nov 2026 |
| Downloaded | 28 Nov 2026 |

## Rebuild

1. Download `geoBoundaries-NGA-ADM1_simplified.geojson` from the snapshot folder above (`ADM1/`)
   into `data/maps/raw/` (not committed).
2. In `frontend/`, run `npm run maps:build`. It prints the file's gzip size and fails over 25 KB
   (today 36 KB raw, 13 KB gzip).

## State codes

A state's code is the ISO 3166-2 suffix of its boundary (`NG-KN` becomes `KN`), the same two
letters our area releases use. All 20 states of the current synthetic area release match.

## States only

The map shows reviewed reports by state and never anything finer: no LGA, ward, polling unit or
point. On election day most LGA totals would be under 5 and would be hidden anyway, and an LGA
outline narrows where a reporter was. The counts come from the server already masked (under 5 is
"fewer than 5"), so the outline file holds geometry only.
