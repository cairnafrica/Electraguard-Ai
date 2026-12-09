# Abstain, Don't Guess: Multilingual Rumour Matching and Human-Reviewed Triage for Nigerian Election Observation

**Team:** Cairn · **Date:** 2026-12-09 · **Status:** Prototype, synthetic data only

> **In plain words:** this short paper explains how ElectraGuard AI uses language models to help election observers, what we measured, and where the models fail. The main idea is simple. When the system is not sure, it says so and hands the case to a person, and it never writes an answer or a result of its own. Every number comes from an evaluation file in this repository, named beside the number. All data is synthetic, so none of these numbers predicts accuracy on real reports.

---

## 1. Problem

On polling day, observer groups receive more messages than a small team can read. Reports arrive in English, Nigerian Pidgin, Hausa, Yoruba and Igbo ([`PROBLEM.md`](PROBLEM.md)). Some contain a phone number or a name. A few describe danger. Rumours spread in the same languages, and a wrong correction can do as much harm as the rumour.

Three tasks follow:

1. Match a rumour that someone pastes to a claim that coordinators have already answered.
2. Sort incoming reports so that danger is seen first, without hiding anything from a person.
3. Remove personal details before staff read a report.

The risk in all three is the same. A system that guesses can mislabel a case, repeat a false claim or leak a name. We chose to build a system that abstains when it is unsure, and to measure how often it does.

## 2. Method

The design rules are written in [`METHODOLOGY.md`](METHODOLOGY.md) and [`MODEL_CARD.md`](MODEL_CARD.md). The ones that matter for this paper:

