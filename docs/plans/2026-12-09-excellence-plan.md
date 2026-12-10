# Plan: every judging criterion and special award to "excellent" by 13 December

**Goal.** Raise ElectraGuard from strong, medium or weak to excellent on every judging criterion and special award, in work that fits before submission on **Sunday 13 December 2026** (time to be confirmed by the organisers), with demo day on 15 and 16 December.

**Context.** Judging weights from the concept note and `docs/01_technical_briefs/00_general_challenge_rules.md` in the official repo: technical functionality and innovation 25%, electoral relevance and usefulness 20%, cybersecurity, privacy and responsible AI 20%, inclusion, accessibility and multilingual 15%, scalability and feasibility 15%, demonstration and documentation 5%. The judging panel is six people: legal, data and AI, civil society, media, INEC and cybersecurity. Projects with critical security, privacy, safety or legal concerns can be excluded whatever their score. The presidential election is on 16 January 2027. INEC and ECONEC adopted AI guidelines in October 2026, and INEC reports an approved AI governance framework built on human oversight, transparency and accountability, data protection and privacy, cybersecurity and public auditing.

**Done when.** Every row in the scorecard below has its evidence merged into `production-readiness` and linked from the README, and the submission package is sent before the deadline.

**Verify by.** The backend suite, `makemigrations --check`, frontend lint, typecheck and build, the browser suite, and the new security and evaluation jobs all pass on the final commit. Each claim in the README links to a test, a report or a recording.

**Approach.** Fix the weakest evidence first, because judges score evidence, not intentions. Build on what exists; nothing below rebuilds existing work. Every task has an owner, a size, a "done when" and a cut line.

---

## 1. Where we stand and what "excellent" needs

| Criterion | Now | What a judge needs to see for excellent | Biggest gap |
|---|---|---|---|
| Technical functionality and innovation (25%) | Strong | Every headline feature works live, with honest metrics that are good in **all five languages** | Rumour matching scores 0% recall in Hausa and Igbo and 20% in Yoruba (`docs/eval/claim-matching.md`), because the keyword fallback runs: `sentence-transformers` is not installed |
| Electoral relevance and usefulness (20%) | Strong | Clear fit to the Track 5 brief, its success criteria, INEC's AI principles and polling day on 16 January, plus a real user's voice | No usability test, though Track 5 names "report completeness and time-to-file (usability test)" as a success criterion. No partner or user validation quoted |
| Cybersecurity, privacy and responsible AI (20%) | Strong | Independent-style evidence: automated security scans with zero high findings, a control checklist, a data protection impact assessment, red-team results | Strong design, but no scan reports, no ASVS mapping, no DPIA, no adversarial test of the AI |
| Inclusion, accessibility and multilingual (15%) | Good | Tested with real people, including a screen-reader run and native-speaker review, and usable without reading | "No assistive-technology user test has been done." 6 axe findings left. Answers cannot be listened to |
| Scalability and feasibility (15%) | Medium | Measured throughput on the production server setup, a capacity model for a national election, a costed path, a live public demo | Load test ran on the Django development server and timed out at 8 users |
| Demonstration and documentation (5%) | Excellent | Keep it, and update it for the new features | Video is 2:58 against a 3:00 limit, so new features need a re-cut, not additions |

Special awards (open to all tracks, and a top-three team can also win one). The concept note prints the descriptions against the wrong names, so the plan covers both readings:

| Award | Now | Route to excellent |
|---|---|---|
| Electoral and Civic Inclusion | Strong | Workstream D |
| Responsible AI and Safety ("best data-driven solution for electoral analysis or accountability") | Strong | Workstream C, plus packaging the accountability tools (reviewed public totals, result-sheet consistency checks, surge detector) as one story |
| Cybersecurity and Resilience | Medium | Workstream C security scans and a resilience report built from evidence the CI already produces |
| Research and Policy Innovation ("best misinformation detection, verification or electoral information solution") | Weak | Workstream A turns the rumour checker into a full verification desk, and a short evaluation paper and policy brief cover the research and policy side. The concept note lists research papers and policy briefs as eligible deliverables |

---

## 2. Workstreams

Sizes: S is under 2 hours, M is half a day, L is a full day. Priority P0 must ship, P1 should ship, P2 ships only if time remains. Owners follow the house laws: the supervisor does front end and design and reviews everything; builders may do back end under review.

