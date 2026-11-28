/**
 * Turns the overview's `reviewed_by_state` into what the reports map draws. The server has already
 * hidden every count under 5 (and any count that would reveal one), so this file never sees a small
 * exact number and never computes one: hidden cells stay hidden, and nothing is summed or subtracted.
 */
export type Cell = { count: number; suppressed: false } | { count: null; suppressed: true };
export type StateRow = { state_code: string; state_name: string } & Cell;

export type StatesFile = {
  version: string;
  attribution: string;
  viewBox: string;
  states: Array<{ code: string; name: string; d: string; labelAt: [number, number] }>;
};

/** What a state looks like on the map: no reviewed reports, hidden (fewer than 5), or a shown count. */
export type Shade = { kind: "none" } | { kind: "hidden" } | { kind: "count"; count: number };

export function shadeOf(row: StateRow | undefined): Shade {
  if (!row) return { kind: "none" };
  return row.suppressed ? { kind: "hidden" } : row.count > 0 ? { kind: "count", count: row.count } : { kind: "none" };
}

/** Rows whose state has an outline, and the ones that do not (they stay in the table, never dropped). */
export function splitByOutline(rows: readonly StateRow[], outlined: ReadonlySet<string>) {
  const onMap = new Map<string, StateRow>();
  const offMap: StateRow[] = [];
  for (const row of rows) {
    if (outlined.has(row.state_code)) onMap.set(row.state_code, row);
    else offMap.push(row);
  }
  return { onMap, offMap };
}

/** The states with the most shown reports, for the map's spoken summary. Hidden ones never rank. */
export function topStates(rows: Iterable<StateRow>, n = 3): Array<{ state_code: string; state_name: string; count: number }> {
  const shown: Array<{ state_code: string; state_name: string; count: number }> = [];
  for (const row of rows) if (!row.suppressed && row.count > 0) shown.push({ state_code: row.state_code, state_name: row.state_name, count: row.count });
  return shown.sort((a, b) => b.count - a.count || a.state_code.localeCompare(b.state_code)).slice(0, n);
}

/** Shown counts only, for the shading steps. */
export function shownCounts(rows: Iterable<StateRow>): number[] {
  const out: number[] = [];
  for (const row of rows) if (!row.suppressed) out.push(row.count);
  return out;
}
