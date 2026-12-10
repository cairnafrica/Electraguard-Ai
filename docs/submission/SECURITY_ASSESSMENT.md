# Security Self-Assessment: OWASP ASVS 4.0.3, Level 2

**Team:** Cairn · **Date:** 9 December 2026 · **Status:** prototype, self-assessed

> **In plain words:** we checked ElectraGuard against the OWASP Application Security Verification Standard, Level 2, which is the level OWASP suggests for apps that hold sensitive data. Each row names the code that meets the control and the test that proves it. Where we fall short, the row says **Not met** or **Partly met**. This is our own assessment. No outside security audit or penetration test has been done.

Automated scanning (secrets, code, dependencies, container images and a ZAP baseline) is covered separately by the CI security job. This table covers the controls a scanner cannot judge.

**Summary:** 51 controls checked · 43 met · 5 partly met · 3 not met.

## V1 Architecture and threat model

| Control | Status | Evidence |
|---|---|---|
| 1.1.2 Threat model for the design | Met | [`THREAT_MODEL.md`](THREAT_MODEL.md) |
| 1.4.1 Access control enforced on a trusted server, not in the browser | Met | Every API view checks the role on the server ([`backend/accounts/permissions.py`](../../backend/accounts/permissions.py)); DRF default is `IsAuthenticated` ([`backend/config/settings.py`](../../backend/config/settings.py)) |
| 1.5.1 Data classified by sensitivity | Met | Data inventory in [`DPIA.md`](DPIA.md) |

## V2 Authentication

| Control | Status | Evidence |
|---|---|---|
| 2.1.1 Passwords at least 12 characters | Met | `MinimumLengthValidator` with `min_length: 12` for staff ([`backend/config/settings.py`](../../backend/config/settings.py)) |
| 2.2.1 Anti-automation against credential stuffing and brute force | Met | Staff: lock after 5 wrong passwords per email and per IP and email, separate TOTP throttle ([`backend/accounts/staff_auth.py`](../../backend/accounts/staff_auth.py)). Observers: 5 wrong PINs in 15 minutes lock the code for 15 minutes, 10 in 24 hours until a coordinator resets it. Tests: `test_password_and_ip_lockout`, `test_totp_session_and_account_lockouts`, `test_temporary_and_permanent_locks_and_reset` |
| 2.2.3 Second factor for privileged users | Met | Staff must enrol and use a time-based one-time code (TOTP); replay and clock drift are tested (`test_replay_and_clock_drift` in [`backend/accounts/test_staff_auth.py`](../../backend/accounts/test_staff_auth.py)) |
| 2.4.1 Passwords stored with an approved slow hash | Met | Django PBKDF2-SHA256 for staff; observer PINs PBKDF2-SHA256 with 1,000,000 iterations ([`backend/accounts/observer_credentials.py`](../../backend/accounts/observer_credentials.py)) |
| 2.5.1 Initial and reset secrets are random, single use and expire | Met | Staff invites are single use with expiry and never show the secret again on replay (`test_invite_single_use_expiry_and_no_secret_on_replay`) |
| 2.5.2 No password hints or knowledge-based answers | Met | None exist |
| 2.8.1 TOTP codes valid only for a short window | Met | 30-second steps, replay rejected ([`backend/accounts/staff_auth.py`](../../backend/accounts/staff_auth.py)) |
| 2.8.3 TOTP secrets protected at rest | Met | Encrypted with Fernet under a key derived from the server secret, with key rotation through `SECRET_KEY_FALLBACKS` |
| 2.1.7 Passwords checked against breached-password lists | **Not met** | Only the length, common-password and similarity validators are used. No breached-password lookup |

## V3 Session management

