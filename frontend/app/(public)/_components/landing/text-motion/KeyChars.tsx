import type { CSSProperties } from "react";
import { isAsciiCode } from "./splitWords";
import styles from "./textMotion.module.css";

/**
 * An ASCII code (the USSD code) drawn one character per box, so it can type in like keypad presses.
 * Screen readers get the code once, as plain text; the character boxes are hidden from them (some
 * readers would otherwise stop on every character).
 */
export function KeyChars({ code }: { code: string }) {
  if (!isAsciiCode(code)) return <>{code}</>;
  return (
    <span className={styles.keys}>
      {/* not selectable, so copying the sentence gives the code once */}
      <span className={`eg-sr-only ${styles.spoken}`}>{code}</span>
      <span aria-hidden="true" data-tm-keys="">
        {Array.from(code).map((char, i) => (
          <span key={i} className={styles.k} style={{ "--i": i } as CSSProperties}>
            {char}
          </span>
        ))}
      </span>
    </span>
  );
}
