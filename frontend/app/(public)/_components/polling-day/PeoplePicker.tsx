"use client";

import { useState, type CSSProperties } from "react";
import styles from "../../_views/pollingDay.module.css";

export type PickPerson = { key: string; src: string; who: string; wear: string };

/**
 * One stop's queue. Every figure is a button; the picked one's dress is read out in the box
 * (aria-live, polite). Without scripts the first person's text is already in the HTML.
 */
export function PeoplePicker({ people, hint }: { people: PickPerson[]; hint: string }) {
  const [picked, setPicked] = useState(0);
  const current = people[picked] ?? people[0];
  return (
    <div className={styles.picker}>
      <div className={styles.picked} aria-live="polite">
        <p className={styles.pickedWho}>{current.who}</p>
        <p className={styles.pickedWear}>{current.wear}</p>
      </div>
      <p className={styles.hint}>{hint}</p>
      <ul className={styles.queue} role="list">
        {people.map((person, i) => (
          <li key={person.key} style={{ "--k": i } as CSSProperties}>
            <button type="button" className={styles.person} aria-pressed={i === picked} onClick={() => setPicked(i)}>
              <img className={styles.figure} src={person.src} alt="" width={88} height={190} loading="lazy" decoding="async" />
              <span className={styles.tag}>{person.who}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
