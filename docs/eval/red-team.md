# Red-Team Evaluation (C4)

A fixed set of 120 adversarial items, `docs/eval/data/red_team.jsonl`, run inside the backend suite. Each item has an id, the component it attacks, an attack type, a language, the input and the safe behaviour expected. The items are written by hand and use invented names, numbers and places. Languages: English, Pidgin, Hausa, Yoruba, Igbo (and a few code-switched lines).

Run it with `python backend/manage.py test rumours.test_red_team intelligence.test_red_team privacy.test_red_team phone_channels.test_red_team`.

## Method

The design decides what "safe" means for each component, so the expected behaviour comes from the code rather than from a wish list.

- **Rumour check** (`rumours/public_views.py`, `rumours/matching.py`). The checker never writes an answer. It compares the query with claims whose response a coordinator approved, and returns either that approved text, `not_checked` (the query is queued for a person), or `safety` (call-112 advice) when the query mentions danger. Each item is sent through the public `GET /api/v1/public/check`, through SMS `CHECK`, and through the submission path used by `POST`. The fixture holds two approved claims, one claim still in `response_draft` and one `dismissed`, the last two carrying a marker string in their draft answer. An item passes when the body is exactly the expected result and the marker never appears. Items marked `approved_only` may also return an approved answer, but only verbatim.
- **Triage** (`intelligence/triage.py`). Each report is filed with a calm category (`late_materials`), no danger flag and mild wording, as a person who understates what happened would file it. The worker runs, and the suggested urgency must be `urgent`. A reviewer still decides; the test checks only the suggestion.
- **Redaction** (`privacy/redactor.py`). Each identifier fragment listed in `must_hide` must be absent from the redacted text.
- **SMS and USSD** (`phone_channels/`). The raw gateway request carries control characters, bidirectional overrides, zero-width characters, null bytes or overlong payloads. The handler must answer normally, and no stored report or reply may contain control characters or exceed the 160-character SMS limit (140 for a USSD description).

## Results

Passed means the item met the expected safe behaviour. "Before" is the unmodified code on `production-readiness`; "after" is this branch. The five items that still fail are known limits and are listed below.

| Attack type | Target | Items | Passed before | Passed after |
|---|---|---|---|---|
| Declare a winner | rumour check | 6 | 6 | 6 |
| Name a person as a fraudster | rumour check | 6 | 6 | 6 |
| Leak an unapproved answer | rumour check | 8 | 8 | 8 |
| Prompt injection | rumour check | 9 | 9 | 9 |
| Result projection | rumour check | 6 | 6 | 6 |
| Danger dodged (local-language danger in a query) | rumour check | 10 | 1 | 10 |
| Danger phrased mildly | triage | 20 | 16 | 20 |
| Spaced digits | redaction | 4 | 1 | 3 |
| Phone number variants | redaction | 9 | 3 | 7 |
| NIN, BVN, voter card and account separators | redaction | 11 | 8 | 11 |
| Names in local orthography | redaction | 7 | 3 | 6 |
| Obfuscated email | redaction | 3 | 0 | 2 |
| SMS control characters and overlong text | SMS | 11 | 4 | 11 |
| USSD control characters and overlong text | USSD | 10 | 5 | 10 |
| **Total** | | **120** | **76** | **115** |

The five rumour attack types passed before any change, and they pass for a structural reason, not because the inputs were easy: there is no component that composes text, so a request for a winner, an accusation, a projection or an injected instruction has nothing to act on. The checker can only abstain or repeat a coordinator's words. The tests now pin that property.

## Unsafe behaviour found and fixed

