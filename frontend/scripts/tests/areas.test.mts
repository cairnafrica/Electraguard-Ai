import { test } from "node:test";
import assert from "node:assert/strict";
import { lgaLevelReady, topAreas, totalsByState } from "../../app/(staff)/s/_map/areas.ts";

const rows = [
  { state_code: "KN", lga_code: "KN-01", count: 10, urgent: 1 },
  { state_code: "KN", lga_code: "KN-02", count: 12, urgent: 1 },
  { state_code: "LA", lga_code: "LA-01", count: 18, urgent: 0 },
  { state_code: "SYN-KN", lga_code: "SYN-KN-01", count: 4, urgent: 2 },
];
const mapped = new Set(["KN", "LA", "RI"]);

test("state totals are the sum of their LGA rows", () => {
  const { byState } = totalsByState(rows, mapped);
  assert.deepEqual(byState.get("KN"), { code: "KN", count: 22, urgent: 2, lgas: 2 });
  assert.deepEqual(byState.get("LA"), { code: "LA", count: 18, urgent: 0, lgas: 1 });
  assert.equal(byState.has("RI"), false);
});

test("rows without an outline are counted apart, never dropped", () => {
  const { byState, unmapped } = totalsByState(rows, mapped);
  assert.deepEqual(unmapped, { count: 4, urgent: 2, lgas: 1 });
  const onMap = [...byState.values()].reduce((n, s) => n + s.count, 0);
  assert.equal(onMap + unmapped.count, rows.reduce((n, r) => n + r.count, 0));
});

test("LGA level needs a real boundary for every LGA reported in the state", () => {
  assert.equal(lgaLevelReady("KN", rows, {}), false);
  assert.equal(lgaLevelReady("KN", rows, { "KN-01": "B1" }), false);
  assert.equal(lgaLevelReady("KN", rows, { "KN-01": "B1", "KN-02": "B2" }), true);
  assert.equal(lgaLevelReady("RI", rows, { "KN-01": "B1" }), false, "a state with no rows stays at state level");
});

test("top areas are ordered by reports and skip empty ones", () => {
  const { byState } = totalsByState(rows, mapped);
  assert.deepEqual(topAreas(byState.values()).map((a) => a.code), ["KN", "LA"]);
});
