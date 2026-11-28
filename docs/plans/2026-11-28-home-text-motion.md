# Home page text motion: finishing plan

**Date:** 28 Nov 2026 · **Branch:** `feat/home-text-motion` · **Page:** the public home (`/`) only.

## Goal

Finish the home page text motion so it can ship. Headings and a few key phrases move in a way that tells the page's three ideas (report it; see how a report travels; you get a receipt code). It works in all five languages, is still under reduced motion and Save Data, and costs nothing in speed, layout or accessibility.

## Context

- The work was started but not finished. What it has: a server-rendered word splitter (`WordTitle`), a 0-byte switch (`TextMotion`) that loads a small `engine.ts` after load and idle, CSS in `textMotion.module.css`, a typed USSD code (`KeyChars`), a typed receipt placeholder, and highlighted key phrases in "How a report travels". Notes: `docs/design/redesign/TEXT-MOTION-NOTES.md`. Background idea list: `LANDING-TEXT-MOTION.md` on `docs/ops-map-spec` (it picked Anime.js; the notes rejected it, and I agree, see below).
- The new strings were put in a side folder, `frontend/messages-extra/home/*.json`, read through `lib/i18n/home.ts`. The message checks (`npm run check`) only read `frontend/messages/*.json`, so these strings were never checked for key parity or font coverage.
- Product: Next.js 16, React 19, CSS modules, light mode only, Ink and Paper style.

## Done when

- The motion works on the real home page at 1440 and 390 wide, in all five languages.
- Screen readers read whole headings and sentences, never letters or word fragments.
- No layout shift, no hydration warnings, no new long tasks.
- Static under reduced motion and Save Data (including the first paint).
- All new strings are in `frontend/messages/*.json` with real translations.
- `npx tsc --noEmit`, `npx eslint .` (0 errors), `npm run check` and `npm run test:text-motion` pass.

## Verify by

Dev server on port 3422 only. Playwright recordings and stills at 1440 and 390, normal and reduced motion, plus Hausa and Yorùbá, saved to the session scratchpad `text-motion/` folder; console checked for hydration warnings; layout-shift and long-task observers read in the page; accessibility tree of the headings read. Look at every still before reporting.

## Problems found by reading the code, and the fix for each

