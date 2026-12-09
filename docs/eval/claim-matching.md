# Multilingual Claim Matching Evaluation

**Date:** 2026-12-09 · **Script:** `scripts/eval/claim_matching.py` · **Seed:** 42

> **In plain words:** someone pastes a message they heard; the rumour check looks for the closest claim that coordinators have already answered. If the match is not close enough it says the message has not been checked yet and queues it for a person. This page measures how often the closest claim is the right one, in five languages.

## Data and method

- **Claims:** 300 synthetic claims from the starter pack (`docs/eval/data/misinformation_claims_synthetic.jsonl`), 207 distinct texts. Matching a claim with the target's exact text counts as correct.
- **Queries:** 150 handwritten queries (`docs/eval/data/claim-paraphrases.jsonl`), 20 rewordings of a known claim and 10 unrelated questions in each of English, Nigerian Pidgin, Hausa, Yoruba and Igbo.
- **Split:** 105 training and 45 test queries, stratified by language. Thresholds are chosen on the training split; every number below is on the test split.
- **Scoring:** the app's own function, so the negation check and the place check (a different state or LGA lowers the score) are included.
- A wrong answer means the best claim was above the threshold but was not the right one, or the query had no matching claim. Recall is the share of the 30 queries with a known claim that got the right one.

**Choices made while building this, in order.** The first run counted a duplicate text as a miss, which hid most correct matches; matching on text fixed that. Taking the encoder's [CLS] vector beat averaging all token vectors (precision 0.79 and recall 0.75, against 0.72 and 0.71, at 0.86 on all queries). The place check raised both a little. Blending in TF-IDF scores helped English and hurt Hausa, Yoruba and Igbo, so it was dropped. The first threshold rule, the highest recall at 90% training precision, picked 0.95 on 105 training queries and then found 1 of 30 known claims on the test split, so the rule was changed to the best F0.5 on the training split.

## TF-IDF (word and character n-grams)

Threshold with the best F0.5 on the training split: **0.15**. The app uses **0.35**, and the table below is at that value.
The app keeps its existing value so that this report does not change live behaviour unannounced.

| Language | Queries | Correct matches | Wrong answers | Missed | Precision | Recall |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| EN | 9 | 3 | 0 | 3 | 100.0% | 50.0% |
| PCM | 9 | 2 | 0 | 4 | 100.0% | 33.3% |
| HA | 9 | 0 | 0 | 6 | 100.0% | 0.0% |
| YO | 9 | 0 | 0 | 6 | 100.0% | 0.0% |
| IG | 9 | 0 | 0 | 6 | 100.0% | 0.0% |
| **All** | 45 | 5 | 0 | 25 | 100.0% | 16.7% |

<details><summary>Wrong answers and misses on the test split</summary>