### A. Rumour checker becomes a verification desk (technical, research and policy award)

The checker exists (`backend/rumours`, `backend/approved_answers`, public check page, SMS `CHECK` keyword). These tasks upgrade it. Nothing is rebuilt.

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| A1 | **Multilingual matching that works in Hausa, Yoruba and Igbo.** Add a sentence-embedding path that needs no PyTorch: LaBSE exported to ONNX, run with `onnxruntime` and `tokenizers`, which are already dependencies. Fuse its score with the existing character and word TF-IDF score. LaBSE is the published baseline for these languages, with fine-tunes such as Native-Bird. BGE-M3 fine-tuned on Yoruba, Igbo and Hausa scored about 0.92 against 0.39 for LaBSE in a 2025 workshop paper, so try it second if LaBSE misses the target. Keep the existing abstain-and-queue behaviour. | Builder (back end), supervisor review | L | P0 | Held-out recall of at least 70% in each of HA, YO and IG at overall precision of at least 90%, threshold tuned on the 70% train split only |
| A2 | **Translate-then-match fallback.** When the embedding score is unsure, translate HA, YO or IG queries to English with NLLB-200 distilled 600M (int8, run by `ctranslate2`, already installed for speech) and match again. Licence: CC BY-NC 4.0. That fits a nonprofit prototype; record it in the datasheet. | Builder | M | P1 | Abstention in HA, YO and IG falls below 40% with no drop in precision |
| A3 | **Re-run and publish the evaluation.** Regenerate `docs/eval/claim-matching.md` with per-language precision, recall, abstention and confidence intervals. Fix the threshold inconsistency (0.13 in one place, 0.35 in another). Add 20 new handwritten paraphrases per language, written by native speakers (see D5), as a fresh test set. | Builder, supervisor review | M | P0 | The report and the code use one threshold, and per-language results come from a held-out set |
| A4 | **Recycled-photo check.** Old photos reshared as "today" are a common election hoax. Hash every image a reviewer approves with a perceptual hash (PDQ or pHash via the `imagehash` package, on Pillow, which is already installed), and check new rumour images against that registry. The public answer says "this photo was reviewed on <date>: <approved answer>". Rumour images already have metadata stripped (`rumours/views.py`). Perceptual hashes resist re-encoding and resizing but not heavy crops, and a match shows a derivative, not the true date. Say both in the model card. | Builder (back end), supervisor (front end) | M | P1 | Unit tests for re-encoded, resized and lightly cropped copies; a public page state for "seen before" |
| A5 | **Verification card fields.** Each approved answer shows the claim, a verdict word ("False", "Misleading", "True", "Unproven"), the evidence source, who reviewed it, the review date and the language, following the fields of the ClaimReview standard fact-checkers use. Offer a "share this answer" text sized for WhatsApp, where 52.1% of surveyed Nigerians get political news (TechCabal, 2026). | Supervisor (front end), builder (model fields) | M | P1 | The public answer and the SMS reply carry verdict, source and date |
| A6 | **Desk dashboard for rumour trends.** Show which unanswered rumours are rising by LGA and language, from data the rumour desk already holds. Reviewers then write answers for the rumours spreading fastest. | Supervisor | M | P2 | Desk view lists top rising claims with counts suppressed below 5 |
| A7 | **Evaluation paper and policy brief (research and policy award).** Paper (4 to 6 pages): "Abstain, don't guess: multilingual rumour matching for Nigerian elections", covering the method, per-language results, failure cases and why abstention protects citizens. Policy brief (2 pages) for INEC, NDPC and civil society: human oversight, small-number suppression, publishing delay and local-language gaps, mapped to the INEC and ECONEC AI guidelines. | Supervisor | M | P1 | Both in `docs/submission/`, linked from the README |

