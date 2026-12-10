# Demo day: five-minute live run

This is the order to follow on 15 and 16 December, what to say at each step, what to do if a step fails, and short answers to the questions judges are likely to ask. Start the stack with [RUN-THE-DEMO.md](RUN-THE-DEMO.md) first and go through its pre-demo checklist. Everything shown is synthetic.

> **In plain words:** five scenes, one minute each. A citizen checks a rumour, an observer reports offline, a reviewer decides, a coordinator approves, and the public sees reviewed totals only. The last scene closes the loop: a citizen's receipt code shows the report counted in those totals. If anything breaks, play the recording and keep talking.

## Before you go on (morning of the demo)

1. Run `.\scripts\demo\reset.ps1` so report times look current.
2. Rumour matching in five languages needs the LaBSE model on the laptop (about 470 MB, download it the day before). In Git Bash, from the project folder: `scripts/fetch-rumour-model.sh <folder>`. Then, in the backend window before `start-backend.ps1`: `$env:RUMOUR_MODEL_DIR = "<folder>"`. Without it the check still works, but only for English wording close to the claim.
3. Open these tabs in order, each already signed in where needed:
   1. `http://localhost:3382/check` (citizen)
   2. `http://localhost:3382/o` in a phone-width window, observer card 04 signed in
   3. `/s/queue` as Amina (reviewer)
   4. `/s/rumours` as Ibrahim (coordinator)
   5. `http://localhost:3382/results` (public)
   6. `http://localhost:3382/status` (citizen receipt check). The seed's summary line "citizen receipts for the loop" gives one code counted in the public totals and one still being reviewed; write both on a card.
   7. `http://localhost:3382/phone` (on-screen basic phone, for the optional scene below). Open it in a fresh private window: one browser can file at most 10 reports an hour, so rehearsals in the same window can use them up.
4. Have the recording ready to play full screen: [`docs/media/electraguard-demo.mp4`](../media/electraguard-demo.mp4?raw=true).
5. Keep `demo-signins.json` closed. Never put it on screen.

## Run order

| Time | Scene | Do | Say |
|---|---|---|---|
| 0:00 to 0:30 | Opening | Home page, then scroll to the "Who runs this, and what we keep" card | "Rumours and incidents move faster than anyone can check them on polling day. ElectraGuard helps accredited observers and citizens report, helps reviewers check, and publishes only reviewed totals. A person decides every step. It never projects results. And it says on the first screen what it is not: not INEC, not a party, no name, no account, and your location never leaves your phone." |
| 0:30 to 1:30 | Citizen checks a rumour | On `/check` type, in Hausa, `An daga zabe zuwa ranar Asabar a Kano?` Then type `Voting has been moved to Saturday in Lagos`. | "The claim is stored in English with an answer two coordinators approved, and the Hausa question finds it. The same rumour about Lagos is not answered with the Kano answer: below the threshold it says 'not checked yet' and queues the message for a person." |
| 1:30 to 2:30 | Observer reports offline | In the observer window turn the network off (browser tools), file a short report with a photo, show it waiting in the outbox, turn the network on, show it sent. | "Observers sign in with a code and PIN, not a name. The report is saved on the phone and sent once there is signal. A retry can never create a second copy." |
| 2:30 to 3:30 | Reviewer decides | Open Amina's showcase case. Point at the tokens where the name and phone number were. Accept or correct the suggested category. | "The reviewer never sees the name or number; they were replaced before the case reached the queue. The category is a suggestion with its reasons; the reviewer accepts or corrects it, and every decision is in a hash-chained audit record." |
| 3:30 to 4:15 | Coordinator approves | As Ibrahim, approve the "ballot papers" answer Ngozi drafted. | "No rumour answer and no safety notice goes out on one person's word. A second coordinator must approve it." |
| 4:15 to 5:00 | Public sees reviewed totals, and the loop closes | `/results`, then on `/status` type the "counted" receipt code from your card. | "The public sees totals by state, type and hour, at least an hour old, with any number below 5 hidden so no single report or observer can be picked out. Reviewed observations only, not official results, independent of INEC. And the person who reported can see the end of the road: received, reviewed, closed, and counted in the totals published today. One report never moves a visible number on its own, so nobody can work out which one is theirs." Close: "Tested on synthetic data, with 444 backend tests, 36 browser tests and security scans on every change. Not yet tested with users in the field; that is our next step." |

## Optional scene: a basic phone reports (about 45 seconds)

Use this in place of the opening's last sentence, or straight after the observer scene, when judges ask about people without smartphones or when the run is ahead of time.

| Do | Say |
|---|---|
| On `/phone`, type `*347*88#` with the keyboard and press Enter. Answer `1` (English), `3` (queues), `2` (no one in danger), `1` (state), `1` (LGA), type `Long queue, one official checking names`, then `1` to send. | "This is a basic phone with no internet. The menus are USSD in five languages, and each answer is a short message to the same code a real network gateway calls." |
| Point at the receipt code on the right and the phone's "Messages (1)" key. Press Messages. | "The session ends with a receipt code, and the same code arrives by SMS, so the person keeps it even after the screen closes." |
| Point at "What the phone network carried". Then press "Check it by SMS" and Send. | "Every trip over the network is listed here. STATUS and the code tells the person where their report is, by SMS, with no app and no account. This phone is simulated: its reports are marked Simulated for reviewers and never counted in public totals." |

