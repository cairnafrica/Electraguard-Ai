import { test } from "node:test";
import assert from "node:assert/strict";
import { shadeOf, shownCounts, splitByOutline, topStates, type StateRow } from "../../app/(staff)/s/_map/areas.ts";

const rows: StateRow[] = [
  { state_code: "KN", state_name: "Kano", count: 22, suppressed: false },
  { state_code: "LA", state_name: "Lagos", count: 18, suppressed: false },
  { state_code: "OY", state_name: "Oyo", count: null, suppressed: true },
  { state_code: "SYN-KN", state_name: "Synthetic Kano", count: 9, suppressed: false },
];
const outlined = new Set(["KN", "LA", "OY", "RI"]);

test("a hidden state is shaded as hidden, never as a number", () => {
  assert.deepEqual(shadeOf(rows[2]), { kind: "hidden" });
  assert.deepEqual(shadeOf(rows[0]), { kind: "count", count: 22 });
  assert.deepEqual(shadeOf(undefined), { kind: "none" });
});

test("states without an outline are kept apart, never dropped", () => {
  const { onMap, offMap } = splitByOutline(rows, outlined);
  assert.deepEqual([...onMap.keys()], ["KN", "LA", "OY"]);
  assert.deepEqual(offMap.map((r) => r.state_code), ["SYN-KN"]);
  assert.equal(onMap.has("RI"), false, "an outlined state with no reports has no row");
});

test("hidden states never rank and never feed the shading steps", () => {
  assert.deepEqual(topStates(rows).map((r) => r.state_code), ["KN", "LA", "SYN-KN"]);
  assert.deepEqual(shownCounts(rows), [22, 18, 9]);
});
