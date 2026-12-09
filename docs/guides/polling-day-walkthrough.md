# Polling-Day Walkthrough

> **In plain words:** this page follows one polling day from the evening before to the days after, and shows who uses which part of ElectraGuard at each moment. It describes only features that exist in the code today. The date used is the planned general election day, 16 January 2027. The prototype is tested on synthetic data and is not approved for live election use, so this is a plan for how a restricted deployment would run, not a record of a real day.

Who is who:

- **Observer:** an accredited person at a polling unit, signed in with a code and PIN ([observer guide](observer-guide.md)).
- **Reviewer, coordinator, moderator, admin:** staff of the observation organisation in the situation room ([staff guide](staff-guide.md)).
- **Citizen:** anyone, with no account ([citizen guide](citizen-guide.md)).

Terms such as BVAS, VIN and EC8A are explained in the [glossary](glossary.md).

Three rules hold all day. A person makes every decision. A second coordinator approves public rumour replies and safety notices. ElectraGuard never declares, adds up or projects results. Only INEC declares results.

---

## The evening before: set-up

| Who | What they do | Where |
|---|---|---|
| **Admin** | Create a batch of observer codes (1 to 500 per batch). Each code has a setup PIN shown once, on the printed card. Add staff with their roles. Check the settings: report intake open, the practice SMS and USSD simulator off for a live election, retention set. | Staff console: Observer codes, Staff, Settings ([staff guide, section 5](staff-guide.md#5-admin)). Code: `backend/accounts/staff_admin.py`, `backend/accounts/observer_credentials.py`, `backend/staff/` |
| **Observer** | Sign in with the card, choose a PIN and a language, and try the checklist once while still on a network. Signing in before polling day keeps the opening rush small. | [Observer guide, sections 1 and 2](observer-guide.md#2-sign-in-with-your-observer-code-and-pin). Code: `backend/accounts/observer_auth.py` |
| **Coordinator** | Sign in with the authenticator code. Review the rumour desk: log the rumours already circulating, draft factual replies, and have a second coordinator approve them. | [Staff guide, section 3](staff-guide.md#3-coordinator). Code: `backend/rumours/views.py`, `backend/rumours/matching.py` |
| **Coordinator** | Send a logistics check-in to wards, for example "Have election materials arrived?". Observers answer Yes, No or Not seen. | Operations, Check-ins. Code: `backend/notices/views.py` |
| **Operator** | Run the background jobs: the review clock sweep, the surge detector and, if wanted, the hourly publication. | `backend/clocks/management/commands/run_review_clocks.py`, `backend/ops/management/commands/run_emerging_alerts.py`, `backend/publicdata/management/commands/publish_hourly_snapshots.py` |

The resilience drills (offline, lost replies, backup and restore) are in [`RESILIENCE.md`](../submission/RESILIENCE.md). Field operations steps are in [`field-operations.md`](../field-operations.md).

## Arrival and opening of the polling unit

| Who | What they do | Where |
|---|---|---|
| **Observer** | Fill in the **Arrival** stage, then **Opening**: did it open on time, were all materials present, were officials and party agents present. If something is missing, say which items. With no network, the answers wait on the phone and send themselves later. | [Observer guide, sections 6 and 8](observer-guide.md#8-polling-day-checklist). Frontend: `frontend/app/(observer)/o/checklist/`. Code: `backend/reports/structured_input.py` |
| **Observer** | Report an incident in seven short steps if something goes wrong, for example late or missing materials. A receipt code confirms it was received. | [Observer guide, sections 4 and 5](observer-guide.md#4-report-an-incident). Code: `backend/reports/v1_views.py`, `backend/reports/incident_input.py` |
| **Coordinator** | Watch **Operations: Coverage** to see which expected polling units have sent their checklist and where there are most "No" answers. Look at the late-materials risk estimate. It comes from a model trained on synthetic logistics data, not INEC records. | [Staff guide, section 3](staff-guide.md#3-coordinator). Code: `backend/ops/observations.py` |
| **Citizen** | Report a problem on the web, or by SMS or USSD, and keep the receipt code. | [Citizen guide, sections 1, 2 and 6](citizen-guide.md#1-report-what-you-saw-no-account). Code: `backend/reports/citizen_views.py`, `backend/phone_channels/` |

What happens inside the system when a report arrives:

1. Personal details in the text are replaced by tokens before staff read it (`backend/privacy/redactor.py`).
2. The system suggests a category and an urgency, labelled "Suggested, not decided". A danger word in any of the five languages raises urgency (`backend/reports/triage.py`, `backend/reports/danger.py`). If it is not confident, it says so and suggests nothing.
3. Possible duplicates are listed for the reviewer, who chooses to link them or keep them apart.
4. A review clock starts, with a target time by urgency (`backend/clocks/`).

## Accreditation and voting

| Who | What they do | Where |
|---|---|---|
| **Observer** | Fill in the **Accreditation** stage: was the device working, was priority given to those who needed it, how big was the queue. Then the **Voting** stage: was secrecy kept, was assistance available, was there disruption, was any inducement seen. "I did not see" is always a valid answer. | [Observer guide, section 8](observer-guide.md#8-polling-day-checklist) |
| **Observer** | If anyone is in danger right now, answer yes on step 2 of a report. The app first shows "Get safe first" and the advice to call 112. The app does not send help. | [Observer guide, section 4](observer-guide.md#4-report-an-incident). Code: `backend/reports/danger.py` |
| **Reviewer** | Work the **Queue**, ordered by urgency and danger. Open a case, **Start review**, **Accept** or **Correct** each suggestion, ask the reporter a formal question, and close with an outcome. The reporter sees the question in the app, on the status page or by SMS. | [Staff guide, section 2](staff-guide.md#2-reviewer-queue-and-case). Frontend: `frontend/app/(staff)/s/queue/`, `s/cases/`. Code: `backend/reports/reviewer_views.py` |
| **Coordinator** | **Assign** cases to reviewers in bulk, with a suggested reviewer for each. Watch the cluster warnings and the emerging alerts. They mean more reports than usual from one area. They are leads for a person, not findings. | [Staff guide, section 3](staff-guide.md#3-coordinator). Code: `backend/reports/operations_views.py`, `backend/ops/clusters.py`, `backend/ops/emerging.py` |
| **Coordinator** | Send a check-in to a ward or LGA. A **safety** notice waits until a different coordinator approves it. Answers show which wards have not replied. | Operations, Check-ins. Code: `backend/notices/views.py` |
| **Coordinator** | When a new rumour spreads, log it on the **Rumour desk**, see matching field reports, draft a reply, and have a second coordinator approve it. | Rumour desk. Code: `backend/rumours/views.py` |
| **Citizen** | Check a rumour at `/check` or by SMS `CHECK`. The answer is a coordinator-approved reply, or "We have not checked this yet", or advice to call 112 if danger is mentioned. A message that is not matched is queued for the rumour desk. | [Citizen guide, section 4](citizen-guide.md#4-check-a-rumour). Code: `backend/rumours/public_views.py` |
| **Moderator** | Review observer discussions that were flagged or may name a person. Hide a post with a reason, or close the discussion. | [Staff guide, section 4](staff-guide.md#4-moderator). Code: `backend/discussions/` |
| **Admin** | Watch **Security** alerts such as repeated wrong PINs or a sudden burst of reports. If a phone is lost, revoke its code, which signs the observer out on every phone. If needed, pause new report intake. Reports already received are not affected. | [Staff guide, section 5](staff-guide.md#5-admin). Code: `backend/security/`, `backend/accounts/staff_admin.py` |

## Closing and counting

| Who | What they do | Where |
|---|---|---|
| **Observer** | Fill in the **Closing and counting** stage: did the unit close on time, was counting done in public, did agents sign. A stage can be turned into an incident report with one tap. | [Observer guide, section 8](observer-guide.md#8-polling-day-checklist) |
| **Reviewer** | Keep working the queue. The review clocks show which cases are overdue, and a background sweep raises one alert for each overdue clock. Staff screens in this build do not show a countdown. | [Staff guide, section 6](staff-guide.md#6-review-clocks). Code: `backend/clocks/sweep.py` |
| **Coordinator** | Send follow-up check-ins. Keep the rumour desk current, since false claims about counting often spread at this time. | As above |

## Results posted and collation

| Who | What they do | Where |
|---|---|---|
| **Observer** | Fill in the **Results posted** stage. Then use **Check the result sheet**: photograph the sheet posted for the public. The server reads the numbers and fills in what it can. The observer checks and corrects every number, ticks the box to confirm and sends it. | [Observer guide, section 9](observer-guide.md#9-result-sheet-check). Frontend: `frontend/app/(observer)/o/checklist/results/`. Code: `backend/reports/result_ocr.py` |
| **Reviewer** | See the consistency flags on the case, with possible harmless explanations, under the words "This is not a result." The flags are: accredited above registered, votes plus rejected not equal to accredited, a likely swapped digit, rounded numbers, and numbers identical to another unit's sheet. | [Staff guide, section 2](staff-guide.md#2-reviewer-queue-and-case). Code: `backend/reports/result_checks.py` |
| **Coordinator** | On **Publish**, preview a release of reviewed observations. The cutoff must be at least 60 minutes in the past. Counts below 5 are hidden. Check the preview, then **Approve and publish**, or discard it. An hourly release can be switched on, and the approver's name is recorded. | [Staff guide, section 3](staff-guide.md#3-coordinator). Code: `backend/publicdata/aggregate.py`, `backend/publicdata/views.py` |
| **Citizen and media** | Read the **Results** page: totals of reviewed observations by state, type and hour. Any number below 5 shows as "fewer than 5". These are reviewed observations, **not official results**. | [Citizen guide, section 7](citizen-guide.md#7-public-results). Frontend: `frontend/app/(public)/results/` |
| **Admin** | Check that the audit record is intact: every action is chained with the hash of the one before. | [Staff guide, section 5](staff-guide.md#5-admin). Code: `backend/staff/audit.py` |

## The days after

- Reviewers close the remaining cases.
- Coordinators publish a last reviewed release.
- The admin sets the retention period (30 to 730 days). Records older than that are deleted when the retention purge is run.
- The team reviews what worked and what did not, including the answers the rumour check could not give. Staff add new approved answers for the next day.

## What ElectraGuard does not do on this day

- It does not connect to INEC systems, BVAS devices or the IReV portal ([`SAFETY_AND_LIMITATIONS.md`](../submission/SAFETY_AND_LIMITATIONS.md)).
- It does not send help to anyone in danger. Reports go to reviewers, not to the police.
- It does not declare, add up or project results.
- It does not use phone GPS or ask for names or phone numbers.
- It is not endorsed by INEC.

## Try the same day on synthetic data

[`docs/demo/RUN-THE-DEMO.md`](../demo/RUN-THE-DEMO.md) starts a seeded synthetic polling day so that each step above can be followed on screen.
