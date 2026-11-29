import type { ReactNode } from "react";
import type { Translate } from "../../../../lib/i18n";
import { PanelMedia } from "./PanelMedia";
import styles from "./story-panels.module.css";
import motion from "./text-motion/textMotion.module.css";

/*
 * "How a report travels" as six illustrated panels (docs/design/redesign/ART-AND-FLOW-PLAN.md §3).
 * One made-up report is followed end to end, with the same codes in every panel. Each picture is a
 * render of the fixed cast (docs/design/art/blender/figure.py) with a short looping animation of the
 * people over it (PanelMedia); the phone or screen content sits on
 * top as real text, so it is sharp, translated and readable. The pictures and screen cards repeat
 * what the numbered sentence says, so both are hidden from screen readers.
 */

// Non-breaking hyphens keep each code on one line.
const UNIT = "KN-04-07-012".replace(/-/g, "‑");
const RECEIPT = "EG-7K3Q-92KD".replace(/-/g, "‑");

type Pos = "tl" | "tr" | "bl" | "br";

function Screen({ pos, children }: { pos: Pos; children: ReactNode }) {
  return (
    <div className={styles.screen} data-pos={pos} aria-hidden="true">
      {children}
    </div>
  );
}

function NoSignal() {
  return (
    <svg className={styles.noSignal} viewBox="0 0 24 16" aria-hidden="true" focusable="false">
      {[0, 1, 2, 3].map((i) => (
        <rect key={i} x={2 + i * 5} y={12 - i * 3} width="3.2" height={3 + i * 3} rx="1" />
      ))}
      <path d="M3 2 L21 15" />
    </svg>
  );
}

/** Splits a translated sentence at the {name} and {phone} places, so the tokens can be drawn as chips. */
function Redacted({ t }: { t: Translate }) {
  const NAME = "\u0001";
  const PHONE = "\u0002";
  const text = t("p02.how.screen.redacted", { name: NAME, phone: PHONE });
  const parts = text.split(/(\u0001|\u0002)/);
  return (
    <p className={styles.redacted}>
      {parts.map((part, i) =>
        part === NAME ? (
          <span key={i} className={styles.token}>{t("p02.how.screen.name")}</span>
        ) : part === PHONE ? (
          <span key={i} className={styles.token}>{t("p02.how.screen.phone")}</span>
        ) : (
          <span key={i}>{part}</span>
        ),
      )}
    </p>
  );
}

function screens(t: Translate): Array<{ pos: Pos; body: ReactNode }> {
  const queues = t("o05.tile.queues");
  return [
    {
      pos: "tr",
      body: (
        <>
          <span className={styles.tag}>{queues}</span>
          <span className={styles.line}>{t("p02.how.screen.unit", { code: UNIT })}</span>
          <span className={`${styles.meta} eg-tnum`}>08:42</span>
        </>
      ),
    },
    {
      pos: "br",
      body: (
        <>
          <NoSignal />
          <span className={styles.line}>{t("ui.network.offlineQueued", { count: 2 })}</span>
        </>
      ),
    },
    {
      pos: "bl",
      body: (
        <div className={styles.ussd}>
          <span className={styles.ussdLine}>{t("p02.how.screen.receipt", { code: RECEIPT })}</span>
          <span className={styles.ussdLine}>{t("c01.keepOnPhone")}</span>
        </div>
      ),
    },
    {
      pos: "tr",
      body: (
        <>
          <span className={styles.label}>{t("p02.how.screen.redactLabel")}</span>
          <Redacted t={t} />
        </>
      ),
    },
    {
      pos: "tl",
      body: (
        <>
          <span className={styles.label}>{t("p02.how.art.ai")}</span>
          <span className={styles.tag}>{queues}</span>
          <span className={styles.meta}>{t("p02.how.screen.confidence")}</span>
          <span className={styles.choices}>
            <span className={styles.choice} data-primary="">{t("ui.suggestion.accept")}</span>
            <span className={styles.choice}>{t("ui.suggestion.correct")}</span>
            <span className={styles.choice}>{t("p02.how.screen.ask")}</span>
          </span>
        </>
      ),
    },
    {
      pos: "bl",
      body: (
        <>
          <span className={styles.label}>{queues}</span>
          <span className={styles.big}>{t("p02.how.screen.total", { count: 8, state: "Kano" })}</span>
          <span className={styles.status}>{t("p02.how.screen.status", { code: RECEIPT })}</span>
          <span className={styles.meta}>{t("p02.how.screen.hidden")}</span>
        </>
      ),
    },
  ];
}

/** The sentence with its key phrase (written per language in p02.how.panels.N.key) marked for the highlight. A phrase not found leaves the sentence plain. */
function withKey(body: string, key: string) {
  const at = key ? body.indexOf(key) : -1;
  if (at < 0) return body;
  return (
    <>
      {body.slice(0, at)}
      <span className={motion.key}>{key}</span>
      {body.slice(at + key.length)}
    </>
  );
}

export function StoryPanels({ t, th }: { t: Translate; th?: Translate }) {
  const items = screens(t);
  const ht = th ?? t;
  return (
    <>
      <ol className={styles.panels}>
        {items.map((item, i) => {
          const n = i + 1;
          return (
            <li key={n} className={styles.panel} data-story-step data-testid={`story-step-${n}`}>
              <figure className={styles.figure}>
                <PanelMedia n={n} />
                <Screen pos={item.pos}>{item.body}</Screen>
              </figure>
              <div className={styles.copy}>
                <span className={styles.no} aria-hidden="true">{n}</span>
                <div className={styles.text}>
                  <h3 className={styles.panelTitle}>{t(`p02.how.panels.${n}.title`)}</h3>
                  <p className={styles.body}>{withKey(t(`p02.how.panels.${n}.body`), ht(`p02.how.panels.${n}.key`))}</p>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
      <p className={styles.note}>{t("p02.how.note")}</p>
    </>
  );
}
