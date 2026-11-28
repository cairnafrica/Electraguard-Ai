/**
 * Turns the operations overview's `by_lga` rows into what the reports map draws. Totals by area
 * only: no wards, polling units or points ever reach the map.
 */
export type LgaRowLike = { state_code: string; lga_code: string; count: number; urgent: number };
export type AreaTotal = { code: string; count: number; urgent: number; lgas: number };

export type StatesFile = {
  version: string;
  attribution: string;
  viewBox: string;
  lgaCrosswalk: Record<string, string>;
  states: Array<{ code: string; name: string; d: string; labelAt: [number, number] }>;
};

export type LgaFile = {
  state: string;
  viewBox: string;
  lgas: Array<{ boundaryId: string; name: string; d: string }>;
};

/** Sums rows by state. Rows whose state has no outline are kept apart as `unmapped`, never dropped. */
export function totalsByState(rows: readonly LgaRowLike[], mapped: ReadonlySet<string>) {
  const byState = new Map<string, AreaTotal>();
  const unmapped = { count: 0, urgent: 0, lgas: 0 };
  for (const row of rows) {
    if (!mapped.has(row.state_code)) {
      unmapped.count += row.count;
      unmapped.urgent += row.urgent;
      unmapped.lgas += 1;
      continue;
    }
    const total = byState.get(row.state_code) ?? { code: row.state_code, count: 0, urgent: 0, lgas: 0 };
    total.count += row.count;
    total.urgent += row.urgent;
    total.lgas += 1;
    byState.set(row.state_code, total);
  }
  return { byState, unmapped };
}

/**
 * LGA shading turns on for a state only when every LGA reported for it has a real boundary in the
 * crosswalk. With the synthetic area release ("Kano LGA-1") the crosswalk is empty, so it never does.
 */
export function lgaLevelReady(state: string, rows: readonly LgaRowLike[], crosswalk: Readonly<Record<string, string>>): boolean {
  const own = rows.filter((row) => row.state_code === state);
  return own.length > 0 && own.every((row) => Boolean(crosswalk[row.lga_code]));
}

/** The three areas with the most reports, for the map's spoken summary. */
export function topAreas(totals: Iterable<AreaTotal>, n = 3): AreaTotal[] {
  return [...totals].filter((t) => t.count > 0).sort((a, b) => b.count - a.count || a.code.localeCompare(b.code)).slice(0, n);
}
