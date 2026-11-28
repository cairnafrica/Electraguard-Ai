import type { CSSProperties } from "react";
import { splitWords } from "./splitWords";
import styles from "./textMotion.module.css";

/**
 * A section title whose words can rise into place (home page only). The server writes every word in its
 * final place, so the title is complete without scripts. Screen readers get the whole title once, from
 * aria-label; the word boxes are hidden from them. Words are split only at spaces (see splitWords).
 */
export function WordTitle({
  as: Tag = "h2",
  text,
  id,
  className,
}: {
  as?: "h2" | "h3";
  text: string;
  id?: string;
  className?: string;
}) {
  let n = 0;
  return (
    <Tag id={id} className={`${className ?? ""} ${styles.title}`} aria-label={text} data-tm-title="">
      {splitWords(text).map((piece, i) =>
        piece.space ? (
          piece.text
        ) : (
          <span key={i} className={styles.w} aria-hidden="true" style={{ "--i": n++ } as CSSProperties}>
            {piece.text}
          </span>
        ),
      )}
    </Tag>
  );
}
