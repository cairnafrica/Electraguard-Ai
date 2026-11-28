"use client";

import { useEffect, useState } from "react";
import styles from "./textMotion.module.css";

/**
 * The hero headline with its last phrase ("Report it.", p02.headingEmphasis) underlined once.
 * The server writes the headline as one plain text; the phrase is wrapped for the underline only after
 * the fonts have loaded. Wrapping it earlier would make it a separate piece of text, and if the font
 * swap re-wraps the headline that piece would count as a layout shift of its own. After the fonts are
 * in, wrapping changes nothing on screen. Without scripts the headline is complete, just not underlined.
 */
export function HeroHeading({ id, className, text, emphasis }: { id: string; className?: string; text: string; emphasis: string }) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let live = true;
    const fonts = typeof document !== "undefined" ? document.fonts : undefined;
    (fonts ? fonts.ready : Promise.resolve()).then(
      () => {
        if (live) setReady(true);
      },
      () => {},
    );
    return () => {
      live = false;
    };
  }, []);

  const at = emphasis && emphasis.length < text.length && text.endsWith(emphasis) ? text.length - emphasis.length : -1;
  return (
    <h1 id={id} className={className}>
      {ready && at > 0 ? (
        <>
          {text.slice(0, at)}
          <span className={styles.emph}>{emphasis}</span>
        </>
      ) : (
        text
      )}
    </h1>
  );
}
