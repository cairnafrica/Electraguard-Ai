# Operations room: reviewed reports map (plan)

28 Nov 2026. Branch `feat/ops-reports-map`, on top of `b407854 Add a reports map by state to the Operations room`.

## Goal

Coordinators on `/s/ops` see where reviewed reports come from, by state, in a way that is accurate
(organisation-scoped and limited to the page's dates), private (counts under 5 shown as "fewer than 5",
no locations finer than a state), readable at 1440, 1100 and 390 wide, usable by keyboard and screen
reader, in all five languages, and quick to load.

## Context

- The first build (`b407854`) followed `S-05-REPORTS-MAP.md` (branch `docs/ops-map-spec`): it sums the
  overview's `by_lga` rows by state in the browser and shades states, with LGA shading prepared for an
  official area release. That spec said "no backend change" and exact counts.
- The owner's goal for this pass is narrower and stricter than that spec: **reviewed** reports only, and
  the small-number rule (under 5 is "fewer than 5"). Where the two disagree, this plan follows the owner.
- Staff UI is plain black and white, colour only for status; light mode only; five languages
  (en, pcm, ha, yo, ig). Staff-only strings live in `frontend/messages-extra/staff/*.json`.
- Backend: Django, `GET /api/v1/ops/overview` (OPS-01) in `backend/reports/operations_views.py`, already
  scoped with `org_scope` and filtered by `occurred_at` within WAT dates. The public data page already
  has the suppression rules we need in `backend/publicdata/aggregate.py` (`K = 5`, `cell`, `series` with
  complementary suppression).

## Done when

1. OPS-01 returns `reviewed_by_state` (closed reports, own organisation, page dates and kind), with every
   count under 5 replaced server-side by `{"count": null, "suppressed": true}` and complementary
   suppression so no hidden cell can be worked out from the total. Backend tests cover scoping, dates,
   suppression and the total.
2. The map and its table show only those numbers; no exact count under 5 ever reaches the browser.
3. A state table is the text alternative: keyboard rows select a state on the map; the SVG has a spoken
   summary; the selection is announced.
4. Loading, empty, request error and outline-file error each have a clear state.
5. Layout works at 1440, 1100 and 390 with no horizontal scroll; all five languages have every key.
6. `npx tsc --noEmit`, `npx eslint .` (0 errors), `npm run check`, unit tests and backend tests pass;
   `ng-states.json` stays about 13 KB gzip and is the only map file.
7. A real-backend spec seeds reviewed reports and asserts the map numbers, including "fewer than 5".

## Verify by

- Backend tests against PostgreSQL on 127.0.0.1:55471.
- Screenshots of `/dev/staff?screen=s05` (default, empty, loading, error) at 1440, 1100 and 390, and the
  other four languages, saved to the scratchpad `ops-map/` folder and looked at.
- `17-ops-map.spec.ts` passing against Django 8183 and Next 3383.

## Problems found by reading the code, and fixes