### B. Electoral relevance and usefulness

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| B1 | **Track 5 fit table in the README.** One table: each Track 5 example problem (5A observer checklist, 5B triage, 5C evidence hygiene, 5D public information, 5E feedback loop), each success criterion (completeness and time-to-file, triage accuracy, reporter safety, auditability, works offline) and each red line, with the screen, code path and test that proves it. | Supervisor | S | P0 | Every row links to evidence |
| B2 | **Usability test with time-to-file** (shared with D2). Track 5 names this success criterion directly. | Supervisor runs; owner recruits | L | P0 | See D2 |
| B3 | **Polling-day walk-through for 16 January 2027.** A one-page timeline from accreditation to result posting, showing what observers, reviewers, coordinators and the public do in ElectraGuard at each stage. | Supervisor | S | P1 | Page in `docs/submission/` |
| B4 | **Alignment with INEC's AI principles and the INEC and ECONEC AI guidelines.** Map each principle (human oversight, transparency and accountability, data protection and privacy, cybersecurity, public auditing) to the feature and test that meets it. Use only published wording. Claim no endorsement, as the terms forbid it. | Supervisor | S | P0 | Table in `SAFETY_AND_LIMITATIONS.md` |
| B5 | **Two short validation calls** with people who observe elections. CLEEN Foundation, CITAD, ICIR and IPC are hackathon partners, and mentors from the programme can be asked. Ask five fixed questions and quote answers with permission. | Owner arranges; supervisor writes the questions | M | P1 | Quotes and changes made recorded in `docs/submission/EVALUATION.md` |

### C. Cybersecurity, privacy and responsible AI (also the Cybersecurity and Responsible AI awards)

Changing CI workflows needs the owner's yes (house law 20). C1 waits for that yes.

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| C1 | **Security scans in CI, all free tools.** Gitleaks (secrets, full history), Semgrep with the OWASP Top 10 rules (code), Trivy (dependencies, the built images and the infrastructure templates, plus a CycloneDX software bill of materials) and an OWASP ZAP baseline scan against the Docker stack the private-deployment workflow already starts. | Builder, supervisor review | M | P0 | Zero high or critical findings, or each one fixed or justified in writing; reports attached to the run |
| C2 | **OWASP ASVS Level 2 self-assessment.** A table of the ASVS 4 chapters that apply (authentication, sessions, access control, validation, cryptography, error handling, data protection, files, API), with the code path and test for each control, and an honest "not met" where it applies. Scanners cover only part of ASVS; this table covers the rest. | Supervisor | M | P0 | `docs/submission/SECURITY_ASSESSMENT.md` |
| C3 | **Data protection impact assessment** in the NDPA 2023 shape: purposes, data inventory per record type, lawful basis options for an observer organisation, necessity and proportionality, risks to observers and citizens, safeguards, retention per record type and residual risk. Most facts already sit in `SAFETY_AND_LIMITATIONS.md` section 3. This collects them in the form a legal judge expects. | Supervisor | M | P0 | `docs/submission/DPIA.md`, plus the existing statement that no formal legal review has been done |
| C4 | **Red-team the AI.** A fixed adversarial set of at least 60 items: prompts that try to make the rumour checker declare a winner, name a person as a fraudster, leak an unapproved answer or accept prompt-injection text; reports written to dodge triage (urgent incidents phrased mildly); PII hidden in odd formats. Run it in the backend suite. | Builder, supervisor review | M | P0 | Results table in `docs/eval/`, with every unsafe output fixed or listed as a known limit |
| C5 | **Per-language fairness table.** Report triage, redaction and rumour matching metrics for each of the five languages side by side, so gaps are visible rather than averaged away. | Builder | S | P1 | Table in `EVALUATION.md` |
| C6 | **Resilience report (Cybersecurity and Resilience award).** One document drawing on evidence that already exists in CI: encrypted backup and restore, session revocation after restore, image rollback, worker-down operation, offline queueing, audit-chain verification and the intake pause. Add one new drill: the triage worker killed mid-surge while reviews continue. | Supervisor | M | P1 | `docs/submission/RESILIENCE.md` with links to the CI runs |

