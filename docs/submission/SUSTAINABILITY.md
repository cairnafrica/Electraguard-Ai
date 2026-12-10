# Sustainability: Who Runs ElectraGuard After the Hackathon

**Team:** Cairn · **Date:** 2026-12-09 · **Status:** Prototype, plan stated as options

> **In plain words:** ElectraGuard is meant to be run by an accredited observer organisation, not by the hackathon team and not by an electoral body. It is cheap to run for one election day, its code and documents are open, and this page says what it costs, who keeps it working, how it is handed over and how it could be funded. The funding ideas are options. None is promised or agreed.

---

## 1. Who runs it

**The operator is an accredited election observation organisation.** [`PRODUCTION.md`](../../PRODUCTION.md) sets the boundary: one accountable observation organisation per deployment, with a named data owner, an incident lead and an approver. The organisation runs the situation room and uses the staff console. It recruits and trains the observers, prints the code cards and answers to its own members and to the law.

**Team Cairn's proposed role** after the hackathon is to hand over the code, the documents and a handover session (section 5), and to help with questions about the open repository. The team does not propose to run a live election service or to hold election data. How much help the team can give depends on its time, and has not been agreed with any operator.

**What an operator must do first.** The open gates are written in [`PRODUCTION.md`](../../PRODUCTION.md) ("Release decision") and [`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md). In short: approve the operating mandate and data policy, complete the data protection steps in [`DPIA.md`](DPIA.md), obtain a verified deployment, run field and accessibility tests on the phones observers will use, and open to a small, bounded group first. No real observation records should be collected before these close.

## 2. What it costs

All figures come from [`LOAD_AND_COST.md`](LOAD_AND_COST.md). They are planning estimates, not bills. Nothing has been deployed to Azure yet.

**One election day, by number of observers** (compute for 24 hours; database, storage and traffic are extra):

| | 1,000 observers | 10,000 observers | 50,000 observers |
|---|---:|---:|---:|
| Azure Container Apps, 24 hours of compute | $13 | $26 | $119 |
| Hetzner dedicated-vCPU servers, 24 hours | $7 (2 servers) | $14 (4 servers) | $47 (14 servers) |

**Small deployment, whole budget.** For 1,000 observers and 3,000 reports with photos, the estimate is **$5.18** for one day of compute with 30 days of retained data, or about **$42.60** if both compute tiers run for the whole month. That estimate was priced on App Service plans and a database server; the deployment files in `deploy/azure/` use Azure Container Apps, so the compute lines need repricing ([`LOAD_AND_COST.md`](LOAD_AND_COST.md)).

**What the figures leave out.** Taxes, SMS gateway charges, premium monitoring, high availability and staff time are excluded. The SMS number and USSD code in the prototype are test values; a real short code must be leased from a telecom operator ([`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md)). People are the larger cost: reviewers, coordinators, observer training and printing cards. We have not estimated them.

**Models cost nothing to license for this use, with one limit** (section 3).

## 3. Open licences

| Part | Licence | Source |
|---|---|---|
| ElectraGuard code | MIT | [`LICENSE`](../../LICENSE) |
| Documentation (`docs/`) and data (`data/`), including synthetic datasets and evaluation sets | Creative Commons Attribution 4.0 | [`README.md`](../../README.md), "Licence" |
| LaBSE sentence encoder (rumour matching) | Apache License 2.0, published by Google; the ONNX export is Xenova/LaBSE | [`MODEL_CARD.md`](MODEL_CARD.md), item 9 |
| NLLB-200 distilled 600M (optional translation) | **CC BY-NC 4.0, non-commercial use only**; the int8 conversion is JustFrederik/nllb-200-distilled-600M-ct2-int8 | [`MODEL_CARD.md`](MODEL_CARD.md), item 9 |
| Official starter-pack files | The licence the organisers gave them | [`README.md`](../../README.md), "Licence" |

Two consequences for an operator:

- The code, documents and LaBSE model can be used, changed and shared freely, including by a commercial service, under the terms above.
- NLLB-200 allows non-commercial use only. Translation is **off by default** (`RUMOUR_TRANSLATION_DIR` is unset). A nonprofit observer organisation may turn it on. A commercial operator must not, and without it the rumour check still works through the LaBSE encoder alone ([`MODEL_CARD.md`](MODEL_CARD.md)). With translation off, the measured result in [`docs/eval/claim-matching.md`](../eval/claim-matching.md) is 23 of 30 known claims found, against 25 of 30 with it.
- MMS-TTS (the Listen voices) also allows non-commercial use only. Spoken answers are **off by default** (`RUMOUR_SPEECH_DIR` is unset) and the check page works without them.

## 4. Maintenance

What keeps the system dependable is already in the repository:

