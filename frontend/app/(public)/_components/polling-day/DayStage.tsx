"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { sceneMotionFor } from "../living-scene/LivingScene";

/**
 * The polling day as one pinned stage. The server renders every stop stacked: that is the finished
 * page with scripts off, reduced motion, Save Data or a short window. With full motion this pins the
 * stage under the header and lets the scroll drive the day:
 *   --g (0..1) the whole day: the sun crosses the sky;
 *   --p (0..1) the current stop: its people walk into the queue, then walk on to the next stop;
 *   [data-active] the stop on stage (its clock flips, its text and landscape fade in).
 * One passive scroll listener, at most once a frame. Hidden stops are inert, so focus never lands
 * on something off stage; the stop links scroll to their stop's place on the track.
 */
export function DayStage({ className, children }: { className: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = ref.current;
    if (!root) return;
    const stage = root.querySelector<HTMLElement>("[data-stage]");
    const stops = Array.from(root.querySelectorAll<HTMLElement>("[data-stop]"));
    if (!stage || !stops.length) return;
    const fits = window.matchMedia("(min-height: 620px)");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let teardown: (() => void) | null = null;

    const clear = () => {
      root.removeAttribute("data-pin");
      root.style.removeProperty("--g");
      root.style.removeProperty("--head-h");
      stops.forEach((stop) => {
        stop.removeAttribute("data-active");
        stop.inert = false;
        stop.style.removeProperty("--p");
      });
    };

    const setup = () => {
      teardown?.();
      teardown = null;
      clear();
      if (sceneMotionFor(window) !== "full" || !fits.matches) return;
      const header = document.querySelector("header");
      root.style.setProperty("--head-h", `${header ? header.getBoundingClientRect().height : 64}px`);
      root.setAttribute("data-pin", "");

      const span = () => Math.max(1, root.offsetHeight - stage.offsetHeight);
      let frame = 0;
      let current = -1;
      const update = () => {
        frame = 0;
        const top = root.getBoundingClientRect().top - (parseFloat(getComputedStyle(stage).top) || 0);
        const g = Math.min(1, Math.max(0, -top / span()));
        root.style.setProperty("--g", g.toFixed(4));
        const at = Math.min(stops.length - 1, Math.floor(g * stops.length));
        const p = Math.min(1, Math.max(0, g * stops.length - at));
        stops[at].style.setProperty("--p", p.toFixed(4));
        if (at === current) return;
        current = at;
        stops.forEach((stop, i) => {
          stop.toggleAttribute("data-active", i === at);
          stop.inert = i !== at;
        });
      };
      const onScroll = () => {
        if (!frame) frame = requestAnimationFrame(update);
      };
      // A stop link (#kano) goes to the start of that stop's stretch of the track, a little in, so its people are already there.
      const onClick = (event: MouseEvent) => {
        const link = (event.target as Element | null)?.closest?.("a[href^='#']");
        const id = link?.getAttribute("href")?.slice(1);
        const i = stops.findIndex((stop) => stop.id === id);
        if (i < 0) return;
        event.preventDefault();
        const start = window.scrollY + root.getBoundingClientRect().top - (parseFloat(getComputedStyle(stage).top) || 0);
        window.scrollTo({ top: start + ((i + 0.45) / stops.length) * span() });
        history.replaceState(null, "", `#${id}`);
      };
      update();
      window.addEventListener("scroll", onScroll, { passive: true });
      window.addEventListener("resize", onScroll, { passive: true });
      document.addEventListener("click", onClick);
      teardown = () => {
        window.removeEventListener("scroll", onScroll);
        window.removeEventListener("resize", onScroll);
        document.removeEventListener("click", onClick);
        if (frame) cancelAnimationFrame(frame);
      };
    };

    setup();
    fits.addEventListener("change", setup);
    reduce.addEventListener("change", setup);
    return () => {
      teardown?.();
      clear();
      fits.removeEventListener("change", setup);
      reduce.removeEventListener("change", setup);
    };
  }, []);

  return (
    <div ref={ref} className={className}>
      {children}
    </div>
  );
}