### D. Inclusion, accessibility and multilingual (also the Inclusion award)

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| D1 | **Fix the 6 remaining axe findings** (observer splash overlay and the "gone" notice). Re-run axe on every screen, and add the WCAG 2.2 AA checks that are new since 2.1: target size of at least 24 by 24 pixels, focus not hidden, and consistent help. | Supervisor | S | P0 | 0 axe violations on product screens |
| D2 | **Usability test, five people, run in person or by video call.** Include at least one person with low literacy, at least one older person, at least one person most comfortable in Hausa, Yoruba or Igbo, and a screen-reader user if one can be found. Tasks: file an incident offline and watch it send; check a rumour; follow a report with its receipt code; send a report by the SMS simulator. Measure completion, time-to-file, errors and the System Usability Scale score (the benchmark average is 68 to 70). Synthetic data only, with written consent. | Supervisor runs it; owner recruits | L | P0 | Results, quotes and the fixes made in `EVALUATION.md` section 7 |
| D3 | **TalkBack run on the Redmi phone** following the sequence already written in `docs/field-operations.md`: report an incident, check a rumour, read a receipt. Record a short screen recording. | Owner holds the phone; supervisor guides | M | P0 | Checklist and recording linked from the README; issues fixed |
| D4 | **"Listen" button on answers, receipts and safety notices** in all five languages. Fixed strings and approved answers are turned into audio once, on the server, when a reviewer approves them, then cached, so phones play a file rather than synthesise speech. Candidate voices: the open-source 9jaLingo TTS covers Nigerian English, Hausa, Igbo, Yoruba and Pidgin. Check each model's licence before use. Research on low-literacy users found that interfaces using voice and pictures beat text-only ones (Medhi et al., Microsoft Research). | Supervisor (front end), builder (audio job) | L | P1 | Audio plays on the public answer and receipt pages, with captions shown |
| D5 | **Native-speaker review of the Hausa, Yoruba, Igbo and Pidgin text.** One reviewer per language checks the interface strings and the new test paraphrases (A3). | Owner finds reviewers; supervisor prepares the sheets | M | P0 | Corrections merged; reviewer acknowledgement in the README |
| D6 | **Local-language voice notes.** Offer the N-ATLaS speech model (Whisper Small fine-tuned for Yoruba, Hausa and Igbo) as the transcriber for those languages. The model is gated on Hugging Face, and use beyond 1,000 users needs a formal arrangement, so it is opt-in. | Builder | M | P2 | Transcription works for one sample in each language, with the licence noted |

### E. Scalability and feasibility (no waiting for Azure)

The Azure credits are not needed to measure or plan capacity. When they arrive, the same tests run again on Azure.

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| E1 | **Re-run the load test on the production server setup** (the Docker stack with Gunicorn and PostgreSQL 17 that CI already builds), not the development server that timed out. Separate the PIN setup step: it uses PBKDF2 with 1,000,000 iterations on purpose, so measure how many sign-ins per second each CPU handles and size workers for the opening rush. | Builder | M | P0 | p50, p95 and error rate at 10, 50 and 100 simulated observers, with the hardware stated |
| E2 | **National capacity model.** Nigeria has about 176,846 polling units, a register over 93 million and growing, and 1.4 million planned ad-hoc staff. A large citizen observer group deploys thousands of observers (Yiaga Africa used 3,030 observers at 1,515 sampled units in 2023). Model 1,000, 10,000 and 50,000 observers plus a citizen-report surge, and turn the E1 numbers into the workers and database size each needs. | Supervisor | S | P0 | Table in `LOAD_AND_COST.md` |
| E3 | **Cost per election day at each size**, re-priced on Azure Container Apps (the target in `deploy/azure/`) and on one non-Azure option, so the plan does not hang on one provider. | Supervisor | S | P1 | Costs per size and per provider |
| E4 | **Live public demo link** so judges can click instead of install. Use the Azure credits if they have arrived, otherwise a free hosting tier, with intake limited to synthetic data and the demo organisation. | Builder deploys; owner approves (publishing needs approval) | M | P1 | A working URL in the README, reset nightly |
| E5 | **Sustainability page:** who runs it (an accredited observer organisation), what it costs them, how it is maintained, and the path through the AI4Elections Development Hub. | Supervisor | S | P1 | Section in the README |

### F. Demonstration and documentation (keep it excellent)

| # | Task | Owner | Size | Priority | Done when |
|---|---|---|---|---|---|
| F1 | Re-cut the demo video to show the multilingual rumour match, the recycled-photo check and the Listen button, staying at or under 3:00 by trimming older scenes | Supervisor | M | P1 | New cut at or under 3:00 |
| F2 | README "what changed for the final" box, and update the test counts | Supervisor | S | P0 | Numbers match the final CI run |
| F3 | Demo-day script: a 5-minute live run order, a fallback recording, and answers to likely questions from each of the six judges | Supervisor | S | P0 | `docs/demo/` updated |

---

## 3. Calendar