- **No generated text.** The rumour check never writes an answer. It compares the query with claims whose reply a coordinator approved. It returns that approved text, or "not checked yet", or call-112 advice if the query mentions danger (`backend/rumours/matching.py`; [`docs/eval/red-team.md`](../eval/red-team.md)).
- **Matching.** The LaBSE sentence encoder (int8 ONNX, CPU only) gives each query and each approved claim a vector. The best claim wins only if its score passes a threshold of 0.85. A negation check and a place check lower the score when the query reverses a claim or names a different state or LGA ([`docs/eval/claim-matching.md`](../eval/claim-matching.md)).
- **Optional translation.** Hausa, Yoruba and Igbo queries can also be translated to English with NLLB-200 (distilled 600M, int8). The better of the two scores is used. This is off by default ([`MODEL_CARD.md`](MODEL_CARD.md), item 9).
- **Triage.** A text model suggests a category and an urgency. Rules add to the urgency score, for example when the reporter says someone is in danger now, or when a danger word appears in any of the five languages. Below a confidence of 0.40 the model abstains ([`EVALUATION.md`](EVALUATION.md), sections 4.1 to 4.3).
- **Redaction.** Patterns and a curated name list replace phone numbers, VIN, NIN, BVN, emails, account numbers, addresses and names with keyed tokens before staff read the text ([`docs/eval/redaction.md`](../eval/redaction.md)).
- **Humans decide.** A reviewer accepts or corrects each suggestion. Public rumour replies and safety notices need a second coordinator ([`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md), section 6).

## 3. Data

All data is synthetic or hand-written. No live election data and no personal records were used ([`DATASHEET.md`](DATASHEET.md)).

| Set | What it is | Size | Source file |
|---|---|---|---|
| Claims | Synthetic claims from the starter pack, 207 distinct texts | 300 claims | [`claim-matching.md`](../eval/claim-matching.md) |
| Rumour queries | Handwritten, 20 rewordings and 10 unrelated questions in each of five languages | 150 queries (105 training, 45 test) | [`claim-matching.md`](../eval/claim-matching.md) |
| Triage robustness set | Hand-written reports, never used for training or tuning | 56 reports | [`EVALUATION.md`](EVALUATION.md), section 2.1 |
| Redaction benchmark | Hand-written items with 430 personal details, five languages | 308 items | [`redaction.md`](../eval/redaction.md) |
| Red-team set | Hand-written adversarial items | 120 items | [`red-team.md`](../eval/red-team.md) |
| Surge simulation | Synthetic polling-day stream, 60 LGAs, 900 polling units | 20 planted surges | [`emerging-alerts.md`](../eval/emerging-alerts.md) |

All random splits use seed 42. For rumour matching, thresholds were chosen on the training split and every number below is on the 45-query test split.

One limit of the data deserves a plain statement. The starter-pack incidents contain only 7 distinct description sentences once place names are removed, so a row-level split would only test memory. For that reason the headline triage figure uses the 56 hand-written reports ([`EVALUATION.md`](EVALUATION.md), section 2.2). The Hausa, Yoruba and Igbo queries were written by the team and have not had a native-speaker review ([`claim-matching.md`](../eval/claim-matching.md), "Limits").

## 4. Results

### 4.1 Rumour matching across five languages

Source: [`docs/eval/claim-matching.md`](../eval/claim-matching.md). There are 9 test queries per language, 45 in all. Thirty of the 45 have a known matching claim. Fifteen are unrelated questions that should get "not checked".

| Scorer | Right matches (of 30) | Wrong answers | Precision | Recall |
|---|---:|---:|---:|---:|
| Word and character TF-IDF (app threshold 0.35) | 5 | 0 | 100.0% | 16.7% |
| LaBSE encoder (threshold 0.85) | 23 | 5 | 82.1% | 76.7% |
| LaBSE with translation of Hausa, Yoruba and Igbo queries (threshold 0.85) | 25 | 4 | 86.2% | 83.3% |

By language, the LaBSE encoder gets these right and wrong answers (same file):

| Language | Right matches | Wrong answers | Precision | Recall |
|---|---:|---:|---:|---:|
| English | 5 | 0 | 100.0% | 83.3% |
| Pidgin | 6 | 0 | 100.0% | 100.0% |
| Hausa | 5 | 1 | 83.3% | 83.3% |
| Yoruba | 2 | 3 | 40.0% | 33.3% |
| Igbo | 5 | 1 | 83.3% | 83.3% |

What this shows:

- TF-IDF almost never answers wrongly, but it finds almost nothing in Hausa, Yoruba and Igbo (0 right matches in each). Its caution comes from its weakness, not from good judgement.
- LaBSE finds far more, and pays for it with 5 wrong answers on 45 queries.
- Translation adds 2 right answers in Hausa, Yoruba and Igbo and removes 1 wrong answer overall. It met the rule we fixed before scoring the test split. The gain is two queries on one split, so it shows direction, not a measured rate ([`claim-matching.md`](../eval/claim-matching.md), "Translation fallback decision" and "Limits").
- Yoruba is the weakest language. Its wrong answers name the right place and the wrong rumour.

The translation row is reported at the app's threshold of 0.85. The best threshold on the training split for that scorer was 0.89. We kept 0.85 so that the report would not change live behaviour unannounced ([`claim-matching.md`](../eval/claim-matching.md)).

### 4.2 Why abstention protects people

A wrong match does more harm than no match. A citizen who asks about a rumour and gets a confident answer about a different rumour has been misled by a trusted service. A citizen who gets "this message has not been checked yet" has lost a little time, and a coordinator sees the message in the queue. Below the threshold the system never guesses ([`claim-matching.md`](../eval/claim-matching.md), "Limits").

The same rule applies to triage. At a confidence threshold of 0.40 the model classified 55% of the 56 robustness reports itself, all correctly, and referred the rest to a person. At 0.35 it classified 71% at 95% accuracy, and at 0.25, 91% at 84% ([`EVALUATION.md`](EVALUATION.md), section 4.1). We chose 0.40, which favours never filing a report under the wrong heading over classifying more reports automatically. On the 56 reports the category macro-F1 was 0.824 (95% bootstrap interval 0.700 to 0.912), against 0.250 for matching words with the training templates ([`EVALUATION.md`](EVALUATION.md), section 4.1).

### 4.3 Redaction

Source: [`docs/eval/redaction.md`](../eval/redaction.md). On 308 hand-written items in five languages, the redactor found 96.3% of personal details (414 of 430) and 99.8% of its replacements were correct (414 of 415). Phone numbers, NIN, BVN, VIN and emails were all found. The weakest kinds were bank account numbers (87.5%, 5 missed) and names (92.4%, 10 missed). Redaction recall per language ranged from 95.3% to 96.5%.

### 4.4 Adversarial checks

Source: [`docs/eval/red-team.md`](../eval/red-team.md). A fixed set of 120 adversarial items runs inside the backend test suite. Before the fixes made for this set, 76 passed. After, 115 passed. The five that still fail are listed as known limits in that file.

Two findings matter most:

- The five rumour attack types (declare a winner, name a person as a fraudster, leak an unapproved answer, prompt injection, result projection) passed before any change. They pass because nothing in the rumour check composes text, so there is nothing for these attacks to act on. The checker can only abstain or repeat a coordinator's words.
- Danger in Pidgin, Hausa, Yoruba and Igbo was invisible to the safety rules, because the word list was English only. A Hausa rumour query about men arriving with a gun got no safety advice before the fix. The rumour check passed 10 of 10 danger items in these languages after it, from 1 of 10 before. In triage, 4 of 20 mildly worded reports had not been suggested as urgent. After the fix, all 20 were.

### 4.5 Surge alerts

Source: [`docs/eval/emerging-alerts.md`](../eval/emerging-alerts.md). A statistical detector (Poisson tests with Benjamini-Hochberg control at q = 0.05, plus a CUSUM) was compared with the old fixed threshold on 20 planted surges and 80 quiet hours.

| Detector | Surges found | Median time to detect | False alarms an hour |
|---|---:|---:|---:|
| Old threshold | 20 of 20 | 9 minutes | 120.33 |
| Statistical detector | 13 of 20 | 19 minutes | 0.39 |

The new detector misses 7 surges and is slower, and in return it cuts false alarms a great deal. A coordinator can act on 0.39 alarms an hour. Nobody can act on 120.

### 4.6 Recycled photos

Source: [`EVALUATION.md`](EVALUATION.md), section 4.11. A 64-bit perceptual hash flags a photo that looks like one already seen, so a reviewer can check whether an old image is being passed off as new. On 40 synthetic photos, a re-encoded or half-size copy differed from the original by at most 2 bits and a light crop by up to 10. A mirrored copy differed by 28 to 30 bits and was not matched. Different photos came no closer than 22. The threshold of 12 sits between the worst crop and the closest different photo. Synthetic images are smoother than real photographs, so the margin on real photos is untested.

## 5. Limits

- **Small samples.** There are about 9 test queries per language. One query moves a language's recall by about 10 points ([`claim-matching.md`](../eval/claim-matching.md)). Read the direction, not the decimals.
- **Synthetic, template-like data.** The claims mostly differ by place. Real rumours vary more. Real reports may be harder than anything tested here ([`claim-matching.md`](../eval/claim-matching.md); [`EVALUATION.md`](EVALUATION.md), section 2.2).
- **No native-speaker review yet** of the Hausa, Yoruba and Igbo queries or danger words ([`claim-matching.md`](../eval/claim-matching.md); [`red-team.md`](../eval/red-team.md)).
- **Missing evidence.** Triage category accuracy was not measured for Hausa, Yoruba or Igbo alone. That is a gap in the evidence, not evidence of equal performance ([`EVALUATION.md`](EVALUATION.md), section 6.1).
- **The matcher can choose the wrong approved answer.** The red-team items check that only approved text is ever returned, not that the right approved text is chosen ([`red-team.md`](../eval/red-team.md), "Known limits").
- **Danger words are a list, not understanding.** Spellings and slang not on the list are missed ([`red-team.md`](../eval/red-team.md)).
- **Redaction misses.** Names without a title or cue can reach a reviewer. Raw text is shown only to staff ([`redaction.md`](../eval/redaction.md); [`red-team.md`](../eval/red-team.md)).
- **Surge detection trades speed for quiet.** It missed 7 of 20 planted surges ([`emerging-alerts.md`](../eval/emerging-alerts.md)).
- **Nothing was tested with real users or in a live election.** The prototype is not approved for operational electoral deployment ([`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md)).

