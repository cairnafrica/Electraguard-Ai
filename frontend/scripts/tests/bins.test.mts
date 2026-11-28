// node --test scripts/tests   (Node 24 strips the types)
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeSteps, stepOf } from "../../app/(staff)/s/_map/bins.ts";

test("zeros only: no steps, everything is step 0", () => {
  assert.deepEqual(makeSteps([0, 0, 0]), []);
  assert.equal(stepOf(0, []), 0);
});

test("one value: a single step", () => {
  const steps = makeSteps([7]);
  assert.deepEqual(steps, [{ min: 7, max: 7 }]);
  assert.equal(stepOf(7, steps), 1);
});

test("all equal values: one step, never an empty one", () => {
  const steps = makeSteps([4, 4, 4, 4, 4, 0]);
  assert.deepEqual(steps, [{ min: 4, max: 4 }]);
  assert.equal(stepOf(0, steps), 0);
  assert.equal(stepOf(4, steps), 1);
});

test("few distinct values: one step each", () => {
  assert.deepEqual(makeSteps([1, 3, 3, 9]), [
    { min: 1, max: 1 },
    { min: 3, max: 3 },
    { min: 9, max: 9 },
  ]);
});

test("37 distinct values: four ordered, touching steps that cover every value", () => {
  const counts = Array.from({ length: 37 }, (_, i) => i + 1);
  const steps = makeSteps(counts);
  assert.equal(steps.length, 4);
  assert.equal(steps[0].min, 1);
  assert.equal(steps[steps.length - 1].max, 37);
  for (let i = 1; i < steps.length; i += 1) {
    assert.ok(steps[i].min > steps[i - 1].max, "steps do not overlap");
    assert.equal(steps[i].min, steps[i - 1].max + 1, "no gap between steps for consecutive counts");
  }
  for (const n of counts) {
    const s = stepOf(n, steps);
    assert.ok(s >= 1 && s <= 4);
    assert.ok(n >= steps[s - 1].min && n <= steps[s - 1].max);
  }
});

test("skewed counts: each step holds real values and the top step holds the largest", () => {
  const steps = makeSteps([1, 1, 1, 2, 2, 3, 5, 8, 22, 40]);
  assert.ok(steps.length >= 2 && steps.length <= 4);
  assert.equal(stepOf(40, steps), steps.length);
  assert.equal(stepOf(1, steps), 1);
});
