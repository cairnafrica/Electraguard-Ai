"use client";

/*
 * Reviewed reports by state: a map of Nigeria's states for the Operations room (S-05). Staff only.
 * Counts come from OPS-01 `reviewed_by_state`, already masked by the server (under 5 is "fewer than
 * 5"); this component never sums, subtracts or guesses a hidden number. States only: no LGA, ward,
 * polling unit or point is ever drawn. Outlines are /maps/ng-states.json on our own server
 * (data/maps/SOURCE.md). The table beside the map is the keyboard and screen-reader way to every number.
 */

import { useEffect, useId, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import type { ReviewedByState } from "../../../../lib/api/types";
import { formatNumber } from "../../../../lib/i18n";
import { useLocale } from "../../../../lib/i18n/client";
import { useStaffT } from "../_lib/staffText";
import { localeTags } from "../../../../lib/i18n/config";
import { DataTable, Skeleton, type Column } from "../../../../ui";
import { shadeOf, shownCounts, splitByOutline, topStates, type StateRow, type StatesFile } from "./areas";
import { makeSteps, stepOf } from "./bins";
import styles from "./AreaMap.module.css";

export const STATES_FILE = "/maps/ng-states.json";
const cache = new Map<string, Promise<StatesFile>>();

function loadStates(src: string): Promise<StatesFile> {
  let p = cache.get(src);
  if (!p) {
    p = fetch(src, { cache: "force-cache" }).then((res) => {
      if (!res.ok) throw new Error(String(res.status));
      return res.json() as Promise<StatesFile>;
    });
    cache.set(src, p);
    p.catch(() => cache.delete(src));
  }
  return p;
}

export type AreaMapProps = {
  data: ReviewedByState | null;
  loading: boolean;
  error: string | null;
  /** "Today" or "5 Dec 2026", for the totals line and the spoken summary. */
  period: string;
  /** The outline file, on our own server. */
  src?: string;
};

type Hover = { text: string; x: number; y: number };

export function AreaMap({ data, loading, error, period, src = STATES_FILE }: AreaMapProps) {
  const t = useStaffT();
  const { locale } = useLocale();
  const tag = localeTags[locale];
  const num = (n: number) => formatNumber(n, tag);
  const [file, setFile] = useState<StatesFile | null>(null);
  const [failed, setFailed] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [focused, setFocused] = useState<string | null>(null);
  const [hover, setHover] = useState<Hover | null>(null);
  const frame = useRef<HTMLDivElement>(null);
  const hatch = `eg-hatch-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;

  useEffect(() => {
    let live = true;
    loadStates(src).then(
      (states) => {
        if (!live) return;
        setFile(states);
        setFailed(false);
      },
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, [src]);

  const rows = useMemo(() => data?.states ?? [], [data]);
  const outlined = useMemo(() => new Set(file?.states.map((s) => s.code) ?? []), [file]);
  const names = useMemo(() => new Map(file?.states.map((s) => [s.code, s.name]) ?? []), [file]);
  const { onMap, offMap } = useMemo(() => splitByOutline(rows, outlined), [rows, outlined]);
  const steps = useMemo(() => makeSteps(shownCounts(onMap.values())), [onMap]);
  const byCode = useMemo(() => new Map(rows.map((r) => [r.state_code, r])), [rows]);

  const nameOf = (code: string) => byCode.get(code)?.state_name || names.get(code) || code;
  const lineFor = (code: string) => {
    const shade = shadeOf(byCode.get(code));
    const name = nameOf(code);
    if (shade.kind === "hidden") return t("s05.map.stateHidden", { name });
    if (shade.kind === "count") return t("s05.map.stateLine", { name, count: shade.count });
    return t("s05.map.stateNone", { name });
  };

  const total = data?.total;
  const empty = Boolean(data) && rows.length === 0 && !data?.no_area.suppressed && (data?.no_area.count ?? 0) === 0;
  const hiddenStates = rows.filter((r) => r.suppressed).length;
  const top = topStates(onMap.values()).map((r) => `${nameOf(r.state_code)} ${num(r.count)}`);
  const summary = [
    t("s05.map.label", { period }),
    empty ? t("s05.map.empty") : top.length ? t("s05.map.most", { list: top.join(", ") }) : "",
    hiddenStates ? t("s05.map.hiddenStates", { count: hiddenStates }) : "",
  ]
    .filter(Boolean)
    .join(" ");

  const pick = (code: string) => setSelected((now) => (now === code ? null : code));

  function track(event: ReactPointerEvent, code: string) {
    if (event.pointerType === "touch") return;
    const box = frame.current?.getBoundingClientRect();
    if (!box) return;
    setHover({ text: lineFor(code), x: event.clientX - box.left, y: event.clientY - box.top });
  }

  const max = Math.max(1, ...shownCounts(rows));
  const columns: Column<StateRow>[] = [
    { key: "state_name", header: t("s05.map.colState"), sortable: true, rowHeader: true, sortValue: (r) => nameOf(r.state_code), render: (r) => nameOf(r.state_code) },
    {
      key: "count",
      header: t("s05.map.colReports"),
      sortable: true,
      numeric: true,
      // Hidden counts sort below every shown one (every shown count is 5 or more).
      sortValue: (r) => (r.suppressed ? 0 : r.count),
      render: (r) => (
        <span className={styles.barCell} data-testid={`s05-map-row-${r.state_code}`}>
          <span className={styles.bar} aria-hidden="true">
            {r.suppressed ? <span className={styles.barHidden} /> : <span style={{ width: `${(r.count / max) * 100}%` }} />}
          </span>
          <span className={r.suppressed ? styles.hiddenText : undefined}>{r.suppressed ? t("s05.map.hiddenLabel") : num(r.count)}</span>
        </span>
      ),
    },
  ];

  const caption = selected ? lineFor(selected) : empty ? t("s05.map.empty") : t("s05.map.hint");
  const outlineCodes = [selected, focused].filter((c, i, all): c is string => Boolean(c) && all.indexOf(c) === i);

  return (
    <section className={styles.card} aria-labelledby="s05-map-title" data-testid="s05-map">
      <div className={styles.head}>
        <div>
          <h2 id="s05-map-title" className={styles.title}>
            {t("s05.map.title")}
          </h2>
          <p className={styles.note} data-testid="s05-map-counts-note">{t("s05.map.countsNote")}</p>
        </div>
        {total ? (
          <p className={styles.total} data-testid="s05-map-total">
            {total.suppressed ? (
              <strong>{t("s05.map.totalHidden")}</strong>
            ) : (
              <>
                <strong className="eg-tnum">{num(total.count)}</strong> {t("s05.map.totalUnit", { count: total.count })}
              </>
            )}
            <span className={styles.period}>{period}</span>
          </p>
        ) : null}
      </div>

      {error ? (
        <p className={styles.error} role="alert" data-testid="s05-map-request-error">
          {error}
        </p>
      ) : loading && !data ? (
        <div className={styles.body}>
          <Skeleton lines={1} height={280} delay={0} />
          <Skeleton lines={5} height={28} delay={0} />
        </div>
      ) : (
        <div className={styles.body} data-map-failed={failed ? "" : undefined}>
          <div className={styles.mapCol}>
            {failed ? (
              <p className={styles.note} role="status" data-testid="s05-map-error">
                {t("s05.map.error")}
              </p>
            ) : !file ? (
              <Skeleton lines={1} height={280} delay={0} />
            ) : (
              <>
                <div ref={frame} className={styles.frame} onPointerLeave={() => setHover(null)}>
                  <svg className={styles.svg} viewBox={file.viewBox} role="img" aria-label={summary} data-testid="s05-map-svg">
                    <defs>
                      <pattern id={hatch} patternUnits="userSpaceOnUse" width="9" height="9" patternTransform="rotate(45)">
                        <rect width="9" height="9" className={styles.hatchBack} />
                        <line x1="0" y1="0" x2="0" y2="9" className={styles.hatchLine} />
                      </pattern>
                    </defs>
                    <g>
                      {file.states.map((s) => {
                        const shade = shadeOf(onMap.get(s.code));
                        return (
                          <path
                            key={s.code}
                            d={s.d}
                            className={styles.area}
                            data-step={shade.kind === "count" ? stepOf(shade.count, steps) : 0}
                            data-shade={shade.kind}
                            // Inline, because the class's fill would beat a fill attribute.
                            style={shade.kind === "hidden" ? { fill: `url(#${hatch})` } : undefined}
                            onPointerMove={(e) => track(e, s.code)}
                            onClick={() => pick(s.code)}
                            data-testid={`s05-map-area-${s.code}`}
                            data-count={shade.kind === "count" ? shade.count : shade.kind === "hidden" ? "hidden" : 0}
                          />
                        );
                      })}
                    </g>
                    {/* Drawn on top, so a neighbour never covers the outline. */}
                    <g className={styles.overlay} aria-hidden="true">
                      {file.states
                        .filter((s) => outlineCodes.includes(s.code))
                        .map((s) => (
                          <path key={s.code} d={s.d} className={styles.selectLine} data-testid={`s05-map-outline-${s.code}`} />
                        ))}
                    </g>
                  </svg>
                  {hover ? (
                    <div className={styles.tip} style={{ left: hover.x, top: hover.y }} aria-hidden="true">
                      {hover.text}
                    </div>
                  ) : null}
                </div>

                <div className={styles.captionRow}>
                  <p className={styles.caption} aria-live="polite" data-testid="s05-map-caption">
                    {caption}
                  </p>
                  {selected ? (
                    <button type="button" className={styles.clear} onClick={() => setSelected(null)} data-testid="s05-map-clear">
                      {t("s05.map.clear")}
                    </button>
                  ) : null}
                </div>

                <ul className={styles.legend} data-testid="s05-map-legend">
                  <li>
                    <span className={styles.swatch} data-step="0" aria-hidden="true" />
                    {t("s05.map.legendNone")}
                  </li>
                  <li>
                    <span className={styles.swatch} data-hidden="" aria-hidden="true" />
                    {t("s05.map.legendHidden")}
                  </li>
                  {steps.map((step, i) => (
                    <li key={`${step.min}-${step.max}`}>
                      <span className={styles.swatch} data-step={i + 1} aria-hidden="true" />
                      <span className="eg-tnum">{step.min === step.max ? num(step.min) : t("s05.map.legendRange", { min: num(step.min), max: num(step.max) })}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </div>

          <div
            className={styles.tableCol}
            onBlur={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setFocused(null);
            }}
          >
            <p className={styles.note} data-testid="s05-map-kbd-hint">{t("s05.map.keyboardHint")}</p>
            <div className={styles.tableScroll}>
              <DataTable
                caption={t("s05.map.tableCaption")}
                captionHidden
                columns={columns}
                rows={rows}
                rowKey={(r) => r.state_code}
                initialSort={{ key: "count", direction: "descending" }}
                onRowActivate={(r) => pick(r.state_code)}
                onRowFocus={(r) => setFocused(r.state_code)}
                selectedKey={selected ?? undefined}
                emptyText={t("s05.map.empty")}
                data-testid="s05-map-table"
              />
            </div>
            {data && (data.no_area.suppressed || data.no_area.count > 0) ? (
              <p className={styles.note} data-testid="s05-map-no-area">
                {data.no_area.suppressed ? t("s05.map.noAreaHidden") : t("s05.map.noArea", { count: data.no_area.count })}
              </p>
            ) : null}
            {file && offMap.length ? (
              <p className={styles.note} data-testid="s05-map-off-map">
                {t("s05.map.offMap", { count: offMap.length })}
              </p>
            ) : null}
          </div>
        </div>
      )}

      <p className={styles.footnote}>
        {t("s05.map.privacy")} {t("s05.map.attribution")}
      </p>
    </section>
  );
}
