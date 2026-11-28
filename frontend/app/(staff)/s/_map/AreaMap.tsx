"use client";

/*
 * Reports by area: a choropleth of Nigeria's states for the Operations room (S-05).
 * Staff only. Totals by area only: no wards, polling units or points. The outlines come from
 * /maps/*.json on our own server (data/maps/SOURCE.md); nothing is requested from anywhere else.
 * States are shaded today. A state switches to LGA shading by itself once every LGA reported for
 * it has a real boundary in the crosswalk (official area data); fictional LGAs are never drawn.
 * The table under the map stays the exact, keyboard and screen-reader source of every number.
 */

import { useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { useStaffT } from "../_lib/staffText";
import { Skeleton } from "../../../../ui";
import { lgaLevelReady, topAreas, totalsByState, type AreaTotal, type LgaFile, type LgaRowLike, type StatesFile } from "./areas";
import { makeSteps, stepOf } from "./bins";
import styles from "./AreaMap.module.css";

type Row = LgaRowLike & { lga_name: string };

let statesCache: Promise<StatesFile> | null = null;
const lgaCache = new Map<string, Promise<LgaFile>>();

function loadStates(): Promise<StatesFile> {
  statesCache ??= fetch("/maps/ng-states.json", { cache: "force-cache" }).then((res) => {
    if (!res.ok) throw new Error(String(res.status));
    return res.json() as Promise<StatesFile>;
  });
  statesCache.catch(() => {
    statesCache = null;
  });
  return statesCache;
}

function loadLgas(state: string): Promise<LgaFile> {
  let p = lgaCache.get(state);
  if (!p) {
    p = fetch(`/maps/ng-lga-${state}.json`, { cache: "force-cache" }).then((res) => {
      if (!res.ok) throw new Error(String(res.status));
      return res.json() as Promise<LgaFile>;
    });
    lgaCache.set(state, p);
    p.catch(() => lgaCache.delete(state));
  }
  return p;
}

export type AreaMapProps = {
  rows: readonly Row[];
  loading: boolean;
  /** "5 Dec 2026", used in the map's spoken summary. */
  period: string;
  selectedState: string | null;
  onSelectState: (state: string | null) => void;
  /** State of the table row that has focus, outlined on the map. */
  focusedState?: string | null;
};

type Hover = { name: string; count: number; urgent: number; x: number; y: number };

export function AreaMap({ rows, loading, period, selectedState, onSelectState, focusedState = null }: AreaMapProps) {
  const t = useStaffT();
  const [file, setFile] = useState<StatesFile | null>(null);
  const [failed, setFailed] = useState(false);
  const [lgaFile, setLgaFile] = useState<LgaFile | null>(null);
  const [hover, setHover] = useState<Hover | null>(null);
  const frame = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let live = true;
    loadStates().then(
      (data) => live && setFile(data),
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, []);

  const mapped = useMemo(() => new Set(file?.states.map((s) => s.code) ?? []), [file]);
  const names = useMemo(() => new Map(file?.states.map((s) => [s.code, s.name]) ?? []), [file]);
  const { byState, unmapped } = useMemo(() => totalsByState(rows, mapped), [rows, mapped]);
  const steps = useMemo(() => makeSteps([...byState.values()].map((s) => s.count)), [byState]);

  // LGA level only when every LGA reported for the selected state has a real boundary.
  const lgaReady = Boolean(file && selectedState && lgaLevelReady(selectedState, rows, file.lgaCrosswalk));
  useEffect(() => {
    let live = true;
    if (lgaReady && selectedState) {
      loadLgas(selectedState).then(
        (data) => live && setLgaFile(data),
        () => live && setLgaFile(null),
      );
    }
    return () => {
      live = false;
      setLgaFile(null);
    };
  }, [lgaReady, selectedState]);

  const lgaTotals = useMemo(() => {
    if (!lgaFile || !file) return null;
    const byBoundary = new Map<string, AreaTotal & { name: string }>();
    for (const row of rows) {
      if (row.state_code !== lgaFile.state) continue;
      const id = file.lgaCrosswalk[row.lga_code];
      if (id) byBoundary.set(id, { code: id, name: row.lga_name, count: row.count, urgent: row.urgent, lgas: 1 });
    }
    return byBoundary;
  }, [lgaFile, file, rows]);
  const lgaSteps = useMemo(() => (lgaTotals ? makeSteps([...lgaTotals.values()].map((a) => a.count)) : []), [lgaTotals]);

  const withData = [...byState.values()].filter((s) => s.count > 0);
  const urgentStates = withData.filter((s) => s.urgent > 0).length;
  const top = topAreas(byState.values()).map((a) => `${names.get(a.code) ?? a.code} ${a.count}`);
  const summary = [
    t("s05.map.label", { period }),
    top.length ? t("s05.map.most", { list: top.join(", ") }) : t("s05.map.empty"),
    t("s05.map.urgentStates", { count: urgentStates }),
  ].join(" ");

  const selected = selectedState ? byState.get(selectedState) : undefined;
  const stateOptions = [...withData].sort((a, b) => (names.get(a.code) ?? a.code).localeCompare(names.get(b.code) ?? b.code));

  function track(event: ReactPointerEvent, name: string, total: { count: number; urgent: number }) {
    if (event.pointerType === "touch") return;
    const box = frame.current?.getBoundingClientRect();
    if (!box) return;
    setHover({ name, count: total.count, urgent: total.urgent, x: event.clientX - box.left, y: event.clientY - box.top });
  }

  const areaLine = (name: string, total: { count: number; urgent: number }) => t("s05.map.areaLine", { name, count: total.count, urgent: total.urgent });

  return (
    <div className={styles.wrap} data-testid="s05-map">
      <div className={styles.controls}>
        <label className={styles.stateField}>
          <span>{t("s05.map.state")}</span>
          <select
            value={selectedState ?? ""}
            onChange={(e) => onSelectState(e.target.value || null)}
            data-testid="s05-map-state"
            disabled={!file || withData.length === 0}
          >
            <option value="">{t("s05.map.allStates")}</option>
            {stateOptions.map((s) => (
              <option key={s.code} value={s.code}>
                {names.get(s.code) ?? s.code}
              </option>
            ))}
          </select>
        </label>
        {selectedState ? (
          <button type="button" className={styles.clear} onClick={() => onSelectState(null)} data-testid="s05-map-all">
            {t("s05.map.allStates")}
          </button>
        ) : null}
      </div>

      {failed ? (
        <p className={styles.note} role="status" data-testid="s05-map-error">
          {t("s05.map.error")}
        </p>
      ) : !file || (loading && rows.length === 0) ? (
        <div className={styles.frame}>
          <Skeleton lines={1} height={260} delay={0} />
        </div>
      ) : (
        <div ref={frame} className={styles.frame} onPointerLeave={() => setHover(null)}>
          {lgaFile && lgaTotals ? (
            <svg className={styles.svg} viewBox={lgaFile.viewBox} role="img" aria-label={summary} data-level="lga">
              <g>
                {lgaFile.lgas.map((lga) => {
                  const total = lgaTotals.get(lga.boundaryId) ?? { count: 0, urgent: 0 };
                  return (
                    <path
                      key={lga.boundaryId}
                      d={lga.d}
                      className={styles.area}
                      data-step={stepOf(total.count, lgaSteps)}
                      data-urgent={total.urgent > 0 || undefined}
                      onPointerMove={(e) => track(e, lga.name, total)}
                    />
                  );
                })}
              </g>
            </svg>
          ) : (
            <svg className={styles.svg} viewBox={file.viewBox} role="img" aria-label={summary} data-level="state">
              <g>
                {file.states.map((s) => {
                  const total = byState.get(s.code) ?? { count: 0, urgent: 0 };
                  return (
                    <path
                      key={s.code}
                      d={s.d}
                      className={styles.area}
                      data-step={stepOf(total.count, steps)}
                      data-dim={selectedState && selectedState !== s.code ? "" : undefined}
                      onPointerMove={(e) => track(e, s.name, total)}
                      onClick={() => total.count > 0 && onSelectState(selectedState === s.code ? null : s.code)}
                      data-testid={`s05-map-area-${s.code}`}
                      data-count={total.count}
                      data-urgent={total.urgent > 0 || undefined}
                    />
                  );
                })}
              </g>
              {/* Outlines drawn on top, so a neighbour never covers them. */}
              <g className={styles.overlay} aria-hidden="true">
                {file.states
                  .filter((s) => (byState.get(s.code)?.urgent ?? 0) > 0)
                  .map((s) => (
                    <path key={s.code} d={s.d} className={styles.urgentLine} />
                  ))}
                {file.states
                  .filter((s) => s.code === selectedState || s.code === focusedState)
                  .map((s) => (
                    <path key={s.code} d={s.d} className={styles.selectLine} data-testid={`s05-map-outline-${s.code}`} />
                  ))}
              </g>
            </svg>
          )}
          {hover ? (
            <div className={styles.tip} style={{ left: hover.x, top: hover.y }} aria-hidden="true">
              {areaLine(hover.name, hover)}
            </div>
          ) : null}
        </div>
      )}

      <p className={styles.caption} aria-live="polite" data-testid="s05-map-caption">
        {selected && selectedState
          ? `${areaLine(names.get(selectedState) ?? selectedState, selected)} ${t("s05.map.showing", { count: selected.lgas, state: names.get(selectedState) ?? selectedState })}`
          : file && withData.length === 0 && !loading
            ? t("s05.map.empty")
            : t("s05.map.hint")}
      </p>

      {file ? (
        <ul className={styles.legend} data-testid="s05-map-legend">
          <li>
            <span className={styles.swatch} data-step="0" aria-hidden="true" />
            {t("s05.map.legendNone")}
          </li>
          {(lgaFile ? lgaSteps : steps).map((step, i) => (
            <li key={`${step.min}-${step.max}`}>
              <span className={styles.swatch} data-step={i + 1} aria-hidden="true" />
              <span className="eg-tnum">{step.min === step.max ? String(step.min) : t("s05.map.legendRange", { min: step.min, max: step.max })}</span>
            </li>
          ))}
          <li>
            <span className={styles.swatch} data-urgent="" aria-hidden="true" />
            {t("s05.map.legendUrgent")}
          </li>
        </ul>
      ) : null}

      {unmapped.lgas > 0 ? (
        <p className={styles.note} data-testid="s05-map-unmapped">
          {t("s05.map.unmapped", { count: unmapped.count })}
        </p>
      ) : null}
      {file ? (
        <p className={styles.footnote}>
          {lgaFile ? null : `${t("s05.map.levelState")} `}
          {t("s05.map.attribution")}
        </p>
      ) : null}
    </div>
  );
}
