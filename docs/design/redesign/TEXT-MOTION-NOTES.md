# Home page text motion: notes

**Status:** BUILT · 28 Nov 2026 · Page: the public home (`/`) only. Idea list: `LANDING-TEXT-MOTION.md`; rules: `LANDING-PAGE-PLAN.md` §6–§8. Finishing plan and the problems fixed: `docs/plans/2026-11-28-home-text-motion.md`.

The page should leave three things behind: **report it**, **see how a report travels**, **you get a receipt code**. Every effect below serves one of them. All play once, when first seen, then stay still. The artwork, hero scene and story art are untouched.

## What each effect does

| # | Where | Effect | Message |
|---|---|---|---|
| 1 | Hero headline | "Report it." (per language, `p02.headingEmphasis`) is final from the first frame. Once the fonts have loaded, a gold line (`--sun-strong`) draws under that last phrase (250 ms delay, 700 ms). CSS animation; the span is added by `HeroHeading`. The phrase stays inline text, so the headline wraps exactly as before; the line follows a wrap. | report it |
| 2 | Section titles (How a report travels, Three ways to report, Heard a rumour, Questions, Reviewed results) | When 25 % in view, the words fade and rise 0.35 em, 50 ms apart, 600 ms each. Only titles still below the fold are armed, so no title blinks. No mask, so descenders and the dots under ẹ ọ ṣ ị ụ are never cut. | how a report travels (it leads the eye down the page) |
| 3 | How a report travels | One key phrase per step (`p02.how.panels.N.key`) is highlighted (`--sun-tint` sweeps in behind the words, 400 ms) while its step is in the middle of the screen, and sweeps back when the step leaves. Wide screens follow the story's own `[data-active]`; phones follow a middle-band observer. Until the effects load, and under reduced motion, all six phrases are highlighted. The switch is flipped only while the story is off screen. | how a report travels |
| 4 | Check strip | The receipt field's placeholder, the pattern `EG-XXXX-XXXX`, types in once at 45 ms per character with a `|` caret. Focus or typing stops it and shows the full pattern. The hint stays (a placeholder is not a label). The pattern fails the check symbol, so it can never be a real code (pinned by a test). | you get a receipt code |
| 5 | Basic phone line | The USSD code `*347*88#` types in like keypad presses (60 ms per character) when first seen. Only runs when the line starts below the fold; on desktop it is on screen at load and stays as it is. | report it (no smartphone needed) |

Not animated: body text, buttons, navigation, language menu, form fields, results numbers (they already count up), footer, observer, citizen and staff screens. The first build also lifted the hero button 2 px at 1.3 s; that was removed, as it said nothing the underline does not.

## Libraries

**Chosen: none.** Plain CSS (transitions, keyframes, `transform`, `opacity`, backgrounds) plus about 130 lines of our own script. All five effects are "set a start state, then flip an attribute", which CSS does with no code; the only timed script is the placeholder typewriter (a `requestAnimationFrame` loop that writes only when a character is added).

| Option | Decision | Why |
|---|---|---|
| Anime.js v4 (the idea list's pick) | Rejected | A timeline engine for five effects that are CSS transitions. Its `onScroll` is not needed: the story already tells us the active step. |
| Motion (motion.dev) | Rejected | Same reasoning; its text splitting is a paid feature. |
| GSAP + ScrollTrigger | Rejected | Not in this app; heaviest option. |
| Motion Primitives, React Bits, Magic UI, Aceternity | Rejected for code | They assume Tailwind and/or Motion. Used only for ideas (word rise, typewriter). |
| `ui/motion.ts` (Web Animations API) | Not needed | Start states must be painted by CSS before any script runs, so CSS transitions fit better. |

The script is split in two: `TextMotion.tsx` (a tiny switch in the page's own chunk) and `engine.ts` (a lazy chunk fetched with `import()` after load and idle, only when motion is allowed).

## Strings

`p02.headingEmphasis` (the last phrase of `p02.heading`) and `p02.how.panels.N.key` (a phrase inside `p02.how.panels.N.body`) live in `frontend/messages/*.json` with every other string, so `npm run check` covers key parity and font coverage. If a phrase is not found in its sentence, the sentence is simply plain. `npm run test:text-motion` checks that every phrase is found, once, in all five languages.

## Five languages and screen readers

- Titles are split **by word only**, at breaking spaces, with one plain regular expression (`splitWords.ts`): no locale data, so the server and the browser always split the same way (no hydration mismatch). Hyphenated words ("ìwé-ẹ̀rí"), apostrophes ("n'ebe") and no-break spaces stay whole; precomposed and combining marks stay on their letters. Letters are never split, except the ASCII USSD code.
- The split happens in React on the server, so a language change re-renders the words in their final state.
- Each split heading carries the full text once in `aria-label`; the word boxes are `aria-hidden`. The hero headline is not split. The USSD code is written once as screen-reader text and its character boxes are `aria-hidden`; the screen-reader copy is not selectable, so copying the sentence gives the code once.

## Layout

- Words, highlights and the placeholder are in the server markup in their final state (the underline is decoration and is added once the fonts are in). Start states are `opacity`, `transform` or a background, and are only added to things off screen, so nothing can shift.
- The hero headline is one plain text in the server markup. `HeroHeading` wraps "Report it." in its underline span only after `document.fonts.ready`. Wrapping it earlier made the phrase a separate piece of text, and when the font swap re-wrapped the headline (the display font arrives after first paint in development and on slow networks) that piece counted as a layout shift of its own: CLS at 390 went from 0.031 to 0.095. Deferred, the measured CLS equals the committed home in en, ha and yo at 1440 and 390.
- Pre-existing, not caused by this work: the headline still re-wraps when Noto Sans Display arrives, because the general fallback is about 8 % narrower than the display face at heading weights (CLS 0.006 to 0.031 on the committed home). A metric-matched display fallback (Arial Bold at about 101 %) fixed English but made Yorùbá worse, so it was left out; preloading the Latin-extended and marks subsets for non-English pages is the better fix.
- Print shows the finished page.

## People and phones

| Setting | Behaviour |
|---|---|
| Reduced motion | `data-tm="still"`; the engine is never downloaded; the underline and highlights are in their final state, nothing types or rises. |
| Save Data | The server reads the `Save-Data: on` request header and writes `data-tm="still"` into the first HTML, so even the CSS underline never starts. The switch also checks `navigator.connection.saveData` and `prefers-reduced-data`. |
| Low-power phone (`sceneMotionFor` = "ambient") | Underline and story highlights run; title rise, typed placeholder and typed USSD code show their final state. |
| Hidden tab | The typewriter uses `requestAnimationFrame`, which pauses; effects start only when seen. |
| Language change | The server render replaces the words in their final state; the typewriter stops when the field is used or the page unmounts. |
| Print | Every start state is reset. |
| Download fails | Nothing is missing; the page is already complete. |

Known limit: the highlight sweep and the underline animate a background (paint only, a few words, once), which the design spec's compositor-only rule does not list. Both are small and one-off; a transform-based underline would need an inline-block, which changes how the headline wraps.
