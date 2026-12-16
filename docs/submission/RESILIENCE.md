# Resilience Report: ElectraGuard AI

**Team:** Cairn · **Date:** 9 December 2026 · **Status:** prototype, tested in isolated CI runs

> **In plain words:** polling day is the worst day for things to break. Phones lose signal, servers restart and someone may attack the system. This report shows what keeps ElectraGuard working when parts fail, and how each claim was tested. Every drill below runs automatically in GitHub Actions against the real Docker stack, with synthetic data. Nothing has been tested on a live election network.

The main drills run in the [Verify private deployment](../../.github/workflows/verify-private-deployment.yml) workflow. Latest successful run on `production-readiness`: [run 46311038301](https://github.com/cairnafrica/Electraguard-Ai/actions/runs/46311038301) (commit `611d491`, 29 November 2026).

## 1. What we protect

| Promise | Why it matters on polling day |
|---|---|
| An observer's report is never lost, even with no signal | Most polling units have weak or no data coverage at peak hours |
| A report is never counted twice | Observers press Send again when the network is slow |
| Reviewers can keep working if the AI part fails | The AI only suggests; people decide |
| Records can be restored after a crash or attack, and changes can be detected | Results disputes need trustworthy records |
| The system can be paused and rolled back safely | A bad release must not take reports down with it |

## 2. Drills and evidence

| Failure | What the system does | How it is tested | Evidence |
|---|---|---|---|
| **No network on the phone** | Reports wait in an outbox in the browser's storage (IndexedDB) and send themselves when the network returns. A service worker keeps the app loading offline | Browser tests switch the network off mid-flow | [`02-offline`](../../frontend/e2e/observer-real/02-offline.spec.ts), [`09-service-worker`](../../frontend/e2e/observer-real/09-service-worker.spec.ts) |
| **The reply is lost after the server saved the report** | The phone retries with the same `Idempotency-Key`; the server returns the first result, so one report is stored | Browser test drops the response | [`03-lost-response`](../../frontend/e2e/observer-real/03-lost-response.spec.ts), [`backend/reports/idempotency.py`](../../backend/reports/idempotency.py) |
| **A photo upload is cut off** | The upload resumes; a retried photo returns the existing attachment, so the case still has one photo | Browser test kills the upload; CI throttles a 2 MiB photo to 128 KiB/s and retries it | [`04-killed-upload`](../../frontend/e2e/observer-real/04-killed-upload.spec.ts), "Verify all three roles" step in the workflow |
| **The AI triage worker is down** | Reports still arrive and reviewers sort them by hand. When the worker returns it catches up | The full three-role browser check runs **with the triage worker stopped**; a backend test makes the worker fail and retry | [`scripts/verify-core.cjs`](../../scripts/verify-core.cjs), `test_failure_and_retry_leave_manual_review_available` in [`backend/reports/test_triage.py`](../../backend/reports/test_triage.py) |
| **The queue backs up** | An operations check raises a machine-readable alert when reports wait too long | CI sets a 1-second threshold and checks the alert fires | "Exercise the private operations alert signal" step |
| **A sudden flood of reports** | Rate limits on public and phone endpoints; the surge detector alerts coordinators (false alarms 0.39 an hour on 20 planted surges) | Backend tests and the surge evaluation | [`docs/eval/emerging-alerts.md`](../eval/emerging-alerts.md), [`LOAD_AND_COST.md`](LOAD_AND_COST.md) |
| **The database is lost** | Encrypted backup with GnuPG (`deploy/backup-encrypted.sh`), restored into a separate database | CI backs up, decrypts and restores, then compares closed cases, two maximum-size photos and their audit history | "Verify encrypted backup and restore" step; [`scripts/verify-restored-data.py`](../../scripts/verify-restored-data.py) |
| **A stolen session survives in a backup** | After a restore, all restored sessions are revoked; the live system's sessions are untouched | CI uses a session copied in the backup, shows it works in the restore, revokes it and shows it is refused | [`tests/fixtures/verify_restored_session.py`](../../tests/fixtures/verify_restored_session.py) |
| **A bad release** | Intake is paused, the previous application images are started against the current database, then upgraded again | CI rehearses rollback and re-upgrade and checks the records match before and after | "Rehearse application image rollback with intake paused" step |
| **Someone edits past records** | Each organisation's audit events form a SHA-256 chain; `GET /api/v1/audit/verify` names the first broken event | Backend tests change a past event and check it is caught | [`backend/staff/test_audit.py`](../../backend/staff/test_audit.py), [`backend/staff/test_integrity_fixes.py`](../../backend/staff/test_integrity_fixes.py) |
| **Corrupted evidence after a restore** | The restore checker compares hashes, relationships and audit versions | A deliberately corrupted file in a rolled-back transaction was detected | [`docs/engineering-handoff.md`](../engineering-handoff.md), 21 November entry |
| **An attacker guesses PINs or passwords** | Locks after 5 wrong tries; security alerts for new staff networks and unusual access | Backend tests | [`SECURITY_ASSESSMENT.md`](SECURITY_ASSESSMENT.md), V2 |
| **Intake must stop** | Intake is paused by default in production until an operator opens it | Production-settings test and CI | [`backend/config/test_deployment.py`](../../backend/config/test_deployment.py) |

## 3. Earlier runs

The same drills passed on earlier commits, recorded in the [engineering handoff](../engineering-handoff.md):
[recovery run](https://github.com/cairnafrica/Electraguard-Ai/actions/runs/44945800755),
[Docker browser and recovery run](https://github.com/cairnafrica/Electraguard-Ai/actions/runs/44956437613),
[populated recovery run](https://github.com/cairnafrica/Electraguard-Ai/actions/runs/44976829468),
[restore and rollback rehearsal](https://github.com/cairnafrica/Electraguard-Ai/actions/runs/44977462251).

## 4. Not yet tested

- **The triage worker killed in the middle of a surge** while reviewers keep working. The worker-down and surge cases are tested separately, not together.
- **A physical Android phone on a weak network.** The browser tests emulate phones on Fast 3G and Slow 3G ([`docs/eval/device-simulation.md`](../eval/device-simulation.md)). The team has run a TalkBack check on Android and reports it went well; a weak-network check on a physical budget phone is still planned.
- **Recovery time and data-loss targets** (RTO and RPO) on the intended host. The drills prove restore works; they do not measure how long it takes in production.
- **Real SMS and USSD gateways.** The handlers are tested only through the simulator.
- **Distributed denial of service.** Rate limits help against single sources; a large attack would need protection from the hosting provider.
