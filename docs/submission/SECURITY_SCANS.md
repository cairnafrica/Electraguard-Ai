# Security scans

Four free scanners run in CI on every pull request and on every push to `production-readiness`
(`.github/workflows/security.yml`). None of them needs an account or a token. Each job uploads its
report as a run artifact. This page lists the tools, how to run them, and what they found when they
were first run on this repository.

## Tools and versions

| Scan | Tool and version | What it checks | Fails the job when | Artifact |
|---|---|---|---|---|
| Secrets | gitleaks 8.30.1 | Every commit in the history, with the rules in `.gitleaks.toml` | Any leak that is not allow-listed | `gitleaks-report` |
| Code patterns | Semgrep 1.188.0 (from pip) with `p/owasp-top-ten`, `p/python`, `p/django`, `p/typescript` | Backend and frontend source | Any finding of severity WARNING or ERROR that is not suppressed | `semgrep-report` |
| Dependencies and infrastructure files | Trivy 0.77.0 | `backend/requirements.txt`, `scripts/loadtest/requirements.txt`, `frontend/package-lock.json`, the Dockerfiles under `deploy/` | A HIGH or CRITICAL finding that has a fix available | `trivy-reports` (findings and a CycloneDX software bill of materials, `sbom.cdx.json`) |
| Running application | OWASP ZAP 2.17.1 baseline (image `zaproxy/zap-stable`, pinned by digest) through `zaproxy/action-baseline` v0.15.0 | The Docker stack from `deploy/compose.yaml`, started the same way as in `verify-private-deployment.yml`, reached through the HTTPS gateway | A rule set to `FAIL` in `.zap/rules.tsv` | `zap-baseline-report` (HTML, JSON and Markdown) |

The gitleaks and Trivy binaries are downloaded from their GitHub releases and checked against a
SHA-256 hash written in the workflow. Third-party actions are pinned to full commit hashes, like the
other workflows.

## Run them yourself

Run these from the repository root.

```bash
# Secrets, full history
gitleaks git --no-banner --redact .

# Code patterns
python -m pip install semgrep==1.188.0
semgrep scan --config p/owasp-top-ten --config p/python --config p/django --config p/typescript \
  --metrics=off --severity WARNING --severity ERROR --error

# Dependencies, infrastructure files and the software bill of materials
trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 .
trivy fs --format cyclonedx --output sbom.cdx.json .
```

For ZAP, start the stack as the private-deployment workflow does, then scan it:

```bash
export ELECTRAGUARD_RELEASE=local ELECTRAGUARD_HOST=localhost OBSERVATION_INTAKE_ENABLED=false
# Create ELECTRAGUARD_SECRET_DIR and ELECTRAGUARD_TLS_DIR as in the "Configure isolated runtime" step, then:
docker compose -f deploy/compose.yaml --profile maintenance build backend frontend
docker compose -f deploy/compose.yaml up -d --wait postgres
docker compose -f deploy/compose.yaml --profile maintenance run --rm migrate
docker compose -f deploy/compose.yaml up -d --wait backend frontend gateway
mkdir -p zap-out && cp .zap/rules.tsv zap-out/ && chmod 777 zap-out
docker run --rm --network host -v "$PWD/zap-out:/zap/wrk:rw" \
  zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c \
  zap-baseline.py -t https://localhost -c rules.tsv -I -r report.html -J report.json
```

## What was found on the first run

Status is `fixed` (the code or dependency changed) or `justified` (reason in the table).

### Trivy

| Rule | File | Severity | Status |
|---|---|---|---|
| 29 Pillow advisories (5 critical, 24 high), for example CVE-2026-112393 and CVE-2026-96639 | `backend/requirements.txt`, `scripts/loadtest/requirements.txt` | Critical and high | Fixed: Pillow 12.3.0 to 13.0.0. The backend suite passes. |
| 3 cryptography advisories: CVE-2026-69247, CVE-2026-69249, GHSA-537c-gmf6-5ccf | `backend/requirements.txt` | High | Fixed: cryptography 46.0.7 to 50.0.2 (the fixes need 50.0.0 or later). The backend suite passes. |
| DS-0002, image user should not be root | `deploy/azure/gateway.Dockerfile` | High | Fixed: the image now runs as `nginx`. Both listeners are above port 1024. Built and started as that user, the gateway served on 8080 and 8081. |
| DS-0026, no HEALTHCHECK, in four Dockerfiles | `deploy/*.Dockerfile`, `deploy/azure/*.Dockerfile` | Low | Not in scope of the gate (below HIGH). Health is checked by the orchestrator: `deploy/compose.yaml` defines the container health checks. |

`npm audit --omit=dev` and Trivy report no vulnerability in `frontend/package-lock.json`.

### gitleaks

35 matches in 382 commits, in 3 groups. None is a credential. They are allow-listed in
`.gitleaks.toml`, each by a narrow pattern rather than by file, so a real key in the same file would
still be found. After the allow-list the full history scans clean.

| Rule | Where | Severity | Status |
|---|---|---|---|
| `generic-api-key`, 26 matches | Interface code, for example `key: "o15.material.ballots"` in `checklist.ts`, `OpsView.tsx`, `StartFlow.tsx`, `public.ts` | Not a secret | Justified: the property `key` holds a translation message key. |
| `generic-api-key`, 6 matches | `deploy/azure/main.bicep`, `vault.bicep`, `deploy.sh` | Not a secret | Justified: the values are Azure built-in role definition identifiers for Key Vault Secrets Officer and User, which Microsoft publishes. |
| `generic-api-key`, 3 matches | `backend/accounts/test_staff_auth.py`, a deleted `backend/staff/test_errors.py` | Not a secret | Justified: synthetic passwords and authenticator seeds used only inside unit tests, against a throw-away database. |

