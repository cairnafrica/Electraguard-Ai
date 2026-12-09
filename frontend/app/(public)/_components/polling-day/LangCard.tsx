"use client";

import { useState } from "react";
import styles from "../../_views/pollingDay.module.css";

export type LangText = { code: string; tag: string; name: string; heading: string; title: string; body: string; notice: string };

/** The same reviewed answer in the app's five languages: the strings are the app's own (p08, p02, results). */
export function LangCard({ langs, label, initial }: { langs: LangText[]; label: string; initial: string }) {
  const [code, setCode] = useState(initial);
  const lang = langs.find((l) => l.code === code) ?? langs[0];
  return (
    <div className={styles.langs}>
      <div role="group" aria-label={label} className={styles.langButtons}>
        {langs.map((l) => (
          <button key={l.code} type="button" lang={l.tag} className={styles.langButton} aria-pressed={l.code === lang.code} onClick={() => setCode(l.code)}>
            {l.name}
          </button>
        ))}
      </div>
      <div className={styles.langCard} lang={lang.tag} aria-live="polite">
        <p className={styles.eyebrow}>{lang.heading}</p>
        <h3 className={styles.langTitle}>{lang.title}</h3>
        <p className={styles.langBody}>{lang.body}</p>
        <p className={styles.langNotice}>{lang.notice}</p>
      </div>
    </div>
  );
}