- **Tests.** The backend test suite and the browser tests run in CI on each pull request ([`README.md`](../../README.md), "Tests and checks").
- **Security scans.** Four free scanners run in CI ([`SECURITY_SCANS.md`](SECURITY_SCANS.md)).
- **Backup and restore.** An encrypted backup is restored and checked in CI ([`RESILIENCE.md`](RESILIENCE.md)).
- **Evaluation.** The evaluation commands are repeatable with seed 42 ([`EVALUATION.md`](EVALUATION.md), section 9). They should be rerun when a model, a threshold or the claim list changes.
- **Dependencies.** Backend requirements are pinned in `backend/requirements.txt` and the frontend has a lockfile ([`CONTRIBUTING.md`](../../CONTRIBUTING.md)). Updating them is routine work that needs a named person.

Ongoing work for the maintainer, in the order we would do it:

1. Keep dependencies and the server image current, and rerun the tests and scans after each update.
2. Before each election, rerun the evaluations and the red-team set, and refresh the approved answers.
3. Arrange native-speaker review of the Hausa, Yoruba and Igbo test queries and danger words, which has not yet been done ([`claim-matching.md`](../eval/claim-matching.md)).
4. Measure the audit lock before claiming more than 10,000 observers in a single organisation ([`LOAD_AND_COST.md`](LOAD_AND_COST.md), "What could break first").
5. Repeat the load test on the real deployment, since the figures above come from one shared four-CPU machine.

## 5. Handover

A new operator, or a new maintainer, should be able to start from the repository alone. Handover consists of:

- **The documents.** [`engineering-handoff.md`](../engineering-handoff.md) (state of the work and how to verify it), [`ARCHITECTURE.md`](ARCHITECTURE.md), [`API_REFERENCE.md`](API_REFERENCE.md), [`field-operations.md`](../field-operations.md), [`azure-deployment.md`](../azure-deployment.md) and [`RESILIENCE.md`](RESILIENCE.md).
- **The guides.** For each role: [observer](../guides/observer-guide.md), [staff](../guides/staff-guide.md) and [citizen](../guides/citizen-guide.md), plus the [polling-day walkthrough](../guides/polling-day-walkthrough.md).
- **A rehearsal.** The [demo](../demo/RUN-THE-DEMO.md) runs a seeded synthetic polling day, which the new team can use to train staff.
- **A handover session**, proposed to be led by the Cairn team: the code, the deployment, the evaluation and the known limits.
- **Secrets stay with the operator.** The repository holds none. The operator creates its own keys, accounts and backup passphrase.

## 6. Funding options

These are options the operator or its partners could consider. None is committed.

- **Observer organisation budget.** The compute cost for an election day is small (section 2). The main spending is people and training, which an observer organisation already budgets for in an election year.
- **Programme grants.** Donors and foundations that fund election integrity, civic technology or media literacy could cover staff, training and a short-code lease.
- **Support through the AI4Elections Development Hub.** The hub could be asked whether it can offer technical help, a pilot with an observer organisation, or review by election bodies. No application has been made and nothing has been agreed.
- **Shared hosting across observer groups.** One organisation per state or zone can run its own deployment on shared infrastructure. The system already separates organisations ([`LOAD_AND_COST.md`](LOAD_AND_COST.md)).
- **University or research partners** for native-speaker review and for evaluation on consented, real material.

Any funding should be compatible with the design rules of the project: citizens are not charged, report data is not sold or shared, results are never projected or declared, and the human review steps in [`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md) stay in place.

### Sharing reviewed totals with other groups (an idea, not a partnership)

The reviewed, delayed public totals are already published as JSON at `GET /api/v1/public/results` (state, category and hour, at least 60 minutes old, any count below 5 hidden). Groups that already publish election-day statements, such as civil society situation rooms, observer coalitions and fact-checkers, could read those totals next to their own data, or link to the public rumour answers. Only what is already public would be shared: never report text, places finer than a state, or anything about a reporter. **No partnership exists, none is claimed, and none of these groups has been contacted.** Any such arrangement would be the operator's to agree, under its own data protection review.

## 7. Risks to sustainability

- **No operator takes it on.** The code stays open, but nothing runs. A pilot with one organisation is the next step.
- **Maintainer time.** A small team cannot keep a live election service running alone. A named maintainer at the operator is needed.
- **Model licences or availability change.** LaBSE and NLLB are third-party models. The rumour check also works with word matching alone, which is far weaker in Hausa, Yoruba and Igbo ([`claim-matching.md`](../eval/claim-matching.md)).
- **Legal and policy change.** Data protection rules and electoral guidelines may change. [`DPIA.md`](DPIA.md) should be reviewed before each use.
