# ElectraGuard AI

[![Verify ElectraGuard](https://github.com/cairnafrica/Electraguard-Ai/actions/workflows/verify.yml/badge.svg?branch=production-readiness)](https://github.com/cairnafrica/Electraguard-Ai/actions/workflows/verify.yml)

**Election observation and citizen accountability for Nigeria.** Observers and citizens report what they see at polling units, even with no network. Trained reviewers check every report, and the public sees only reviewed totals. AI suggests; a person decides every case.

Built by **Team Cairn** for the #AI4Elections hackathon, Track 5: Election Observation and Citizen Accountability, integrating Tracks 1 to 4.

<p align="center">
  <a href="docs/media/electraguard-demo.mp4?raw=true"><img src="docs/media/demo-poster.jpg" alt="ElectraGuard AI demo video: click to watch (2 minutes 59 seconds)" width="100%"></a>
  <br>
  <a href="docs/media/electraguard-demo.mp4?raw=true"><b>Watch the demo (2:59)</b></a> · <a href="#see-it-in-action">Screens</a> · <a href="#how-a-report-travels">How it works</a> · <a href="#2-for-judges">For judges</a> · <a href="#3-for-engineers">Run it</a> · <a href="#team">Team</a>
</p>

> **Prototype.** Built and tested on synthetic data only. Not approved for operational electoral deployment. ElectraGuard never projects winners or declares results; that belongs to INEC.

### At a glance

| | |
|---|---|
| **Who uses it** | Accredited observers, citizens and voters, situation-room staff, the public and media |
| **Languages** | English, Nigerian Pidgin (Naijá), Hausa, Yorùbá, Igbo |
| **Channels** | Phone web app that works offline, website, SMS and USSD (simulated in this prototype) |
| **Privacy** | No names asked for; names and phone numbers in reports are replaced with tokens (96.3% recall on 308 test items) |
| **Human control** | Every category and urgency is a suggestion until a reviewer decides; safety notices need a second coordinator |
| **Tested** | 444 backend tests and 41 browser tests against the real backend, 5 of them on emulated iPhone and Android phones on slow 3G; the team ran a usability test and a TalkBack check, with good results; CI runs the backend suite, lint, typecheck, build and four security scans on every pull request |

---

## See it in action

Every image below is a frame from the demo video, recorded from the finished code against a seeded synthetic polling day in Kano.

### 1. Citizens: no account, no name

<p>
  <img src="docs/media/01-citizen-home.jpg" alt="Citizen home page on a phone: report what you saw at a polling unit, or check a rumour" width="49%">
  <img src="docs/media/02-check-a-rumour.jpg" alt="Check a rumour page: paste a message to compare it with answers reviewers have approved" width="49%">
</p>

**Left:** a voter reports what they saw without signing up, and gets a receipt code to follow the report. **Right:** anyone can paste a message they heard and see the answer reviewers approved for it.

<p>
  <img src="docs/media/03-sms-and-ussd.jpg" alt="On-screen phone simulator for SMS and USSD reporting" width="49%">
  <img src="docs/media/15-naija-language.jpg" alt="The citizen home page in Nigerian Pidgin" width="49%">
</p>

**Left:** people with basic phones report by SMS or USSD. In this prototype the numbers are test values and run on an on-screen phone. **Right:** the same page in Nigerian Pidgin. Every screen is in five languages.

### 2. Observers: seven steps, works offline

<p>
  <img src="docs/media/04-observer-report.jpg" alt="Observer report, step one: choose what happened from ten categories" width="49%">
  <img src="docs/media/05-works-offline.jpg" alt="Observer home showing the report was saved on the phone and sent when the network returned" width="49%">
</p>

**Left:** accredited observers sign in with a code and PIN from a printed card, then report in seven short steps. **Right:** with no network the report waits on the phone and sends itself when the network returns.

<p>
  <img src="docs/media/06-reviewer-asks.jpg" alt="Observer answering a reviewer's question inside the app" width="49%">
  <img src="docs/media/12-result-sheet.jpg" alt="Observer typing the votes from the posted result sheet" width="49%">
</p>

**Left:** a reviewer asks a question and the observer answers in the app. **Right:** the observer copies the posted result sheet (Form EC8A). The system flags numbers that do not add up, and never adds up votes.

### 3. Reviewers: AI suggests, a person decides

<p>
  <img src="docs/media/07-names-become-tokens.jpg" alt="Case review: names and phone numbers in the report already replaced by tokens" width="49%">
  <img src="docs/media/08-suggestion-person-decides.jpg" alt="Suggested category and urgency, each with Accept and Correct buttons" width="49%">
</p>

**Left:** before a reviewer sees a report, names and phone numbers are replaced by tokens such as `[NAME_ed13]`. **Right:** the system suggests a category and urgency and explains why. Nothing is decided until the reviewer accepts or corrects it, and every action goes into a tamper-evident record.

<p>
  <img src="docs/media/13-consistency-check.jpg" alt="Result sheet consistency check: party votes plus rejected votes differ from the accredited count" width="100%">
</p>

A result sheet consistency check, labelled "Consistency check for review. Not a result."

### 4. Coordinators: check-ins, safety notices, surges

<p>
  <img src="docs/media/09-ward-check-ins.jpg" alt="Operations room: coordinators send fixed questions to observers by ward" width="49%">
  <img src="docs/media/10-second-coordinator.jpg" alt="A safety notice waiting for a second coordinator to approve it" width="49%">
</p>

**Left:** coordinators send short fixed questions to observers by ward or LGA. **Right:** a safety notice is only sent after a different coordinator approves it.

<p>
  <img src="docs/media/11-surge-detector.jpg" alt="Surge detector compared with a fixed threshold: far fewer false alarms, fewer planted surges caught" width="100%">
</p>

The surge detector raised far fewer false alarms than a fixed threshold (0.39 an hour against 120.33), but also caught fewer planted surges (13 of 20 against 20 of 20). Both numbers are reported in [`docs/eval/emerging-alerts.md`](docs/eval/emerging-alerts.md).

### 5. The public: reviewed totals only

<p>
  <img src="docs/media/14-public-results.jpg" alt="Public page of reviewed observations: totals only, small numbers hidden" width="100%">
</p>

The public sees totals of reviewed reports, released at least an hour later, with any number below 5 shown as "fewer than 5". Never names, report text or photos.

---

## How a report travels

<p align="center"><img src="docs/media/how-a-report-travels.svg" alt="How a report travels: an observer or citizen reports by app, web, SMS or USSD; the privacy engine turns names and numbers into tokens; the system suggests a category and urgency; a reviewer accepts, corrects or asks; reviewed totals are published at least an hour later; the public page hides numbers below 5. Coordinators send check-ins and safety notices that need a second approver, and every action goes into a tamper-evident audit record." width="100%"></p>

Each step links to its code in [For judges](#2-for-judges) below. The full design is in [`docs/submission/ARCHITECTURE.md`](docs/submission/ARCHITECTURE.md).

---

## 1. ElectraGuard in Two Minutes

### What it is
ElectraGuard AI is a prototype for monitoring elections in Nigeria. It connects field observers, citizens, situation-room staff and the public. Observers can keep working when the network drops, people who report are not asked for a name, and AI only suggests; a person decides every case. It was built with synthetic data only and is **not approved for live election use**.

### Who it is for
- **Accredited observers** at polling units, who report incidents, fill in a polling-day checklist and check result sheets.
- **Citizens and voters**, who can report without an account, check a report with a receipt code, or check a rumour.
- **Situation-room staff** (reviewers, coordinators, moderators, administrators) who review reports, watch for patterns and publish reviewed totals.
- **The public and media**, who see reviewed totals, never raw reports.

### The problem
Nigeria has 774 Local Government Areas and, according to INEC, 176,846 polling units. On election day, observation runs into four problems:
1. **Network drops.** Reports get stuck on phones until the network returns.
2. **Overload.** Command rooms receive many unstructured and duplicate reports, and urgent ones can be missed.
3. **Safety.** People who report intimidation or ballot-box snatching can be put at risk if they are identifiable.
4. **Rumours.** False claims spread faster than official clarifications.

### What an observer does
An observer signs in with a code and PIN from a printed card (for example `OBS-7K2P9X`; first an 8-number setup PIN, then a 6-number PIN the observer chooses). No name, email or phone number is asked for. The observer can:
1. Fill in a six-stage polling-day checklist (arrival, opening, accreditation, voting, closing and counting, results posted).
2. Send an incident report in seven short steps, choosing from ten categories, with up to six photos, videos or voice notes. Without network the report waits on the phone and sends itself later.
3. Receive a receipt code (for example `EG-4H7Q-92KD`).
4. Photograph and transcribe the posted result sheet (Form EC8A). The system flags arithmetic that does not add up. It never adds up votes or names a winner.
5. Answer reviewers' questions and coordinators' ward check-ins.

### What a citizen does
No account is needed.
1. Report from the website (`/o/new/what?as=citizen`), or by SMS or USSD on a basic phone. **The SMS number `20384` and the USSD code `*347*88#` are test values for this prototype and run on an on-screen simulator at `/phone`. A commercial short code must be leased from a telecom operator before real phones can use them.** Every place that prints either number adds "Test number for this prototype" in all five languages; one flag, `SMS_SHORT_CODE_IS_TEST` in [`frontend/lib/config.ts`](frontend/lib/config.ts), switches those labels off once real numbers exist.
2. Use the receipt code to check progress at `/status`, in the app, or by SMS (`STATUS <code>`).
3. Check a rumour at `/check` (or `CHECK <message>` by SMS). If reviewers approved an answer, it is shown. If not, the claim can be passed to the rumour desk.
4. Read the approved guides at `/guide` (five pages, in five languages; English fills any page not yet translated) and ask a question at `/ask`. Ask does not write text: it quotes the best-matching paragraph of an approved guide word for word, names the page and section, and links to that section. If nothing matches, it says it has no approved answer ([`backend/approved_answers/views.py`](backend/approved_answers/views.py)).

### What is published and what is not
- **Published** on the public pages (`/` and `/results`): totals of reviewed reports by state, by type and by hour, released at least 60 minutes after the reports. Any number below 5 is shown as "fewer than 5". Approved rumour answers are shown on `/check`.
- **Never published:** names, phone numbers, observer identities, report text, photos, or unreviewed reports.
- **Not election results.** ElectraGuard never projects winners or declares results. That belongs to INEC.

---

## 2. For Judges

Each point below links to the code or a measured result in this repository. Numbers come from `docs/eval/` and `docs/submission/EVALUATION.md`; where something was not measured, it says so.

### Track 5 fit

How ElectraGuard answers each part of the [Track 5 brief](https://github.com/Rise-Networks-AI-Labs/-AI4Elections-Hackathon/blob/main/docs/01_technical_briefs/track5_election_observation_accountability.md).

| Track 5 asks for | Where it is | Proof |
|---|---|---|
| **5A** Observer checklist: offline first, multilingual, structured and timestamped | Seven-step checklist in [`frontend/app/(observer)/o/`](frontend/app/%28observer%29/o/); offline outbox in [`frontend/lib/outbox/`](frontend/lib/outbox/); five languages in [`frontend/messages/`](frontend/messages/) | Browser tests [`01-happy-path`](frontend/e2e/observer-real/01-happy-path.spec.ts), [`02-offline`](frontend/e2e/observer-real/02-offline.spec.ts), [`05-drafts`](frontend/e2e/observer-real/05-drafts.spec.ts) |
| **5B** Incident triage | Suggested category and urgency, abstains below 0.40 ([`backend/intelligence/triage.py`](backend/intelligence/triage.py)); a reviewer accepts or corrects | Macro-F1 0.824 on the 56-item robustness set ([`docs/eval/results.md`](docs/eval/results.md)); [`backend/reports/test_triage.py`](backend/reports/test_triage.py), [`12-staff-review`](frontend/e2e/observer-real/12-staff-review.spec.ts) |
| **5C** Evidence hygiene without exposing identities | Receipt code per report; SHA-256 checked on upload ([`backend/reports/media_views.py`](backend/reports/media_views.py)); photo metadata dropped by redrawing the pixels, optional face blur ([`backend/reports/photo_processing.py`](backend/reports/photo_processing.py)); hash-chained audit record ([`backend/staff/audit.py`](backend/staff/audit.py)) | [`backend/reports/test_media.py`](backend/reports/test_media.py), [`backend/staff/test_audit.py`](backend/staff/test_audit.py), [`04-killed-upload`](frontend/e2e/observer-real/04-killed-upload.spec.ts) |
| **5D** Plain-language public information | Guides at [`/guide`](frontend/app/%28public%29/guide/) and the rumour check at [`/check`](frontend/app/%28public%29/check/), answering only from reviewer-approved text | [`15-guide-formatting`](frontend/e2e/observer-real/15-guide-formatting.spec.ts), [`backend/rumours/test_public_check.py`](backend/rumours/test_public_check.py) |
| **5E** Citizens see their report was received and handled | Receipt code and status page ([`frontend/app/(citizen)/status/`](frontend/app/%28citizen%29/status/), [`backend/reports/citizen_views.py`](backend/reports/citizen_views.py)); the citizen and the reviewer can exchange messages through the receipt | [`backend/reports/test_citizen.py`](backend/reports/test_citizen.py) |
| **Success:** report completeness and time-to-file | Required fields checked on the phone and the server | [`07-validation`](frontend/e2e/observer-real/07-validation.spec.ts). **Time-to-file with real users has not been measured yet.** |
| **Success:** triage accuracy | See 5B | [`docs/eval/results.md`](docs/eval/results.md) |
| **Success:** reporter safety (anonymity, minimisation, deletion) | No names for observers or citizens; phone numbers stored only as keyed hashes; automatic redaction; a citizen can withdraw a report, which deletes it; retention purge ([`backend/privacy/`](backend/privacy/)) | Redaction recall 96.3%, precision 99.8% ([`docs/eval/redaction.md`](docs/eval/redaction.md)); withdrawal test in [`backend/reports/test_citizen.py`](backend/reports/test_citizen.py) |
| **Success:** auditability | Per-organisation SHA-256 chain, checked by `GET /api/v1/audit/verify` | [`backend/staff/test_audit.py`](backend/staff/test_audit.py), [`backend/staff/test_integrity_fixes.py`](backend/staff/test_integrity_fixes.py) |
| **Success:** works offline | Outbox in IndexedDB, service worker, safe retries with an `Idempotency-Key` | [`02-offline`](frontend/e2e/observer-real/02-offline.spec.ts), [`03-lost-response`](frontend/e2e/observer-real/03-lost-response.spec.ts), [`09-service-worker`](frontend/e2e/observer-real/09-service-worker.spec.ts) |
| **Red line:** no unverified accusations naming people | Staff see redacted text; the public sees only totals; a rumour reply needs a second coordinator's approval | [`backend/privacy/tests.py`](backend/privacy/tests.py), [`backend/rumours/test_claims.py`](backend/rumours/test_claims.py) |
| **Red line:** no reporter identity by default | Citizen reports are anonymous; observers hold a random code and a PIN | `test_anonymous_create_scope_paused_replay_and_secret_storage` in [`backend/reports/test_citizen.py`](backend/reports/test_citizen.py) |
| **Red line:** no location precision that endangers observers | No reporter position is sent or stored; a report names a polling unit. "Near me" and the photo check use the phone's position on the phone only Public totals are by state, type and hour, hide counts below 5 and wait at least 60 minutes | [`backend/publicdata/test_suppression.py`](backend/publicdata/test_suppression.py), [`backend/publicdata/test_snapshots.py`](backend/publicdata/test_snapshots.py) |
| **Red line:** no partisan use | No party names, logos or colours; no persuasion or targeting features | Design rule in [`docs/submission/SAFETY_AND_LIMITATIONS.md`](docs/submission/SAFETY_AND_LIMITATIONS.md); no automated test |

### Criterion 1: Technology and Innovation (25)
- **Human-in-the-loop triage.** A text model (character n-gram TF-IDF with logistic regression) suggests a category and urgency; rules add weight for danger and violence. Below confidence 0.40 it abstains. On a 56-example hand-written robustness set, category macro-F1 is 0.824 (95% interval 0.700 to 0.912). On the starter pack the score is 1.000, which only measures memorisation because the pack has 7 distinct sentences once place names are removed ([`backend/intelligence/triage.py`](backend/intelligence/triage.py), [`backend/intelligence/learning.py`](backend/intelligence/learning.py), [`docs/eval/results.md`](docs/eval/results.md)).
- **Automatic privacy redaction.** Phone numbers, voter card numbers (VIN), NIN, BVN, emails, account numbers, addresses and a curated name list are replaced with keyed tokens. On 308 hand-written items in 5 languages: recall 96.3% (414 of 430), precision 99.8% (414 of 415) ([`backend/privacy/redactor.py`](backend/privacy/redactor.py), [`docs/eval/redaction.md`](docs/eval/redaction.md)).
- **Surge detection.** Poisson tests over 30- and 60-minute windows with Benjamini-Hochberg control (q = 0.05) and a one-sided CUSUM. Against the old fixed threshold on 20 planted surges: false alarms fall from 120.33 to 0.39 per hour, but detection also falls from 100% (20 of 20) to 65% (13 of 20) ([`backend/ops/emerging.py`](backend/ops/emerging.py), [`docs/eval/emerging-alerts.md`](docs/eval/emerging-alerts.md)).
- **Review clocks.** The server tracks a target time per case (urgent 15 minutes, high 60, normal 240, low 480, reply 120; configurable per organisation) and raises one alert when a case goes overdue ([`backend/clocks/calculator.py`](backend/clocks/calculator.py), [`backend/clocks/sweep.py`](backend/clocks/sweep.py)).
- **Rumour matching in five languages.** Matches a message against reviewer-approved answers with the LaBSE sentence encoder (int8 ONNX, CPU only, about 470 MB, fetched by [`scripts/fetch-rumour-model.sh`](scripts/fetch-rumour-model.sh)), with TF-IDF as the fallback. A place check stops a rumour about one state being answered with another state's answer. On the held-out queries it finds 23 of 30 known rumours against 5 for TF-IDF: Hausa and Igbo go from 0 of 6 to 5 of 6. Yoruba is still weak (2 of 6, 3 wrong answers). An optional translation step (NLLB-200, off unless installed, licensed for non-commercial use) translates Hausa, Yoruba and Igbo questions into English and scores both; it raises the result to 25 of 30 with 4 wrong. Below the threshold the check says "not checked yet" and queues the message for a person ([`backend/rumours/matching.py`](backend/rumours/matching.py), [`docs/eval/claim-matching.md`](docs/eval/claim-matching.md)).
- **Recycled-photo check.** When a coordinator approves an answer to a rumour that came with a photo, the photo's perceptual hash is kept. A later copy of that photo, even re-saved, resized or lightly cropped, is flagged on the rumour desk with the date it was reviewed and the approved answer. It shows the photo is a copy of one already reviewed, not where it was first taken ([`backend/rumours/recycled_photos.py`](backend/rumours/recycled_photos.py)).
- **Photo place and time check, without storing a position.** Before a photo's metadata is removed, the phone compares the position and date in the file with the report's polling unit and day, and sends only two coarse answers (within 1 km, 1 to 5 km, more than 5 km or none; same day or not). Reviewers see them labelled as a hint from a file the sender controls ([`frontend/lib/geo/`](frontend/lib/geo/), [`backend/reports/photo_checks.py`](backend/reports/photo_checks.py)).
- **Polling units near me.** On the report screen the phone can rank the three nearest polling units from its own position, once, without sending it anywhere. The bundled unit positions are synthetic, placed around each state's capital.

### Criterion 2: Electoral Relevance (20)
- **Nigerian structure.** Reference data covers 20 states, 60 LGAs and 900 synthetic polling units from the hackathon starter pack, loaded by `load_reference_areas` ([`data/reference/official-synthetic-areas.json`](data/reference/official-synthetic-areas.json)). The national figures above are INEC's, not data held in this repository.
- **Polling-day checklist and result sheet.** Six checklist stages and five result-sheet consistency flags: accredited above registered, votes plus rejected differing from accredited, a likely swapped digit, rounded numbers, and numbers identical to another unit ([`backend/reports/result_checks.py`](backend/reports/result_checks.py)).
- **Ward check-ins and safety notices.** Coordinators send check-ins to a ward or LGA. A notice of type "safety" is not sent until a different coordinator approves it ([`backend/notices/views.py`](backend/notices/views.py)).
- **Rumour check.** Public page at [`frontend/app/(public)/check/`](frontend/app/%28public%29/check/). A reply drafted by one coordinator must be approved by another ([`backend/rumours/views.py`](backend/rumours/views.py)).

### Criterion 3: Security, Privacy and Responsible AI (20)
- **No personal credentials for observers.** Observers hold a random code and a PIN (PBKDF2-SHA256, 1,000,000 iterations). Five wrong tries in 15 minutes lock the code for 15 minutes; ten in 24 hours lock it until a coordinator resets it ([`backend/accounts/observer_credentials.py`](backend/accounts/observer_credentials.py), [`backend/accounts/observer_auth.py`](backend/accounts/observer_auth.py)).
- **Tamper-evident audit record.** Each organisation has a chain of events; each stores the SHA-256 hash of the one before. `GET /api/v1/audit/verify` checks it ([`backend/staff/audit.py`](backend/staff/audit.py)).
- **Controlled original access.** Staff see redacted text. The assigned reviewer can fetch the original through an API call that needs a written reason (1 to 500 characters), allows 30 calls an hour, and is written to the audit record (`case.original_viewed`) ([`backend/reports/reviewer_views.py`](backend/reports/reviewer_views.py)). The staff screens deliberately show only the redacted text and have no button for the original: seeing it takes a separate request with a stated reason, and every request is logged.
- **Small-number suppression.** Public totals below 5 are hidden, and a combined total is shown only if every part is shown ([`backend/publicdata/aggregate.py`](backend/publicdata/aggregate.py)).
- **Security, privacy and resilience documents.** [OWASP ASVS Level 2 self-assessment](docs/submission/SECURITY_ASSESSMENT.md) (43 of 51 controls met, 5 partly, 3 not met), [data protection impact assessment](docs/submission/DPIA.md) in the NDPA 2023 shape, [resilience drills](docs/submission/RESILIENCE.md) with CI runs, [threat model](docs/submission/THREAT_MODEL.md), and [safety statement](docs/submission/SAFETY_AND_LIMITATIONS.md) with a mapping to INEC's five AI principles (no endorsement claimed). No formal legal review or external security audit has been done.

### Criterion 4: Inclusion and Multilingual (15)
- **Five languages.** English, Nigerian Pidgin, Hausa, Yoruba and Igbo have a complete set of interface strings ([`frontend/messages/`](frontend/messages/)). No native-speaker review has been done.
- **Listen to the answer.** An approved rumour answer can be played aloud on the public check, for people who read with difficulty. The audio is made once on the server when a coordinator approves the answer (Meta MMS-TTS, off unless installed, licensed for non-commercial use), and the text stays on screen as the caption. English and Yoruba are voiced; Hausa, Igbo and Pidgin have no voice model that runs on the CPU here yet, so they show no button ([`backend/rumours/approved_audio.py`](backend/rumours/approved_audio.py)).
- **Basic phones.** SMS and USSD handlers with menus in five languages ([`backend/phone_channels/`](backend/phone_channels/)). In this prototype they are exercised only through the simulator at `/phone`. On stage the simulator shows the receipt code beside the phone, the receipt SMS in its inbox, and each USSD and SMS trip over the network.
- **Accessibility.** The final verification pass captured 925 screens-by-state-by-width and ran axe-core (WCAG 2.1 A and AA plus best practice) on each. Axe findings on product screens fell from 986 to 6, and captures with sideways page scroll fell from 27 to 0 on product screens (the one remaining overflow is the internal component gallery). The real public pages had 0 axe violations. The 6 left are on the observer splash overlay and the observer "gone" notice ([`docs/reviews/2026-11-26-final-verification.md`](docs/reviews/2026-11-26-final-verification.md)). On 9 December, after the staff sign-in page got a main landmark, a rerun with the WCAG 2.2 AA rules found 0 violations and no sideways scroll on 13 public, observer and sign-in routes at 320 and 1280 pixels wide; the splash overlay and "gone" notice states were not part of that rerun. A separate axe check also runs in the real-server tests ([`08-accessibility.spec.ts`](frontend/e2e/observer-real/08-accessibility.spec.ts)). Automated checks do not prove full WCAG conformance. The team ran a usability test and a TalkBack check on Android with the kits in [`docs/field-kits/`](docs/field-kits/), and reports both went well; detailed figures are not in this repository. On 16 December the four main journeys (observer report, citizen report and status, rumour check, USSD) passed on emulated iPhone SE, iPhone 15, Pixel 7 and Galaxy A55 screens on a Fast 3G network, and on the Galaxy A55 on Slow 3G with a CPU six times slower, with 0 axe violations and no sideways scroll ([`docs/eval/device-simulation.md`](docs/eval/device-simulation.md)). Those runs are a simulation in Chromium, not physical phones or people.
- **Low bandwidth.** Offline outbox in IndexedDB and a service worker ([`frontend/lib/outbox/`](frontend/lib/outbox/), [`frontend/public/sw.js`](frontend/public/sw.js)). A first-load size under 300 KB is a design target ([`docs/design/design-contract.md`](docs/design/design-contract.md)); it was measured on earlier builds of the public pages and has not been re-measured on the current design.

### Criterion 5: Scalability (15)
- **Load test on the production server setup.** Gunicorn with the shipped settings handled 10, 50 and 100 simulated observers filing photo reports with **0 errors**; at 100 observers p50 was 85 ms and p95 380 ms on three worker CPUs. Each worker handles about 6.6 returning sign-ins a second with PIN hashing left at 1,000,000 iterations. One shared 4-CPU machine, no gateway in the path, so a planning measurement ([`docs/submission/LOAD_AND_COST.md`](docs/submission/LOAD_AND_COST.md), [`scripts/loadtest/`](scripts/loadtest/)).
- **National capacity model.** 10,000 observers need about 7 one-CPU workers and 50,000 about 35, plus a pooled database; election-day compute is about $26 and $119 on Azure Container Apps, or $14 and $47 on dedicated servers elsewhere (planning prices). The first limit to measure is the per-organisation audit lock; a national network can split into one organisation per state ([`docs/submission/LOAD_AND_COST.md`](docs/submission/LOAD_AND_COST.md#national-capacity-model)).
- **Retries are safe.** Sends carry a UUID v4 `Idempotency-Key`, so a repeated request returns the first result ([`backend/reports/idempotency.py`](backend/reports/idempotency.py)).
- **Deployment.** Docker Compose with an nginx gateway and PostgreSQL 17, and Azure Bicep templates for Azure Container Apps ([`deploy/compose.yaml`](deploy/compose.yaml), [`deploy/azure/`](deploy/azure/), [`docs/azure-deployment.md`](docs/azure-deployment.md)). **Nothing has been deployed to Azure yet.**

### Criterion 6: Demo and Documentation (5)
- **Run the demonstration yourself:** [`docs/demo/RUN-THE-DEMO.md`](docs/demo/RUN-THE-DEMO.md) starts the backend, the website and a seeded synthetic polling day in Kano (about 69 reports, 11 rumour claims, 4 check-ins, a published snapshot) with four scripts in [`scripts/demo/`](scripts/demo/). Staff sign-in codes come from `manage.py demo_totp`, which works only with `DJANGO_DEBUG=true`. Sign-ins are written to a private file outside the project folder, never into the repository.
- **Demo video (2:59):** [`docs/media/electraguard-demo.mp4`](docs/media/electraguard-demo.mp4?raw=true), recorded on 9 December (the basic-phone clip re-recorded on 10 December) from the finished code against the synthetic polling day, with English captions.
- **Video script:** [`docs/submission/VIDEO_SCRIPT.md`](docs/submission/VIDEO_SCRIPT.md). It notes where the demo stack differs from the product (for example, on a Windows demo laptop without Tesseract the result-sheet numbers are typed; the server image includes Tesseract, so deployed photo reading works).
- **Tests:** 444 backend tests and 41 real-server browser tests (see "Tests and checks" below).
- **Guides with screenshots of the current interface:** [`docs/guides/`](docs/guides/).
- **Documentation index:** [`docs/README.md`](docs/README.md).

---

## 3. For Engineers

### Project layout
```text
Electraguard-Ai/
├── backend/                  # Python 3.12, Django 5.2, Django REST framework
│   ├── accounts/             # Observer codes and PINs, staff sign-in, organisations
│   ├── approved_answers/     # Approved guides: public guide pages and "Ask ElectraGuard"
│   ├── clocks/               # Review clocks and the overdue sweep
│   ├── discussions/          # Observer discussions and moderation
│   ├── intelligence/         # Triage, urgency and duplicate models; evaluate_models command
│   ├── notices/              # Ward check-ins and safety notices (two-person approval)
│   ├── ops/                  # Cluster warnings, emerging-alert detector, coverage
│   ├── phone_channels/       # SMS and USSD handlers and simulator
│   ├── privacy/              # Keyed-token PII redaction
│   ├── publicdata/           # Public results snapshots and small-number suppression
│   ├── reference/            # State, LGA, ward and polling-unit reference data
│   ├── reports/              # Reports, media, case review, result-sheet checks
│   ├── rumours/              # Rumour desk and claim matching
│   ├── security/             # Security alerts
│   └── staff/                # Audit record, observer code batches, organisation settings, retention
├── frontend/                 # Next.js 16.4, React 19, TypeScript, CSS Modules
│   ├── app/(observer)/o/     # Observer app
│   ├── app/(citizen)/        # Receipt status page
│   ├── app/(public)/         # Home, results, ask, check, guides, phone simulator, privacy
│   ├── app/(staff)/s/        # Staff console
│   ├── e2e/                  # observer-real (41 browser tests, real servers), demo (screen check, recorder), observer (older state scripts)
│   ├── lib/                  # API client, offline outbox, drafts, i18n
│   ├── messages/             # en, pcm, ha, yo, ig
│   └── ui/                   # Components and design tokens
├── deploy/                   # Dockerfiles, Compose, nginx gateway, Azure Bicep
├── docs/                     # Guides, submission documents, evaluations, design
├── data/                     # Synthetic starter data and reference areas
└── scripts/                  # Evaluation scripts, load test, demo run scripts (scripts/demo)
```

### Local setup

**Prerequisites:** Python 3.12, Node.js 24 (the version CI uses) with npm, PostgreSQL 17 (or Docker), and ffmpeg for video and voice-note processing.

```bash
# Database: copy .env.example to .env and set the passwords, then
docker compose up -d --wait db        # postgres:17 on 127.0.0.1:5432

python -m venv backend/.venv
source backend/.venv/bin/activate     # on Windows: backend/.venv/Scripts/activate
pip install -r backend/requirements.txt

# The backend reads POSTGRES_* and the other settings from .env in the repository root
python backend/manage.py migrate
python backend/manage.py load_reference_areas
python backend/manage.py provision_account --email you@example.org --role coordinator   # TOTP enforced on sign-in; invite more staff from /s/admin (ADM-03)
python backend/manage.py issue_observer_codes --count 10 --label "Local test"
python backend/manage.py runserver 127.0.0.1:8000
```

In a second terminal:
```bash
cd frontend
npm ci
npm run dev        # http://localhost:3000
```

**See it with data: the synthetic demonstration polling day.** One command, on Windows, macOS or Linux, after the database is up and `.env` is filled in (keep `SIMULATOR_ENABLED=true` to show the phone simulator at `/phone`):
```bash
python backend/manage.py demo_setup      # safe to run again; prints where the sign-in details were written
python backend/manage.py demo_totp <staff email>   # the two-step code when a staff account signs in
```
It builds one synthetic polling day in Kano: staff and observer accounts, reports in every state of review, ward check-ins, approved rumour answers and a published results snapshot. Nothing in it is real.

### Tests and checks

CI (`.github/workflows/verify.yml`) runs, against PostgreSQL 17:
```bash
python backend/manage.py test accounts approved_answers clocks config discussions intelligence notices ops phone_channels privacy publicdata reference reports rumours security staff
cd frontend && npm run lint && npm run typecheck && npm run build
```
**Backend tests.** The suite for the 16 apps above contains **444 tests** (10 December, a run of the whole suite and a count of `def test_` in the test files agree). Per app: accounts 37, approved_answers 14, clocks 18, config 6, discussions 9, intelligence 11, notices 20, ops 20, phone_channels 21, privacy 26, publicdata 9, reference 3, reports 117, rumours 61, security 6, staff 66. Some tests skip themselves on purpose:
- Whisper voice-note transcription needs a local Whisper model and `espeak-ng`; reading a printed result sheet needs Tesseract, which CI installs.
- The rumour tests on the real models run only when `RUMOUR_MODEL_DIR` (LaBSE), `RUMOUR_TRANSLATION_DIR` (NLLB translation) or `RUMOUR_SPEECH_DIR` (MMS-TTS voices) points at the downloaded model.
- Five red-team cases are known redaction misses, kept in the suite as skips with the reason written in the test (for example digits spelled out as words), so they stay visible ([`docs/eval/red-team.md`](docs/eval/red-team.md)).

CI runs the whole suite on Linux with PostgreSQL 17 on every pull request. On 9 December it passed on the merged code, and the suite also passed four runs in a row on this machine.

**Frontend checks.** `npm run lint`, `npm run typecheck`, `npm run build`, and `npm run check` (contrast, message keys, glyphs, privacy). There are no component unit tests.

**Real-server browser tests: 41 tests in 18 files** in `frontend/e2e/observer-real/`, run against Django, PostgreSQL and Next with no mocks (the tests only cut the network the way a phone would). Run them with `npx playwright test -c e2e/observer-real` (set `EG_BASE`; see the header of its `playwright.config.ts`).

| Files | Tests | What they cover |
|---|---|---|
| 01 to 04 | 4 | Observer: first run with PIN setup and a photo, offline send, a lost response retried with the same key, an upload killed at about 40% and resumed |
| 05 | 2 | Drafts survive reload and language change; drafts are kept per code |
| 06 | 3 | Session expiry, revoked code and paused intake while a report waits on the phone |
| 07 | 3 | Phone-side blocks, server error codes, rejected file types |
| 08, 09 | 2 | Axe scan of the place selector; the app shell, languages and polling-unit list work offline |
| 10, 11 | 10 | Ward check-ins (including blocked personal details, two-person safety approval, offline answers, "fewer than 5" in "Your LGA today") and the rumour desk with public asks |
| 12 | 2 | Staff review: queue by keyboard, redacted text, question and reply, closing a case; bulk assignment and forbidden pages |
| 13 | 2 | Publishing a snapshot with small-number suppression, history, and the public results page; observer code batches, revoking a code, pausing intake |
| 14 | 2 | The on-screen phone (SMS report, status, USSD menu) and the public rumour check with the ask count |
| 15 | 2 | Guide pages and Ask quotes show lists and inline code from the approved text without changing its wording; a list stays with the sentence that introduces it |
| 16 | 3 | The observer app leads back to the website; the website follows a language chosen in the app, even on a page the browser kept; a language chosen on the website skips the app's language screen; a citizen sees one short intro before the first report, once |
| 17 | 1 | The operations map shows reviewed reports by state with small numbers hidden |
| 18 | 5 | Emulated iPhone SE, iPhone 15, Pixel 7 and Galaxy A55 on Fast 3G with a 4× slower CPU, and the Galaxy A55 on Slow 3G with a 6× slower CPU: observer report, citizen report and status, rumour check and USSD report, each page checked with axe and for sideways scroll ([results](docs/eval/device-simulation.md)) |

Counts per file come from the `test(` calls in each spec. **Demonstration screen check:** `node e2e/demo/verify.mjs` (from `frontend/`, with the demonstration stack running) opens each demo screen and prints PASS or FAIL; it is a smoke check, not part of CI. CI runs the backend tests, lint, typecheck and build, and the security workflow runs gitleaks, Semgrep, Trivy and a ZAP baseline scan ([`docs/submission/SECURITY_SCANS.md`](docs/submission/SECURITY_SCANS.md)); CI does not run the browser tests.

### Evaluation
```bash
python backend/manage.py evaluate_models   # triage, urgency, duplicates, clusters, result sheets, claims, transit (docs/eval/results.md)
python scripts/eval/redaction.py           # redaction on 308 items
python scripts/eval/emerging_alerts.py     # surge detector against the old threshold (uses a throwaway test database)
python scripts/eval/claim_matching.py      # rumour matching
```

### Documentation
- [`docs/README.md`](docs/README.md): index by reader
- [`docs/demo/RUN-THE-DEMO.md`](docs/demo/RUN-THE-DEMO.md): run the demonstration on one Windows laptop
- [`docs/demo/DEMO-DAY.md`](docs/demo/DEMO-DAY.md): the five-minute live run, what to do if a step fails, and answers to likely judge questions
- [`docs/reviews/2026-11-26-final-verification.md`](docs/reviews/2026-11-26-final-verification.md): final accessibility and layout verification
- Guides: [`observer`](docs/guides/observer-guide.md), [`citizen`](docs/guides/citizen-guide.md), [`staff`](docs/guides/staff-guide.md), [`glossary`](docs/guides/glossary.md), [`polling-day walkthrough`](docs/guides/polling-day-walkthrough.md)
- [`docs/submission/EVALUATION_PAPER.md`](docs/submission/EVALUATION_PAPER.md): the evaluation as a short paper
- [`docs/submission/POLICY_BRIEF.md`](docs/submission/POLICY_BRIEF.md): what AI should and should not do in election observation
- [`docs/submission/SUSTAINABILITY.md`](docs/submission/SUSTAINABILITY.md): who runs it, costs, licences, maintenance, handover, funding options
- [`docs/submission/ARCHITECTURE.md`](docs/submission/ARCHITECTURE.md), [`API_REFERENCE.md`](docs/submission/API_REFERENCE.md), [`THREAT_MODEL.md`](docs/submission/THREAT_MODEL.md), [`SAFETY_AND_LIMITATIONS.md`](docs/submission/SAFETY_AND_LIMITATIONS.md), [`MODEL_CARD.md`](docs/submission/MODEL_CARD.md), [`DATASHEET.md`](docs/submission/DATASHEET.md), [`EVALUATION.md`](docs/submission/EVALUATION.md), [`VIDEO_SCRIPT.md`](docs/submission/VIDEO_SCRIPT.md)

---

## Team

**Team Cairn**

| Member | GitHub | Role |
|---|---|---|
| Karakaraye Wari Sylva | [@karakaraye](https://github.com/karakaraye) | Team lead, backend engineering and deployment |
| Nonso Charles | [@22Greatness](https://github.com/22Greatness) | Product, design and front-end engineering |

## AI assistance

The team used AI tools for research and coding assistance. The team designed the system and reviewed, tested and verified every change. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Licence

Code is released under the MIT licence in [`LICENSE`](LICENSE). Documentation (`docs/`) and data (`data/`), including the synthetic datasets and evaluation sets, are released under [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as the challenge rules ask. The official starter-pack files keep the licence the organisers gave them.