| # | Problem | Why it matters | Fix |
|---|---|---|---|
| 1 | Strings live in `messages-extra/home/*.json` and `lib/i18n/home.ts`. | `npm run check` never sees them (no key parity, no glyph check), and it is a second string system for five strings. The size argument (keeping the English bundle small) is about 300 bytes. | Move them into `messages/*.json` as `p02.headingEmphasis` and `p02.how.panels.N.key`; read them with `t()`; delete `messages-extra/` and `lib/i18n/home.ts`; drop the `copy` prop. |
| 2 | `splitWords` uses `Intl.Segmenter`. `HomeView` is also rendered by a client component (`app/(dev)/dev/public/viewer.tsx`), so `WordTitle` can run on the server and in the browser. | Node's ICU and the browser's ICU can segment differently, which is a hydration mismatch. The segmenter's word rules are not needed: the rule is "split at breaking spaces only". | Replace it with one plain regular expression over breaking spaces (no-break spaces U+00A0, U+2007, U+202F excluded). Same output everywhere, no locale data. |
| 3 | Title mask: `clip-path: inset(-0.6em … 0 …)` on each word box while it rises. | The box is one line-height tall (1.04 at the hero, about 1.2 on titles), so descenders and the dots under Yorùbá and Igbo letters (ẹ ọ ṣ ị ụ) are cut off while the words rise, then pop in when the mask is removed. | Drop the mask. Words fade and rise 0.35 em. Nothing is ever clipped, so no mark can be cut. |
| 4 | Hero underline: `.emph` is `display: inline-block`. | An inline-block cannot wrap like text, so "Fi ìròyìn ránṣẹ́." or "Ka kai rahoto." at 390 wide changes where the headline breaks compared with the plain text, and can leave a short first line. | Keep `.emph` inline; draw the gold line as a background gradient at the foot of the text that grows from 0 to full width (with `box-decoration-break: clone`, so it follows a wrap). Paint only, once, on a few words. |
| 5 | Save Data: the hero underline starts from CSS at first paint and is only switched off when the script runs. | People on Save Data see the start of the animation. | Read the `Save-Data` request header on the server (the page is already dynamic: it reads the locale cookie) and render `data-tm="still"` into the first HTML. The CSS animation only runs when the root is not `still`. |
| 6 | The hero button "lift" (2 px nudge at 1.3 s). | It carries no meaning, it is the kind of attention gimmick the owner rejects, and the underline already points at "Report it". | Remove it. |
| 7 | USSD code split into one span per character inside a sentence. | Some screen readers (VoiceOver on iOS) stop on each span, so the code is read as eight separate items. | The code is written once as screen-reader text (`eg-sr-only`); the character boxes are `aria-hidden`. |
| 8 | Headings: `aria-label` on the heading, word boxes `aria-hidden`. | Correct and widely used; the heading's text content stays the plain sentence (copy, find in page). | Keep, and assert it in the browser check (accessibility tree shows whole headings in five languages). |
| 9 | Placeholder typewriter writes `input.placeholder` on every animation frame. | About 40 needless writes and repaints of the field. | Write only when the visible count changes. |
| 10 | Armed titles and the typed code are at `opacity: 0` until seen. | Printing the page, or a browser that never fires the observer, would leave them invisible. | `@media print` resets every start state. Start states are set only after the engine has loaded and only below the fold (already true). |
| 11 | When the engine starts while a story step is on screen, every highlight snaps off ("pre") before the active one sweeps back. | A visible blink if the page is reloaded mid-story. | Turn the highlight switch on only when the story section is entirely off screen; if it is on screen when the engine starts, wait until it has left the screen once. Nothing visible ever changes at start. |
| 12 | `textMotion.module.css` and the rule `[data-tm="still"] .emph::after` live in a no-preference media block; the reduced-motion rule is the media query itself. | Fine, but the Save Data rule needs to be in the same place (fix 5). | Folded into fix 4/5. |
| 13 | Tests read `messages-extra` and test the segmenter. | They must follow fix 1 and 2. | Rewrite: read `messages/*.json`; add "no-break space does not split" and "the split never changes the text" for every heading in five languages; key phrases found in their sentences; emphasis ends the headline. |
| 14 | Leftovers: `frontend/tm-shots.tmp.mjs` (a scratch script on another port), `docs/design/text-motion-shots/` (24 MB of stills and videos, including dark-mode shots of a light-only product), route-size reports measured before these fixes. | A repository is no place for 24 MB of review media, and dark shots describe a mode we do not ship. | Do not commit them. Recordings go to the scratchpad. The route-size text reports are small; keep them only if re-measured after the fixes, otherwise leave them out. |
| 15 | The notes describe the side folder, the lift and the mask. | Docs must match the code. | Update `TEXT-MOTION-NOTES.md` after the fixes. |

Not a problem (checked): the split happens in React on the server, so a language change re-renders the words in their final state; React does not reset the engine's `data-tm-*` attributes on a refresh, but the observers still hold the same DOM nodes, so an armed title still plays once. Layout shift is impossible by construction: every start state is `opacity` or `transform`, or a background. The engine is about 1 KB and runs a handful of `querySelectorAll` calls and observers after idle, so it cannot make a long task.

## Library choice

None. All effects are "set a start state, flip an attribute", which CSS transitions do; a library (Anime.js, Motion, GSAP) would add bytes and a request for no visible gain, and Motion's text splitting is paid. No new npm packages.

## Order

1. Fix 1 (strings into `messages/*.json`) and fix 13 (tests), so `npm run check` guards everything that follows.
2. Fix 2 (splitter).
3. Fixes 3, 4, 5, 6, 10, 12 (CSS and the Save-Data header).
4. Fixes 7, 9, 11 (components and engine).
5. Type check, lint, checks, tests.
6. Browser: recordings and stills, console, layout shift, long tasks, accessibility tree.
7. Fix 15 (notes), then commit with explicit paths (fix 14).

## What changed while implementing

- **Fix 4, second step.** Measuring layout shift showed the inline underline span still added shift: when the display font arrives after first paint, the headline re-wraps, and the separate phrase "Report it." moved as its own piece of text (CLS at 390: 0.031 on the committed home, 0.095 with the span). A metric-matched display fallback font fixed English but made Yorùbá worse (0.018 to 0.117), so it was dropped. Instead `HeroHeading` (a small client component) renders the headline as one plain text and adds the span only after `document.fonts.ready`. Measured CLS is now identical to the committed home in en, ha and yo at 1440 and 390. The remaining font-swap shift is pre-existing and is noted in `TEXT-MOTION-NOTES.md`.
- **Fix 7.** The screen-reader copy of the USSD code is `user-select: none`, so copying the sentence gives the code once.
