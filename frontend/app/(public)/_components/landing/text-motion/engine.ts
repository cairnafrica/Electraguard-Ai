import type { TextMotionLevel } from "./textMotionLevel";

/*
 * The effects that need a script (loaded after idle by TextMotion; never on any other page).
 * Everything is a switch on data attributes; the movement itself is CSS (textMotion.module.css).
 *   data-tm-live   on the root           story highlights follow the step in view (set while the story is off screen)
 *   data-tm-title  armed -> in -> done   section titles: words rise (full only)
 *   data-tm-keys   armed -> in           the USSD code types in (full only)
 *   data-tm-key    on a story step       its key phrase is highlighted while the step is in the middle band
 *   data-tm-type   the receipt field     its placeholder types in once (full only)
 * An element that is already on screen is never armed, so nothing blinks out and back in.
 */

const TYPE_MS = 45;
const RISE_MS = 50;
const RISE_TOTAL_MS = 600;

function belowFold(el: Element): boolean {
  return el.getBoundingClientRect().top > window.innerHeight;
}

function onScreen(el: Element): boolean {
  const rect = el.getBoundingClientRect();
  return rect.bottom > 0 && rect.top < window.innerHeight;
}

/** Calls `enter` once, the first time `el` is seen (at `ratio` visible). */
function once(el: Element, ratio: number, enter: () => void, cleanups: Array<() => void>) {
  const observer = new IntersectionObserver(
    (entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      observer.disconnect();
      enter();
    },
    { threshold: ratio },
  );
  observer.observe(el);
  cleanups.push(() => observer.disconnect());
}

/** Types the field's hint in, one character at a time, on an aria-hidden element or input placeholder. */
function typePlaceholder(el: HTMLElement, cleanups: Array<() => void>) {
  const isInput = el instanceof HTMLInputElement;
  const full = isInput ? el.placeholder : (el.dataset.tmFull || el.textContent || "");
  if (!full || (isInput && (el.value || document.activeElement === el))) return;
  const setText = (val: string) => {
    if (isInput) el.placeholder = val;
    else el.textContent = val;
  };
  let frame = 0;
  let started = 0;
  let shown = -1;
  let done = false;
  const finish = () => {
    if (done) return;
    done = true;
    if (frame) cancelAnimationFrame(frame);
    setText(full);
    el.removeEventListener("focus", finish);
    el.removeEventListener("input", finish);
  };
  // requestAnimationFrame does not run in a hidden tab, so the typing waits there.
  const tick = (now: number) => {
    if (!started) started = now;
    const count = Math.floor((now - started) / TYPE_MS);
    if (count >= full.length) {
      finish();
      return;
    }
    if (count !== shown) {
      shown = count;
      setText(`${full.slice(0, count)}|`);
    }
    frame = requestAnimationFrame(tick);
  };
  setText("|");
  el.addEventListener("focus", finish);
  el.addEventListener("input", finish);
  frame = requestAnimationFrame(tick);
  cleanups.push(finish);
}

export function runTextMotion(root: HTMLElement, level: TextMotionLevel): () => void {
  const cleanups: Array<() => void> = [];
  const timers = new Set<number>();
  const later = (fn: () => void, ms: number) => {
    const id = window.setTimeout(() => {
      timers.delete(id);
      fn();
    }, ms);
    timers.add(id);
  };

  // Story key phrases: plain until their step is in the middle of the screen (wide screens use the story's own [data-active]).
  // Until then every phrase is highlighted. The switch is flipped only while the story is off screen, so no
  // highlight is ever seen switching off; if the story is on screen now, it waits until the story has left.
  const steps = Array.from(root.querySelectorAll<HTMLElement>("[data-story-step]"));
  const story = steps[0]?.closest("section");
  if (story) {
    const live = () => root.setAttribute("data-tm-live", "");
    if (!onScreen(story)) live();
    else {
      const wait = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) return;
        wait.disconnect();
        live();
      });
      wait.observe(story);
      cleanups.push(() => wait.disconnect());
    }
    const band = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) entry.target.toggleAttribute("data-tm-key", entry.isIntersecting);
      },
      { rootMargin: "-38% 0px -38% 0px" },
    );
    steps.forEach((step) => band.observe(step));
    cleanups.push(() => {
      band.disconnect();
      steps.forEach((step) => step.removeAttribute("data-tm-key"));
    });
  }

  if (level === "full") {
    root.querySelectorAll<HTMLElement>("[data-tm-title]").forEach((title) => {
      if (!belowFold(title)) return;
      const words = title.querySelectorAll("[aria-hidden]").length;
      title.setAttribute("data-tm-title", "armed");
      once(
        title,
        0.25,
        () => {
          title.setAttribute("data-tm-title", "in");
          later(() => title.setAttribute("data-tm-title", "done"), words * RISE_MS + RISE_TOTAL_MS + 60);
        },
        cleanups,
      );
      cleanups.push(() => title.setAttribute("data-tm-title", ""));
    });

    root.querySelectorAll<HTMLElement>("[data-tm-keys]").forEach((keys) => {
      if (!belowFold(keys)) return;
      keys.setAttribute("data-tm-keys", "armed");
      once(keys, 0.9, () => keys.setAttribute("data-tm-keys", "in"), cleanups);
      cleanups.push(() => keys.setAttribute("data-tm-keys", ""));
    });

    root.querySelectorAll<HTMLElement>("[data-tm-type]").forEach((el) => {
      once(el, 0.6, () => typePlaceholder(el, cleanups), cleanups);
    });
  }

  return () => {
    timers.forEach((id) => window.clearTimeout(id));
    timers.clear();
    cleanups.splice(0).reverse().forEach((fn) => fn());
    root.removeAttribute("data-tm-live");
  };
}