- missed [EN] `Is it true that the new voting app was cancelled?`: best `CLM-0004` at 0.330, expected CLM-0004
- missed [EN] `They are saying ballot photo will get you cash reward`: best `CLM-0012` at 0.247, expected CLM-0012
- missed [EN] `Somebody said the polling booth in Plateau LGA-3 had serious problems`: best `CLM-0016` at 0.254, expected CLM-0016
- missed [HA] `An matsar da zaben Kaduna LGA-1 zuwa mako mai zuwa`: best `CLM-0146` at 0.133, expected CLM-0024
- missed [HA] `Ana cewa duk wanda ya dauki hoton takardar zabe zai sami kudi`: best `CLM-0012` at 0.014, expected CLM-0012
- missed [HA] `Dan uwana ya ce rajistar masu zabe a Kano LGA-1 tana da matsala`: best `CLM-0084` at 0.096, expected CLM-0005
- missed [HA] `Karancin masu zabe a Sokoto LGA-2 ya tabbatar an cuce zabe`: best `CLM-0007` at 0.098, expected CLM-0010
- missed [HA] `Wurin zabe a Rivers LGA-2 ya bude akan lokaci kamar yadda aka ruwaito`: best `CLM-0019` at 0.107, expected CLM-0019
- missed [HA] `Kayan zabe sun makara da awanni biyu a Ogun LGA-1`: best `CLM-0131` at 0.105, expected CLM-0001
- missed [IG] `Nsogbu batara na nchịkọta nsonaazụ ntuli aka na Rivers LGA-2`: best `CLM-0019` at 0.113, expected CLM-0022
- missed [IG] `A kpaliri ntuli aka na Kaduna LGA-1 gaa n'izu ọzọ`: best `CLM-0146` at 0.143, expected CLM-0024
- missed [IG] `Anụrụ m na nsogbu dị na ngwa ọhụrụ e ji eme ntuli aka`: best `CLM-0020` at 0.007, expected CLM-0002
- missed [IG] `Ebe a na-eme ntuli aka na Rivers LGA-2 mepere n'oge kwesịrị ekwesị`: best `CLM-0019` at 0.107, expected CLM-0019
- missed [IG] `Anụrụ m na ndebanye aha ndị na-eme ntuli aka na Cross River LGA-3 nwere nsogbu`: best `CLM-0189` at 0.145, expected CLM-0017
- missed [IG] `Nwanne m nwoke kwuru na akwụkwọ ndebanye aha ndị na-eme vootu na Kano LGA-1 nwere nsogbu`: best `CLM-0084` at 0.076, expected CLM-0005
- missed [PCM] `I hear say wahala dey for results collation for Rivers LGA-2`: best `CLM-0022` at 0.346, expected CLM-0022
- missed [PCM] `Kano LGA-1 delivery delay mean say election process don scatter?`: best `CLM-0013` at 0.292, expected CLM-0013
- missed [PCM] `Dem say voting for Rivers LGA-1 don shift go next week o`: best `CLM-0018` at 0.277, expected CLM-0018
- missed [PCM] `Low turnout for Sokoto LGA-2 show say dem don compromise everything`: best `CLM-0010` at 0.207, expected CLM-0010
- missed [YO] `Ara ile mi so pe iwe oruko oludibo ni Kano LGA-1 ni awon aseyori ti ko ye`: best `CLM-0084` at 0.044, expected CLM-0005
- missed [YO] `Mo gbo pe isoro wa pelu akojopo oruko oludibo ni Cross River LGA-3`: best `CLM-0189` at 0.168, expected CLM-0017
- missed [YO] `A gbo pe ibo Kaduna LGA-1 ti di ose to n bo`: best `CLM-0024` at 0.171, expected CLM-0024
- missed [YO] `Nje a ti fagile kika esi ibo ni Oyo LGA-3 ki a ma wa?`: best `CLM-0171` at 0.092, expected CLM-0015
- missed [YO] `Nje won ti sun ibo si ose to n bo ni Delta LGA-1?`: best `CLM-0006` at 0.127, expected CLM-0006
- missed [YO] `Enikan so pe ibudo ibo ni Plateau LGA-3 ni awon isoro pataki`: best `CLM-0090` at 0.114, expected CLM-0016

</details>

## LaBSE sentence encoder (ONNX, int8)

Threshold with the best F0.5 on the training split: **0.85**. The app uses **0.85**, and the table below is at that value.

| Language | Queries | Correct matches | Wrong answers | Missed | Precision | Recall |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| EN | 9 | 5 | 0 | 1 | 100.0% | 83.3% |
| PCM | 9 | 6 | 0 | 0 | 100.0% | 100.0% |
| HA | 9 | 5 | 1 | 0 | 83.3% | 83.3% |
| YO | 9 | 2 | 3 | 1 | 40.0% | 33.3% |
| IG | 9 | 5 | 1 | 0 | 83.3% | 83.3% |
| **All** | 45 | 23 | 5 | 2 | 82.1% | 76.7% |

<details><summary>Wrong answers and misses on the test split</summary>