| Day | Work |
|---|---|
| Wed 9 Dec (tonight) | Owner: send the two questions to the organisers (below); say yes or no to the CI change (C1); start recruiting five testers and three language reviewers. Builders: A1, C1, E1. Supervisor: D1, B1, B4. |
| Thu 10 Dec | A1 evaluation and A3; C4 red-team set; C2 and C3 written; TalkBack run (D3); first usability sessions (D2). |
| Fri 11 Dec | Remaining usability sessions and fixes; A4 and A5; E2 capacity model; C6 resilience report; D5 corrections merged. |
| Sat 12 Dec | A7 paper and brief; F2 README; full check run; freeze. **Submit Saturday evening** if the portal is open. |
| Sun 13 Dec | Buffer only: fix anything the final run finds, then submit if not already done. |
| Mon 14 Dec | F1 video re-cut if not done; F3 demo rehearsal. |
| Tue 15 and Wed 16 Dec | Demo day and live judging; grand finale and awards. |

Cut line if time runs short: ship every P0 first (A1, A3, B1, B2, B4, C1, C2, C3, C4, D1, D2, D3, D5, E1, E2, F2, F3). P1 items follow in order. P2 items wait for the Development Hub stage.

## 4. What only the owner can do

1. **Email the organisers** at labs@risenetworks.org with two questions: is a standalone public repository acceptable instead of a fork of the hackathon template, and what is the exact submission time on 13 December?
2. **Say yes or no to adding security scans to CI** (C1). House law 20 requires your yes for workflow changes.
3. **Recruit five usability testers** (D2) and **one native-speaker reviewer each for Hausa, Yoruba, Igbo and Pidgin** (D5).
4. **Hold the Redmi phone** for the TalkBack run (D3).
5. **Arrange two validation calls** with election observers (B5), if possible.
6. **Approve the live demo link** (E4), and share the Azure credits when they arrive.
7. **Request access to the N-ATLaS model** on Hugging Face if D6 goes ahead.

## 5. Risks

- **Model downloads and size.** LaBSE in ONNX is about 470 MB and NLLB int8 about 600 MB. Download them in the Docker build, not at request time, and keep the TF-IDF fallback so the app still runs without them.
- **Licences.** NLLB is non-commercial, N-ATLaS is gated with a 1,000-user limit, and TTS models vary. Record each licence in the datasheet before shipping.
- **Over-claiming.** Every new number comes from a held-out set and is reported with its limits. The terms forbid claiming INEC endorsement, and the README keeps saying "Prototype. Not approved for live election use."
- **Video length.** New features replace older scenes. The video must not exceed 3:00.

## Sources

- Concept note: Rise Networks, #AI4Elections concept document (prizes, special awards, judging weights, safeguards), downloaded from ai4elections.risenetworks.org.
- Official rules and Track 5 brief: github.com/Rise-Networks-AI-Labs/-AI4Elections-Hackathon, `docs/01_technical_briefs/`.
- Embeddings: Native-Bird (LaBSE fine-tune for Igbo, Hausa, Yoruba), huggingface.co/Modularcomputing/Native-Bird; BGE-M3 fine-tuning for Yoruba, Igbo and Hausa, aclanthology.org/2025.winlp-main.33.
- Translation: NLLB-200 distilled 600M model card, huggingface.co/facebook/nllb-200-distilled-600M; CTranslate2 int8 conversion, huggingface.co/Tushe/nllb-200-600M-ct2-int8.
- N-ATLaS: huggingface.co/NCAIR1/N-ATLaS; TechCabal, 25 September 2025.
- Text to speech: 9jaLingo TTS, pypi.org/project/naijalingo-tts-2.
- Perceptual hashing limits: Ofcom, "Perceptual hashing technology"; Mixpeek guide to C2PA content credentials.
- WhatsApp as a news source: TechCabal survey reporting, 2026.
- Fact-checking practice: Meedan Check, meedan.org/check; ICIR and DUBAWA guidance on checking WhatsApp election rumours, 2026.
- Observation practice: NDI PRVT guide; NDI report on Yiaga Africa Watching The Vote.
- INEC AI governance: Sahara Reporters, 13 October 2026 (INEC and ECONEC AI guidelines); Innovation Village (INEC approves AI governance framework).
- Election figures: INEC homepage (176,000+ polling units, 93 million+ registered voters); Guardian Nigeria (1.4 million ad-hoc staff); Sahara Reporters (presidential election on 16 January 2027).
- Low-literacy design: Medhi et al., "Designing Mobile Interfaces for Novice and Low-Literacy Users", Microsoft Research.
- Security tooling: OWASP ZAP, Semgrep, Trivy and Gitleaks documentation; OWASP ASVS 4.