## Optional moment: evidence without exposing the reporter (about 30 seconds)

Use it inside the reviewer scene when a judge asks about photos, or when the run is ahead of time. The observer report in scene 2 already has a photo.

| Do | Say |
|---|---|
| In Amina's case, find a photo in the evidence list and point at its "What the photo file says" block. (Check before you go on stage which seeded case has one.) | "The photo's location and hidden data were removed on the phone before it was sent, and faces can be blurred. What the reviewer gets is two answers, such as 'taken within a kilometre of the polling unit' and 'taken on the report's day', or 'the file had no position'. The position itself never left the phone. And it is labelled as a hint, because whoever sends a file controls it." |

## If a step fails

- **Any scene fails:** say "I'll show you this step in the recording", play the matching part of the video, and go back to the live run for the next scene. Do not debug on stage.
- **The check gives "not checked yet" for the Hausa question:** the model folder is not set. Type the English claim `Voting has been moved to Saturday in Kano` instead and say the five-language matching needs the model download.
- **The observer report stays in the outbox:** the network is still off in the browser tools, or the backend stopped. Show the outbox; that is the offline point anyway.
- **The six-digit code is rejected:** sign in before you go on stage and keep the tabs open.
- **The receipt shows "will be counted in the next published totals":** the published release is older than the review. Say so plainly; it is the honest state. The hourly release picks it up.
- **The on-screen phone says "Too many messages from this phone":** this browser has filed 10 reports in the last hour. Open `/phone` in a new private window, or skip the scene.
- **No projector or no laptop:** play the recording from a phone and narrate.

## Answers to likely questions, by criterion

**Technology and innovation (25)**
- *What does the AI do?* Four things, each checked by a person: suggests a category and urgency (it stays quiet below confidence 0.40), replaces names and numbers with tokens, matches rumours to approved answers in five languages, and flags unusual surges of reports.
- *How good is the rumour matching?* On held-out test questions it finds 23 of 30 known rumours, against 5 for the older word-matching method, with 5 wrong answers. Yoruba is the weakest (2 of 6). Details in [`docs/eval/claim-matching.md`](../eval/claim-matching.md).
- *Why not a large chat model?* It runs on a CPU with no outside service, so no report text leaves the deployment, and it never writes its own answers. It only points to answers people approved.

**Electoral relevance (20)**
- *Who would use it?* Accredited observer groups and their situation rooms, citizens with a rumour to check, and the media reading reviewed totals.
- *Does it replace INEC or IReV?* No. It never projects or declares results. Results remain INEC's. Every public page says so.
- *Why Kano?* The demo data uses Kano places from the starter pack. The reference data covers 20 states, 60 LGAs and 900 synthetic polling units.

**Security, privacy and responsible AI (20)**
- *What if a reviewer abuses access?* They see redacted text only. Getting the original needs a written reason, is limited to 30 an hour, and is written to the audit record.
- *What if someone steals an observer phone?* No name is stored on it. A coordinator revokes the code and the next request fails. Five wrong PINs lock the code.
- *How do you know it is secure?* An OWASP ASVS Level 2 self-assessment (43 of 51 met), an NDPA 2023 impact assessment, and secrets, code, dependency and ZAP scans on every pull request. No external audit has been done yet.

**Inclusion and multilingual (15)**
- *Which languages?* English, Pidgin, Hausa, Yoruba and Igbo throughout the interface, and in rumour matching. Native-speaker review is planned with the kits in [`docs/field-kits/`](../field-kits/) and has not happened yet.
- *Will you share data with Situation Room, Yiaga or fact-checkers?* There is no partnership and we have not contacted them. The reviewed totals are already public as JSON, so any group could read them; report text and anything finer than a state are never shared.
- *What about people without smartphones?* SMS and USSD menus in five languages (shown through the on-screen phone in this prototype; see the optional scene above). The receipt code comes back on screen and by SMS.
- *Accessibility?* Zero axe findings under WCAG 2.2 AA on the public, observer and sign-in pages at phone and desktop widths. No test with a screen-reader user yet; the TalkBack checklist is ready.

**Scalability (15)**
- *Will it hold on election day?* On one 4-CPU machine, 100 simulated observers filing photo reports got 0 errors, with p95 under 400 ms. The planning model says about 7 one-CPU workers for 10,000 observers. See [`docs/submission/LOAD_AND_COST.md`](../submission/LOAD_AND_COST.md).
- *What does it cost?* About $26 of compute for an election day with 10,000 observers on Azure Container Apps (planning prices).
- *What breaks first?* The per-organisation audit lock. It is not yet measured at national scale; one organisation per state splits it.

**Demo and documentation (5)**
- *Can we run it ourselves?* Yes: [RUN-THE-DEMO.md](RUN-THE-DEMO.md). Four scripts start the stack and the seeded polling day.
- *Is it deployed?* Not yet. The Azure templates are ready in [`deploy/azure/`](../../deploy/azure/).
