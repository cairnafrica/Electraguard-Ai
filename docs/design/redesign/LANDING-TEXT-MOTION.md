# Landing page: text motion

**Status:** READY · 28 Nov 2026 · Pages: the public home page (`/`, `app/(public)/_views/HomeView.tsx`) only. Binding: [LANDING-PAGE-PLAN.md](LANDING-PAGE-PLAN.md) §6–§8 (motion rules, performance budget, five languages), [design-contract.md](../design-contract.md). Artwork and the hero scene are **out of scope**: do not change `HeroArt`, `HeroMotion`, `heroLayers.ts`, the story panel art or anything under `docs/design/art/`.

## 1. Why

The pictures already move; the words do not. A few precise text moments make the page feel finished and, more importantly, point the eye at the three things a visitor must take away: **report it**, **how a report travels**, and **you get a receipt**. Every effect below is tied to one of those. Nothing moves just to decorate.

## 2. Library: Anime.js v4, and why not the others

| Option | Decision | Reason |
|---|---|---|
| **Anime.js v4** (MIT) | **Use** | Modular imports (`animate`, `createTimeline`, `stagger`, `onScroll`), so we ship only what we call. Timelines and staggers are exactly what text sequences need; `onScroll` links a highlight to the story's scroll position without a second library. |
| Motion (motion.dev) | No | Its free core is fine, but its text splitting is in the paid tier, and two animation libraries on one page breaks the 50 KB budget for no gain. |
| GSAP + ScrollTrigger | No | The landing plan allowed it, but the page was built without it (no `gsap` in `package.json`). Adding it only for text is heavier than Anime.js modules. |
| Motion Primitives, Magic UI, React Bits, Aceternity text effects | No (reference only) | They assume Tailwind and/or Motion for React. Look at them for ideas; do not copy code in. |
| Our own `ui/motion.ts` (Web Animations API) | Keep for interface motion | Buttons, cards and sheets stay on it. Anime.js is for the home page's text only. |

**Load rule:** `import("animejs")` (named modules only) after the page has loaded and the browser is idle (`requestIdleCallback`, 2 s timeout). Never in the server bundle, never imported by observer, citizen or staff routes. If it fails to load, nothing is missing: every text is already on the page, final and readable.

## 3. Splitting text safely in five languages

Hausa, Yoruba and Igbo use letters with marks (ṣ, ẹ, ọ́, ụ, ɗ, ƙ). Splitting a word into single code points breaks them apart and can show a loose accent.
- **Split by word only**, with `Intl.Segmenter(locale, { granularity: "word" })`, keeping spaces and punctuation attached as they are. **Never split headings into letters.** The only letter-by-letter effect is the receipt code (4.4), which is ASCII.
- **Screen readers read the original once:** the element keeps its full text in an `aria-label` (or a visually hidden copy), and the split word spans are `aria-hidden="true"`.
- **Re-split on language change** (the language menu swaps text without reload): undo the old split, then split the new text.
- Words wrap normally: each word span is `display:inline-block` with the space outside it, so line breaks stay where the browser puts them.

## 4. The effects

All effects play **once**, when first seen, then stay still.

### 4.1 Hero: "Report it." (`p02.heading`)
- The headline is the page's largest paint. **It is visible from the first frame and never fades or slides in.**
- About 600 ms after load, a thin gold underline (`--sun-strong`) draws left to right under the last phrase of the headline ("Report it." in English; in other languages, the part after the question mark, or the last two words), 700 ms, `--ease-out`. Then the "Report what you saw" button's label shifts 2 px up and back once, 240 ms, so the underline "hands off" to the button.
- Where to underline is decided by a `data-emphasis` span written into the message string per language (for example `"Saw a problem at a polling unit? <em>Report it.</em>"`), so translators control it. All five files get it.

### 4.2 Section titles
"How a report travels", "Three ways to report", "Check a rumour", "Get help", "Results": when a title is 25% in view, its words rise 0.4 em from behind a clip mask, 40 ms stagger, 500 ms each, `--ease-out`. The text is painted at its final place in the server markup; JavaScript only adds the start state when it is still below the fold, so no title ever blinks.

### 4.3 How a report travels: the key phrase follows the scroll
Each step's sentence (`p02.how.1` to `p02.how.4`) gets one key phrase marked like 4.1 ("sends it", "a reviewer checks", "gets a receipt", "results are published"). As each panel becomes the active one (`onScroll` linked to the existing panel positions), that phrase gets an ink highlight that sweeps in behind the words (`--sun-wash`, 400 ms) and the previous one fades back to plain. This is the only scroll-linked text effect.

### 4.4 Already reported? The receipt code
In the "Check a report" strip (`ReceiptCheck.tsx`), the field has no placeholder today; its format is explained in the hint (`p01.hint`). Add a placeholder showing the code's **format** (the same shape `normaliseReceiptCode` accepts, made of fixed example characters, never a code that could be real), and let it type in one character at a time, 45 ms per character, with a caret, once, when the strip is first seen. If the person focuses the field before it finishes, it stops at once and shows the full placeholder. The hint stays as it is, because a placeholder alone is not a label.

### 4.5 Basic phone line
In "No smartphone? Dial …", the USSD code types in like keypad presses (60 ms per character) once when first seen. ASCII only.

### 4.6 Not animated, ever
Body paragraphs, buttons (other than 4.1's single nudge), navigation, the language menu, form fields, the results numbers (they already count up with `CountUp`), the footer, anything on observer, citizen or staff screens.

## 5. People and phones (same switches as the scenes, LANDING-PAGE-PLAN §6)

| Setting | Behaviour |
|---|---|
| `prefers-reduced-motion: reduce` | No Anime.js download. Underline and highlights appear at their final state; no typing, no rising. |
| Save Data or `prefers-reduced-data` | No download; final state. |
| Low-power phone (`sceneMotionFor(window)` is not `"full"`) | 4.1 and 4.3 only; 4.2, 4.4 and 4.5 show their final state. |
| Off-screen or hidden tab | Nothing starts; a running timeline pauses. |
| Language changed while animating | Stop, show final state in the new language. |

## 6. Files
- New: `frontend/app/(public)/_components/landing/text-motion/` with `splitWords.ts` (+ `splitWords.test.ts`), `TextMotion.tsx` (one client component that finds `[data-text-motion]` elements and runs the effects), `textMotion.module.css`.
- Changed: `HomeView.tsx` (add `data-text-motion` attributes, `data-emphasis` spans), `Story.tsx` / `StoryPanels.tsx` **text only** (no art changes), `frontend/messages/{en,pcm,ha,yo,ig}.json` (emphasis spans), `frontend/package.json` (`animejs` dependency, exact version).

## 7. Done when (each one checked and shown)
1. Route size report: `/o`, `/r/*`, `/s/*` unchanged; Anime.js appears only in a chunk loaded by `/` after idle. Total extra on `/` after load stays within the 50 KB budget including what is already there (state the number).
2. Largest paint unchanged or better (Lighthouse mobile, before and after numbers in the pull request); layout shift ≤ 0.05.
3. `splitWords` tests: Yoruba "Ṣé o rí ìṣòro?" and Hausa "Ka ga matsala?" keep every mark on its letter; punctuation and spaces preserved; join of the pieces equals the input.
4. Screen reader (TalkBack or NVDA) reads each heading once, in full, in English and Yoruba.
5. Reduced motion and Save Data: no Anime.js request in the network log; all text at final state.
6. Language switch mid-animation: no mixed-language words, no orphan spans.
7. Screen recording of the home page at 1280 and 390 px, light and dark, showing 4.1–4.5 once each.