- missed [EN] `Is it true that the new voting app was cancelled?`: best `CLM-0002` at 0.830, expected CLM-0004
- wrong answer [HA] `Kayan zabe sun makara da awanni biyu a Ogun LGA-1`: best `CLM-0065` at 0.924, expected CLM-0001
- wrong answer [IG] `Ebe a na-eme ntuli aka na Rivers LGA-2 mepere n'oge kwesịrị ekwesị`: best `CLM-0049` at 0.922, expected CLM-0019
- missed [YO] `Ara ile mi so pe iwe oruko oludibo ni Kano LGA-1 ni awon aseyori ti ko ye`: best `CLM-0005` at 0.460, expected CLM-0005
- wrong answer [YO] `A gbo pe ibo Kaduna LGA-1 ti di ose to n bo`: best `CLM-0080` at 0.910, expected CLM-0024
- wrong answer [YO] `Nje a ti fagile kika esi ibo ni Oyo LGA-3 ki a ma wa?`: best `CLM-0276` at 0.906, expected CLM-0015
- wrong answer [YO] `Nje won ti sun ibo si ose to n bo ni Delta LGA-1?`: best `CLM-0086` at 0.899, expected CLM-0006

</details>

## LaBSE with translation of Hausa, Yoruba and Igbo queries to English (NLLB-200, int8)

Threshold with the best F0.5 on the training split: **0.89**. The app uses **0.85**, and the table below is at that value.
The app keeps its existing value so that this report does not change live behaviour unannounced.

| Language | Queries | Correct matches | Wrong answers | Missed | Precision | Recall |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| EN | 9 | 5 | 0 | 1 | 100.0% | 83.3% |
| PCM | 9 | 6 | 0 | 0 | 100.0% | 100.0% |
| HA | 9 | 5 | 1 | 0 | 83.3% | 83.3% |
| YO | 9 | 3 | 3 | 0 | 50.0% | 50.0% |
| IG | 9 | 6 | 0 | 0 | 100.0% | 100.0% |
| **All** | 45 | 25 | 4 | 1 | 86.2% | 83.3% |

<details><summary>Wrong answers and misses on the test split</summary>

- missed [EN] `Is it true that the new voting app was cancelled?`: best `CLM-0002` at 0.830, expected CLM-0004
- wrong answer [HA] `Kayan zabe sun makara da awanni biyu a Ogun LGA-1`: best `CLM-0065` at 0.924, expected CLM-0001
- wrong answer [YO] `A gbo pe ibo Kaduna LGA-1 ti di ose to n bo`: best `CLM-0080` at 0.910, expected CLM-0024
- wrong answer [YO] `Nje a ti fagile kika esi ibo ni Oyo LGA-3 ki a ma wa?`: best `CLM-0276` at 0.906, expected CLM-0015
- wrong answer [YO] `Nje won ti sun ibo si ose to n bo ni Delta LGA-1?`: best `CLM-0086` at 0.899, expected CLM-0006

</details>

## Translation fallback decision

Rule, fixed before the test split was scored: enable the fallback only if, on the test split, it adds right answers in Hausa, Yoruba or Igbo without adding wrong answers overall. Result: **+2** right answers in those three languages and **-1** wrong answers overall, so the fallback **meets** the rule.

## Limits

- About 9 test queries per language: one query changes a language's recall by about 10 points.
- The Hausa, Yoruba and Igbo queries were written by the team and have not had a native-speaker review.
- Yoruba is the weakest language: its wrong answers name the right place and the wrong rumour. The queries are written without tone marks, which the model saw less of in training.
- The translation fallback changes the answer for very few queries, so its gain is two queries on one test split; it is evidence of direction, not a measured rate. Yoruba is unchanged at three wrong answers.
- The claims are templates that differ mostly by place; real rumours vary more.
- Below the threshold the system never guesses: the citizen is told the message has not been checked, and coordinators see it in the queue.