| Control | Status | Evidence |
|---|---|---|
| 3.2.1 New session token on sign-in | Met | Django `login()` rotates the session key |
| 3.3.1 Sign-out and expiry invalidate the session on the server | Met | Server-side sessions; 8-hour lifetime, ended when the browser closes ([`backend/config/settings.py`](../../backend/config/settings.py)) |
| 3.3.4 Users and admins can end all sessions | Met | Offboarding and observer revocation end every session (`test_offboarding_revokes_all_sessions_and_preserves_assignments_and_previous_actor`, `test_revoke_ends_two_clients_and_only_correct_pin_reveals_revocation`) |
| 3.4.1–3.4.3 Cookies set `Secure`, `HttpOnly` and `SameSite` | Met | `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `CSRF_COOKIE_HTTPONLY` outside debug; checked over HTTPS by [`scripts/verify-private-api.cjs`](../../scripts/verify-private-api.cjs) |
| 3.5.3 Protection against cross-site request forgery | Met | Django CSRF on every state change (`test_sign_in_requires_csrf_and_valid_credentials`, `test_create_requires_csrf`) |

## V4 Access control

| Control | Status | Evidence |
|---|---|---|
| 4.1.1 Least privilege; each role reaches only its own workspace | Met | `test_every_role_can_access_only_its_own_workspace`, `test_named_account_has_only_the_application_role` |
| 4.2.1 Protection against reading or changing other people's records (IDOR) | Met | Every query is scoped to the user's organisation ([`backend/accounts/organisations.py`](../../backend/accounts/organisations.py)); another organisation's records return 404 (`test_organisation_separation_returns_404`, `test_other_organisation_reports_are_invisible`) |
| 4.2.1 Only the assigned reviewer sees case evidence | Met | Reassignment removes the previous reviewer's access (`test_assignment_and_reassignment_revoke_previous_access`) |
| 4.3.1 Administrative actions need a second factor | Met | All staff, including admins, sign in with TOTP |
| 4.1.3 Sensitive actions need a second person | Met | A safety notice and a public rumour reply each need approval from a different coordinator ([`backend/notices/views.py`](../../backend/notices/views.py), `test_response_requires_another_coordinator_and_is_replayable`) |

## V5 Validation, sanitisation and encoding

| Control | Status | Evidence |
|---|---|---|
| 5.1.3 All input validated on the server | Met | Field-by-field validation with a structured error contract ([`backend/staff/test_contract_errors.py`](../../backend/staff/test_contract_errors.py)) |
| 5.3.3 Output encoded for the context | Met | React escapes text by default; the API returns JSON only |
| 5.3.4 Database queries use parameters | Met | Django ORM only; no raw SQL built from input |
| 5.2.x Untrusted text kept out of AI instructions | Partly met | Triage and rumour matching are classifiers and retrieval, not a chat model, so text cannot instruct them. The red-team set in `docs/eval/` tests this further |

## V6 Stored cryptography

| Control | Status | Evidence |
|---|---|---|
| 6.2.1 Approved algorithms only | Met | PBKDF2-SHA256, HMAC-SHA256, Fernet (AES-128-CBC with HMAC-SHA256), SHA-256 |
| 6.2.5 Phone numbers and other identifiers stored as keyed hashes | Met | `salted_hmac` with a purpose-scoped salt; only the hash is stored |
| 6.4.1 Keys managed outside the code and rotatable | Partly met | Secrets come from the environment and the deployment refuses weak production settings ([`backend/config/deployment.py`](../../backend/config/deployment.py)); `SECRET_KEY_FALLBACKS` allows rotation. No hardware or cloud key store is used yet |

## V7 Errors and logging

| Control | Status | Evidence |
|---|---|---|
| 7.1.1 Logs hold no credentials, session tokens or personal data | Met | Request log filter ([`backend/config/logging_filters.py`](../../backend/config/logging_filters.py), tested in `test_logging_filters.py`); redaction leak test `test_zero_leaks_in_logs` |
| 7.2.1 Authentication events logged | Met | Sign-in failures and locks raise security alerts ([`backend/security/detectors.py`](../../backend/security/detectors.py)) |
| 7.3.3 Audit record protected from change | Met | Per-organisation SHA-256 chain; `GET /api/v1/audit/verify` finds the first changed event (`test_verify_reports_the_first_broken_event`). Someone who controls the whole database could rebuild the chain; an outside copy of the chain head would close that gap |
| 7.4.1 Errors show no stack traces or internals | Met | `DEBUG` is off in production and refused by the production settings check |
| 7.1.4 Logs shipped to a central, protected store | **Not met** | Logs go to the container's output only |

## V8 Data protection

| Control | Status | Evidence |
|---|---|---|
| 8.2.1 Sensitive responses not cached | Met | Evidence downloads are sent with `no-store`, checked by [`scripts/verify-private-api.cjs`](../../scripts/verify-private-api.cjs) |
| 8.3.1 Personal data minimised and hidden from staff who do not need it | Met | Automatic redaction (recall 96.3%, precision 99.8%, [`docs/eval/redaction.md`](../eval/redaction.md)); original text only for the assigned reviewer with a written reason, 30 times an hour, audited |
| 8.3.8 Retention limits and deletion | Partly met | Per-organisation retention of 30 to 730 days and `purge_retention`; citizen withdrawal deletes the report. The purge must be scheduled by the operator |
| 8.1.6 Backups encrypted and restore tested | Met | Encrypted backup and isolated restore run in CI; see [`RESILIENCE.md`](RESILIENCE.md) |

## V9 Communications

| Control | Status | Evidence |
|---|---|---|
| 9.1.1 TLS for all traffic, HSTS | Met | HTTPS redirect and one-year HSTS outside debug; nginx gateway terminates TLS ([`deploy/`](../../deploy/)) |

## V10 Malicious code and supply chain

| Control | Status | Evidence |
|---|---|---|
| 10.3.2 Dependencies pinned and checked | Partly met | `requirements.txt` and `package-lock.json` pin versions; dependency and image scanning runs in the CI security job. No signed builds yet |

## V11 Business logic

| Control | Status | Evidence |
|---|---|---|
| 11.1.2 Rate limits on business actions | Met | Limits on sign-in, public rumour checks, phone channels and original-text access (`test_chk02_redacts_matches_increments_and_rate_limits`, `test_ip_rate_limit_and_csrf`) |
| 11.1.4 Repeated or racing requests handled safely | Met | `Idempotency-Key` on sends; version checks on case actions (`test_concurrent_actions_with_same_version_record_one_change`) |

## V12 Files and resources

| Control | Status | Evidence |
|---|---|---|
| 12.1.1 Upload size limits | Met | 2 MiB per photo, 16 million pixels, animated images refused ([`backend/reports/uploads.py`](../../backend/reports/uploads.py)) |
| 12.2.1 File type checked by content, not name | Met | Pillow must decode the file as the declared type ([`backend/reports/photo_processing.py`](../../backend/reports/photo_processing.py)) |
| 12.4.1 Uploads kept outside the web root and served only after an access check | Met | Private media store, organisation-scoped download views |
| Metadata removed from photos | Met | Pixels are copied into a fresh image so no metadata survives; tested in `test_image_metadata_is_removed` |
| 12.4.2 Uploads scanned for malware | **Not met** | Photos are re-encoded, which drops embedded payloads, but no antivirus scan runs |

## V13 API

| Control | Status | Evidence |
|---|---|---|
| 13.1.3 API responses carry no sensitive data in URLs | Met | Credentials and receipt proofs are sent in request bodies |
| 13.2.1 Methods and content type enforced | Met | DRF JSON renderer only; method checks per view |

## V14 Configuration

| Control | Status | Evidence |
|---|---|---|
| 14.1.1 Production settings checked at start-up | Met | `validate_production_settings` refuses a weak secret key, missing hosts or a wrong origin ([`backend/config/deployment.py`](../../backend/config/deployment.py), `test_deployment.py`) |
| 14.4.x Security headers | Partly met | Content-Security-Policy, `frame-ancestors 'none'`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` with geolocation off everywhere except the report steps (`/o/new/*`), where "Find polling units near me" uses the position on the phone only ([`frontend/next.config.ts`](../../frontend/next.config.ts)). The policy still allows `'unsafe-inline'` scripts, which Next.js needs without nonces |

## What we would do before a real deployment

1. An independent penetration test and review of the audit chain and the phone-channel webhooks.
2. A breached-password check for staff, malware scanning of uploads, and central log storage.
3. Script nonces so the Content-Security-Policy can drop `'unsafe-inline'`.
4. Keys in a managed key store, and a copy of the audit chain head held outside the database.
