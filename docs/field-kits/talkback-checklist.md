# TalkBack Checklist (Android Screen Reader)

Automated checks (axe-core, WCAG 2.2 AA) pass on every public and staff screen, but they cannot tell whether a blind user can actually file a report. This checklist is for one person with the Redmi phone, about 45 minutes.

## Set up

1. Connect the QA app as in [field operations](../field-operations.md) (Redmi USB steps).
2. Turn on TalkBack: **Settings → Additional settings → Accessibility → TalkBack** (on some Redmi models: **Settings → Accessibility**). Practise the gestures for two minutes:
   - swipe right or left to move to the next or previous item,
   - double-tap to activate,
   - swipe down then right to open the TalkBack menu.
3. Set **Display → Font size** to the largest step for one pass through the journey.
4. Record at the top of your notes: phone model, Android version, Chrome version, TalkBack version, language.

## How to mark

For each line write **Pass**, **Fail** or **Unclear**, and for any Fail write exactly what TalkBack said.

## Observer journey

| # | Check | Result | What TalkBack said |
|---|---|---|---|
| 1 | Sign-in page: the code and PIN fields are read with their labels ("Observer code, edit box") | | |
| 2 | A wrong PIN: the error is read out without moving your finger | | |
| 3 | Home: you can tell how many reports are waiting to send | | |
| 4 | New report, step 1: each of the ten categories is read as a choice, and the selected one says "selected" or "checked" | | |
| 5 | "Is anyone in danger now?": Yes and No are read as choices of one question | | |
| 6 | Each step: the step number is read ("Step 3 of 7") | | |
| 7 | Moving to the next step: focus goes to the new step's heading, not to the top of the page | | |
| 8 | Missing a required field: the problem is read out and you can find the field | | |
| 9 | Adding a photo: the button has a name, and "uploading" and "uploaded" are announced | | |
| 10 | Send: the receipt or "saved on phone" message is read out | | |
| 11 | With aeroplane mode on: "waiting to send" is announced, and "sent" later | | |
| 12 | Reviewer question in Messages: you can find it, read it and answer it | | |

## Citizen journey

| # | Check | Result | What TalkBack said |
|---|---|---|---|
| 13 | Home page: the two main actions are read as links or buttons with clear names | | |
| 14 | Language switch: the choice is read, and after switching the page is read in the new language | | |
| 15 | Report form: every field has a label | | |
| 16 | Receipt code: read character by character when you swipe through it | | |
| 17 | Status page: entering the receipt reads out the status | | |
| 18 | Rumour check: the answer, or "not checked yet", is read out after you submit | | |

## Every screen

| # | Check | Result | Notes |
|---|---|---|---|
| 19 | No button or link is read only as "button", "link" or "unlabelled" | | |
| 20 | Swiping through each screen gives a sensible order (top to bottom, no jumps) | | |
| 21 | Decorative images are skipped | | |
| 22 | At the largest font size nothing is cut off and no sideways scrolling is needed | | |
| 23 | Nothing changes or disappears before you can read it (no timeouts) | | |

## Send back

Send the filled tables. We will fix every Fail and record the results in the accessibility section of `docs/submission/EVALUATION.md`.
