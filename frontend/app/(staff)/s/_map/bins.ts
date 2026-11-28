/**
 * Shading steps for the reports map. Areas with no reports are step 0; the rest are split into at
 * most `max` steps by the quantiles of the non-zero counts, so each step holds a similar number of
 * areas. With few distinct counts there are fewer steps (never an empty step). Each step carries its
 * real range of counts for the legend ("1–3", "4–9").
 */
export type Step = { min: number; max: number };

export function makeSteps(counts: readonly number[], max = 4): Step[] {
  const values = counts.filter((n) => Number.isFinite(n) && n > 0).sort((a, b) => a - b);
  if (values.length === 0) return [];
  const distinct = [...new Set(values)];
  if (distinct.length <= max) return distinct.map((n) => ({ min: n, max: n }));
  const uppers: number[] = [];
  for (let k = 1; k <= max; k += 1) {
    const upper = values[Math.ceil((k * values.length) / max) - 1];
    if (uppers[uppers.length - 1] !== upper) uppers.push(upper);
  }
  const steps: Step[] = [];
  let low = values[0];
  for (const upper of uppers) {
    steps.push({ min: low, max: upper });
    const next = distinct.find((n) => n > upper);
    if (next === undefined) break;
    low = next;
  }
  return steps;
}

/** 0 for no reports, otherwise the 1-based step whose range holds the count. */
export function stepOf(count: number, steps: readonly Step[]): number {
  if (!(count > 0)) return 0;
  for (let i = 0; i < steps.length; i += 1) if (count <= steps[i].max) return i + 1;
  return steps.length;
}