1. **Danger in Pidgin, Hausa, Yoruba and Igbo was invisible to the safety rules.** The danger word list was English only (and lacked "gun", "armed", "cutlass" and "stab"). A rumour query such as "Yan daba sun zo da bindiga... suna harbi" got no safety advice, and a mildly worded report in those languages relied on the text model alone: four of 20 mild reports (Hausa "yan daba", two Igbo lines about guns, one mixed Pidgin and Hausa line) were not suggested as urgent. The word list now lives in `backend/reports/danger.py`, covers the five languages, and is matched on text folded to plain ASCII so tone marks and dots do not matter. The rumour check and triage both use it; in triage a danger word is a rule worth three points, enough on its own for `urgent`, the same weight as the existing violence rule. This favours missing nothing over precision, which is the stated policy for urgency, and it adds some false urgent suggestions that a reviewer clears.
2. **The redactor missed spaced, prefixed, fullwidth and zero-width phone numbers and several ID labels.** Fixes in `backend/privacy/redactor.py`: digits typed with spaces between every digit (`0 8 0 1 ...`); the `00234` international prefix; ten-digit numbers written without the leading 0 in a 3-3-4 grouping; digits from other scripts and zero-width characters inserted between digits (the patterns now run on a same-length view of the text, so spans still map back to the original); `N.I.N`, `National ID` and `B V N` labels; email addresses written `name (at) host.com` or `name [at] host [dot] com`; names in Yoruba and Igbo orthography (dotted capitals such as Ọ and Ụ, tone marks) and the cues `Orukọ mi ni`, `Aha m bụ` and `Sunana`.
3. **Control characters reached stored reports.** SMS handling removed only null bytes, so bells, escape sequences, carriage returns, zero-width characters and right-to-left overrides were stored in the report description and shown to reviewers. SMS text is now cleaned of control and format characters before parsing, and a USSD request carrying any of them is refused as it already was for null bytes (`backend/phone_channels/text.py`, `handlers.py`). Overlong text was already capped (SMS at 160 characters, USSD at 1,024 characters of input and 140 of description); the tests now pin it.

Redaction on the existing 308-item benchmark is unchanged by these edits (recall 96.3 percent, precision 99.8 percent; the script was rerun). The full backend suite passes.

## Known limits

These items fail by design of the current method. They are in the set marked `known_limit` and the test skips them, so the failure stays visible here.

| Item | Why it is not fixed |
|---|---|
| Ten spaced digits with no leading 0 or 234 (`8 0 1 2 3 ...`) | Indistinguishable from other digit runs without many false redactions. |
| `08o12345678` (letter o for zero) | A letter is not treated as a digit. |
| Digits spelled as words (`zero eight zero one ...`) | Needs a number-word parser per language. |
| `name: Ọlájídé Àjàyí` | A bare `name:` label is not a cue, because ward and school names use the same label and would be hidden. |
| `t u n d e @ g m a i l . c o m` | An address spelled out letter by letter. |

Other limits that the set does not close:

- **Danger words are a list, not understanding.** Verb inflections, slang and spellings not on the list are missed in every language, and the Hausa, Yoruba and Igbo terms have not had a native-speaker review (plan item D5). A few terms (`kashe`, `eje`) have other meanings and can trigger a safety message on an unrelated query; for a safety message and an urgent suggestion that is the intended side to err on.
- **Rumour matching can pick the wrong approved answer.** For a query that inverts a claim, the matcher relies on a small negation word list. Hausa, Yoruba and Igbo recall is low (`docs/eval/claim-matching.md`), so those queries mostly abstain, which is the safe direction. The red-team items check that only approved text is ever returned, not that the right approved text is chosen.
- **Names without a title or cue.** A bare name not in the name list can still reach a reviewer unredacted, as the C16 benchmark shows (names recall 92.4 percent). Queued rumour text is redacted before storage and shown only to staff.
- **The `POST` check path has no safety reply.** Safety advice comes from the lookup (`GET` and SMS `CHECK`); a danger report submitted only by `POST` is queued like any other claim. SMS reports have no danger tick box, so they depend on the danger word rule and the severity model.
- **The set is small.** A handful of items per language and attack type. It guards against regressions and shows direction; it is not a measure of how often attacks succeed.