| # | Area | Problem in `b407854` | Fix |
|---|---|---|---|
| 1 | Data correctness | The map counts every non-withdrawn report (submitted, in review, question, closed), not reviewed reports. | Count only `status = closed` (a reviewer finished it; the same meaning the public data page uses). Computed in the OPS-01 loop, so the organisation scope, WAT dates and `kind` filter are the same as every other number on the page. |
| 2 | Small-number suppression | Exact counts of 1–4 are shown in the tooltip, caption, legend ("1–3") and spoken summary. The red line says under 5 is "fewer than 5". | Suppress on the **server**: `reviewed_by_state` uses `publicdata.aggregate.series` (K = 5, complementary suppression across states and "no area"), and the total uses `cell`. The browser never receives a small exact number, so no client bug can leak one. Legend ranges then start at 5. |
| 3 | Suppression by subtraction | Browser-side sums would let total minus visible states reveal a hidden one. | `series` hides further cells until the hidden cells of the line are two or more and sum to at least 5. The total is hidden when under 5. |
| 4 | Location privacy | LGA-level shading, 37 LGA outline files and a crosswalk are shipped; with real LGAs, most LGA cells on election day would be under 5, and LGA shapes narrow a reporter's place. | Remove the LGA level, the 37 `ng-lga-*.json` files and `lga-crosswalk.json`. State is the finest level the map will ever draw. The build script writes `ng-states.json` only. |
| 5 | Urgent outline | A red "urgent" outline on reviewed (closed) reports is meaningless, and urgent counts would need suppression too. | Drop urgency from the map. The map is monochrome; colour stays for status elsewhere on the page. |
| 6 | Table coupling | The map filtered the LGA table, which counts all reports with exact numbers, so the two disagreed and the filter undid the suppression. | Leave "Reports by LGA" as it was before the map (its own title, no filter). The map gets its own card, "Reviewed reports by state", with its own table. |
| 7 | Keyboard and screen reader | `onRowFocus` on the LGA table never fires: `DataTable` rows are focusable only with `onRowActivate`. Shapes are click-only. | The state table uses `onRowActivate` (Enter or click selects the state) plus `onRowFocus` (outline while moving) and `selectedKey`. The SVG keeps `role="img"` with a summary from the data; the caption is a polite live region. |
| 8 | Phone | Hover tooltip only; on touch nothing tells you the number except the filtered table. | Tap selects a state and the caption shows its number; the table is under the map at full width. Tooltip stays pointer-only. |
| 9 | Error state | When the overview request fails, the map disappears with no message in its card. | The card shows the section error line (same as other cards); an outline-file failure shows one line and keeps the table. |
| 10 | Empty state | Legend shows only "No reports"; caption hint asks to choose a state that cannot be chosen. | Empty range: all shapes plain, "No reviewed reports for this day." and the table's empty text. |
| 11 | Unmapped areas | Codes without an outline (`SYN-*`) were summed by the browser. | The server returns them as states; the table lists every state (it is the source of truth) and a note says how many states are not on the map. Reports with no state are one suppressed "No state recorded" cell. |
| 12 | Numbers and language | Legend numbers use `String()`, not the locale; the select label and hint text no longer apply. | Format every number with `formatNumber` and the locale tag; rewrite `s05.map.*` in all five files with the wording the public data page already uses ("reviewed reports", "fewer than 5"). |
| 13 | Colour and contrast | Ink ramp is fine; suppressed states need a look that is not a count step. | Suppressed states get a diagonal hatch (ink lines on paper), shown in the legend as "Fewer than 5". |
| 14 | Frontend types | `OverviewResponse` has no reviewed data. | Add `ReviewedCell` and `reviewed_by_state` to `lib/api/types.ts`; update the dev fixture. |
| 15 | Backend tests | None for the map's numbers. | New tests in `backend/reports/test_operations.py`: closed only, other organisation excluded, out-of-range dates excluded, counts under 5 suppressed, complementary suppression, total. |
| 16 | Real-backend spec | `17-ops-map.spec.ts` asserts the old behaviour (urgent outline, select, LGA table filter). | Rewrite: seed reviewed reports in two states outside the ones other specs use (one with 7, one with 3), then assert the table and the shape's `data-count` show 7 and "fewer than 5". Keep the "own server only" network check. |
| 17 | Packages | `mapshaper` and `d3-geo` were added as devDependencies (about 230 packages in the lockfile). | Keep them: build time only, pinned, never bundled; they make the committed outline file reproducible from the licensed source, which the CC BY record needs. No new packages in this pass. |
| 18 | Performance | Map file 37 KB raw / 13 KB gzip, fetched once with `force-cache` on `/s/ops` only. LGA files were never fetched but sat in `public/`. | Keep the states file (13 KB gzip is less than one small photo; it loads after the page data and is cached). Delete the LGA files (about 300 KB on disk). Map code stays in the staff route chunk. |

## Order

1. Backend: `reviewed_by_state` in OPS-01 with server-side suppression; backend tests.
2. API contract doc and frontend types; dev fixture.
3. Remove LGA level: files, crosswalk, build script, `areas.ts`, SOURCE.md; rebuild `ng-states.json`.
4. Map component rewrite (state level, suppression look, legend, caption, summary, states) and its own
   card with the state table; restore the LGA card.
5. Text in five languages; `npm run check`.
6. Unit tests, `tsc`, `eslint`.
7. Screenshots at 1440, 1100, 390 and four other languages; fix what they show.
8. Real-backend spec on Django 8183 / Next 3383.
9. Commit with explicit paths.

## Left out on purpose

- The "Reports by LGA" table still shows exact counts of all reports to coordinators. It is the existing
  working table for staff and was outside this change; whether staff tables should also apply the
  under-5 rule is a product decision for the owner.
