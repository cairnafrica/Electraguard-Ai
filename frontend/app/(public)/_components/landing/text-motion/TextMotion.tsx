"use client";

import { useEffect } from "react";
import { textMotionLevel } from "./textMotionLevel";

/**
 * Switch for the home page's text motion (docs/design/redesign/TEXT-MOTION-NOTES.md). It renders nothing.
 * The server markup is the finished page. This sets data-tm on the page root ("still", "ambient" or "full")
 * and, only when motion is allowed, loads the small effects module after the page has loaded and the
 * browser is idle. Reduced motion, Save Data and reduced data download nothing more.
 */
export function TextMotion() {
  useEffect(() => {
    const root = document.querySelector<HTMLElement>("[data-tm-root]");
    if (!root) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let stop: (() => void) | null = null;
    let idle = 0;
    let timer = 0;
    let token = 0;

    const teardown = () => {
      token++;
      stop?.();
      stop = null;
      if (idle) window.cancelIdleCallback(idle);
      if (timer) window.clearTimeout(timer);
      idle = timer = 0;
    };
    const start = () => {
      teardown();
      const level = textMotionLevel(window);
      root.setAttribute("data-tm", level);
      if (level === "still") return;
      const mine = token;
      const load = () => {
        import("./engine").then(
          (engine) => {
            if (mine === token) stop = engine.runTextMotion(root, level);
          },
          () => {},
        );
      };
      const later = () => {
        if (typeof window.requestIdleCallback === "function") idle = window.requestIdleCallback(load, { timeout: 2000 });
        else timer = window.setTimeout(load, 300);
      };
      if (document.readyState === "complete") later();
      else window.addEventListener("load", later, { once: true });
    };
    start();
    reduce.addEventListener("change", start);
    return () => {
      reduce.removeEventListener("change", start);
      teardown();
      root.removeAttribute("data-tm");
      root.removeAttribute("data-tm-live");
    };
  }, []);

  return null;
}