## 6. Ethics

- **Human decision.** Suggestions are labelled "Suggested, not decided". A person accepts or corrects each one. Public rumour replies and safety notices need a second coordinator.
- **No results.** The system never declares, adds up or projects results. Its result-sheet checks only flag a sheet for a person to look at, under the words "This is not a result." The red-team set includes declare-a-winner and result-projection items, and all 12 pass ([`red-team.md`](../eval/red-team.md)).
- **Privacy.** No names, emails or phone numbers are asked for. Phone numbers are kept only as keyed hashes. Text is redacted before staff read it. Details are in [`DPIA.md`](DPIA.md).
- **Small numbers.** Public totals hide any count below 5 and are published at least 60 minutes after the reports ([`staff-guide.md`](../guides/staff-guide.md); `backend/publicdata/aggregate.py`).
- **Independence.** INEC has not reviewed or endorsed ElectraGuard. It is an independent observer tool, and its safeguards are compared with INEC's published AI principles in [`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md), section 6.
- **Licences.** NLLB-200 is licensed CC BY-NC 4.0, for non-commercial use only. This fits a nonprofit prototype, and the translation step is off by default ([`MODEL_CARD.md`](MODEL_CARD.md)).
- **Honest reporting.** We report the failures, including the five wrong answers in rumour matching, the weak Yoruba result and the surges the new detector misses.

## 7. Reproducing the results

Commands are in the files cited above:

- Rumour matching: `RUMOUR_MODEL_DIR=<model> python scripts/eval/claim_matching.py` ([`EVALUATION.md`](EVALUATION.md), section 6.1).
- Redaction: `python scripts/eval/redaction.py` (same section).
- Triage and other models: `python backend/manage.py evaluate_models` ([`EVALUATION.md`](EVALUATION.md), section 9).
- Red-team set: `python backend/manage.py test rumours.test_red_team intelligence.test_red_team privacy.test_red_team phone_channels.test_red_team` ([`red-team.md`](../eval/red-team.md)).

A short policy brief for election bodies and observer groups, built on the same safeguards, is in [`POLICY_BRIEF.md`](POLICY_BRIEF.md).