### Semgrep

The first local run reported 25 findings, and the first CI run with the registry packs 2 more, of severity WARNING or ERROR in shipped code. All are
justified; each carries an inline `nosemgrep` comment with the reason, so the exception stays next
to the code it covers. Test files, `docs/design/` (design assets that are not deployed) and
`frontend/e2e/` (browser test scripts) are listed in `.semgrepignore`.

| Rule | Files | Severity | Status |
|---|---|---|---|
| `request-host-used` (2), found by the registry packs in the first CI run | `deploy/gateway.conf.template`, `deploy/azure/gateway.conf.template` | Warning | Justified: the flagged line is the host allow-list itself. It compares `$host` with the configured `ELECTRAGUARD_HOST` and returns 421 for anything else, which is the validation the rule asks for. |
| `dangerous-subprocess-use-audit` (7) | `backend/reports/media_av/probe.py`, `transcode.py`, `transcribe.py` | Error | Justified: ffmpeg and ffprobe are started with an argument list and no shell. The only variable parts are paths the server builds. |
| `no-csrf-exempt` (2) | `backend/phone_channels/views.py` | Warning | Justified: the SMS and USSD webhooks are called by the telephone gateway, which cannot send a CSRF token. Each call must carry the secret in the URL path. |
| `unvalidated-password` (2) | `backend/accounts/models.py`, `backend/reports/management/commands/seed_demo_day.py` | Warning | Justified: the manager and the seeding command only store a password. Callers run `validate_password` first (`staff_auth.py`, `provision_account.py`). |
| `missing-throttle-config` | `backend/config/settings.py` | Warning | Justified: rate limits are applied per endpoint in the views, not through Django REST framework throttles. |
| `dynamic-urllib-use-detected` | `backend/phone_channels/management/commands/send_channel_sms.py` | Warning | Justified: the URL is operator configuration (`CHANNEL_SMS_API_URL`), never request input. |
| `prototype-pollution-loop` (3) | `frontend/lib/i18n/core.ts`, `homeText.ts`, `staffText.ts` | Warning | Justified: the loop only reads developer-defined message keys and assigns nothing. |
| `detect-redos` | `frontend/app/(staff)/s/_views/CaseView.tsx` | Warning | Justified: each repeated group needs a literal underscore, so the pattern is not ambiguous. |
| `html-in-template-string` (3) | `frontend/public/sw.js`, `frontend/app/(dev)/dev/observer/viewer-more.tsx` | Warning | Justified: the strings are built from fixed text in the same file, with no user input. |
| `playwright-goto-injection` | `scripts/verify-core.cjs` | Warning | Justified: the origin is set by the verifier's environment. |
| `formatted-sql-query` and `sqlalchemy-execute-raw-query` (2 places) | `scripts/verify-restored-data.py` | Warning, error | Justified: table and column names cannot be query parameters and come from constants in the same file. No value is interpolated. |

### OWASP ZAP baseline

The baseline scan is passive. It spiders the public pages and reads responses. It does not sign in
and sends no attack traffic, so it checks headers, cookie flags and page content, not the signed-in
interface. Access control, input handling and the signed-in API are covered by the backend test
suite and by the ASVS self-assessment.

First run: 0 FAIL, 5 alert types, 57 rules passed. Nothing is high or critical.

| Rule | Where | Severity | Status |
|---|---|---|---|
| 10055 CSP: `script-src` and `style-src` allow `unsafe-inline` | Every page | Medium | Justified, and kept visible as a warning in each report. Next.js writes inline bootstrap scripts and styles. A strict policy needs a fresh nonce per request, which would stop the static pages from being prerendered. The policy still restricts every other source and sets `frame-ancestors 'none'`, `base-uri 'self'` and `form-action 'self'`. Adopting nonces is the way to close it. |
| 10202 Absence of anti-CSRF tokens | `/sign-in` | Medium | Justified, ignored in `.zap/rules.tsv`: the page has no HTML form post. The interface sends the `X-CSRFToken` header from `/api/auth/csrf` on every unsafe request and Django rejects the request without it. |
| 10015 Re-examine cache-control directives | `/manifest.webmanifest` | Informational | Justified, ignored: a public file with no user data. |
| 10109 Modern web application | Several pages | Informational | Justified, ignored: it only records the kind of application. |
| 10111 Authentication request identified | `/sign-in` | Informational | Justified, ignored: it only records that a sign-in form exists. |

`.zap/rules.tsv` also sets the header and cookie rules the gateway and Django satisfy today (10010,
10011, 10020, 10021, 10035, 10036, 10038, 10054, 10063, 90022) to `FAIL`, so removing one of those
protections fails the job.

## How these results were produced

- gitleaks, Trivy and the Semgrep patterns ran on the repository as committed on this branch,
  before and after the changes above.
- Semgrep could not reach the rule registry (`semgrep.dev`) from the machine where this was
  prepared. The local run used the open `semgrep-rules` repository at commit `8eb1ac1`
  (directories `python`, `javascript` and `typescript`, which hold the same rules as the four packs,
  limited to security rules). CI uses the registry packs named above, so the first CI run can report
  a rule the local run did not. Any such finding has to be fixed or justified the same way.
- ZAP was run on the same machine against the real gateway configuration (`deploy/gateway.conf.template`),
  the production Django settings (`DJANGO_DEBUG=false`, HTTPS behind the proxy) and the production
  frontend build, with the ZAP image pinned in the workflow. The Docker image build of the backend
  could not reach the Debian package mirror from that machine, so the services ran as host processes
  next to an nginx container using the repository's gateway file, not as the compose images. The CI
  job runs the compose stack itself, so its first run is the check of that wiring.
- The backend suite (365 tests) and the frontend lint, type check and build pass after the changes.
