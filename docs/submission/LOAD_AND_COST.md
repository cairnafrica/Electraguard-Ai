# Local Load and Azure Election-Day Cost Estimate

**Hackathon Challenge:** #AI4Elections Track 5 — Election Observation and Citizen Accountability  
**Team:** Cairn  
**Date:** 2026-11-26  
**Status:** Prototype

> **In plain words:** ElectraGuard AI is engineered to be affordable for civil society organisations. On an election day with 1,000 active observers submitting 3,000 incident reports with photographs, the estimated Azure cloud compute and storage cost is approximately $5.18 for 24 hours of operation with 30 days of retained data (or $42.60 per month for continuous server uptime). A local load test on the Gunicorn setup that the deployment files use is reported below. It ran on one shared four-CPU machine without the gateway, so it is not a capacity guarantee. The cost figure is a planning estimate, not a bill: nothing has been deployed to Azure yet.

---

## Measured on Gunicorn

**Date:** 9 December 2026. **Hardware:** a 4 vCPU virtual machine (Intel Xeon, KVM guest, AVX-512), 15 GiB RAM, no swap, Ubuntu 24.04, Python 3.13, PostgreSQL 16.15 (the Compose file and CI use PostgreSQL 17). Locust, Gunicorn and PostgreSQL all ran on this one machine, and other jobs were running on it during the runs. This is a rough planning measurement, not a benchmark.

**What was run.** `deploy/compose.yaml` and the Azure template start the backend as `gunicorn config.wsgi:application --workers 2 --threads 4 --timeout 60 --worker-tmp-dir /dev/shm` with `DJANGO_DEBUG=false`, behind an nginx gateway that terminates HTTPS. Docker is not available on the test machine, so the gateway is replaced by the client: it sends the public host name, `X-Forwarded-Proto: https`, a distinct `X-Forwarded-For` address per observer, the `Origin` header, and a new connection for every request (nginx does not reuse upstream connections in `deploy/gateway.conf.template`). Gunicorn ran with the shipped settings, in production mode, with the same trusted-proxy and allowed-host settings, and `OBSERVATION_INTAKE_ENABLED=true` on an isolated database. The web client (Next.js), nginx and TLS were not in the path.

CPU was divided so the client could not starve the server: Gunicorn on CPUs 0 and 1 (`taskset -c 0,1`), Locust on CPU 3, PostgreSQL unpinned.

```bash
python3 -m venv /tmp/loadvenv && /tmp/loadvenv/bin/pip install -r scripts/loadtest/requirements.txt
export DJANGO_DEBUG=false DJANGO_ALLOWED_HOSTS=loadtest.invalid FRONTEND_ORIGIN=https://loadtest.invalid \
  DJANGO_TRUST_PROXY_HTTPS=true DJANGO_AUTH_TRUSTED_PROXY_IPS=127.0.0.1/32 \
  OBSERVATION_INTAKE_ENABLED=true PRIVATE_MEDIA_ROOT=/tmp/e1media \
  POSTGRES_HOST=127.0.0.1 POSTGRES_DB=<isolated database> POSTGRES_USER=<user> POSTGRES_PASSWORD=<password> \
  DJANGO_SECRET_KEY=<random 96 hex characters>
python backend/manage.py migrate --noinput && python backend/manage.py load_reference_areas

# server: the shipped settings, on two CPUs
cd backend && taskset -c 0,1 gunicorn config.wsgi:application --bind 127.0.0.1:8131 \
  --workers 2 --threads 4 --timeout 60 --worker-tmp-dir /dev/shm

# client, once for each of 10, 50 and 100 observers, with fresh cards each time
python backend/manage.py issue_observer_codes --count 100 --label "Synthetic load" > cards.txt
LOAD_CARDS=cards.txt taskset -c 3 /tmp/loadvenv/bin/locust -f scripts/loadtest/locustfile.py \
  --headless -u 100 -r 5 --stop-timeout 20 --csv load-100
```

**How a run works.** Every simulated observer signs in and sets a PIN first. When the last one is signed in, all start reporting together, the statistics restart and the run stops after 120 seconds (`LOAD_WINDOW`). Sign-in therefore does not appear in the percentiles; it is measured separately below. Each observer repeats one cycle with a 4 to 8 second wait: create an incident report, start a photo upload, send the 960 × 720 synthetic JPEG in two chunks, complete the upload (the server strips metadata and re-encodes the photo during that request). That is five requests per cycle. A real observer files a few reports a day, so one simulated observer is far busier than a real one. The wait is 4 to 8 seconds because the server limits each observer to 30 new uploads an hour.

| Observers | Requests | Requests/sec | p50 | p95 | p99 | Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 1,000 | 8.4 | 36 ms | 120 ms | 320 ms | 0 |
| 50 | 4,769 | 39.9 | 51 ms | 210 ms | 1,000 ms | 0 |
| 100 | 8,302 | 67.7 | 190 ms | 1,200 ms | 1,800 ms | 0 |
| 100, three workers on three CPUs | 9,053 | 75.5 | 85 ms | 380 ms | 1,600 ms | 0 |

All rows are 120 seconds of reporting by the same number of observers, with Gunicorn at `--workers 2 --threads 4` except the last row (`--workers 3 --threads 4`, CPUs 0 to 2). Percentiles are client-observed over all five request types. At 100 observers, the slowest request types were completing a photo (p50 270 ms, p95 1,700 ms) and creating a report (p50 210 ms, p95 1,100 ms). Across the three main runs the whole machine averaged 55%, 40% and 32% idle, and the two Gunicorn CPUs were the limit at 100 observers: a third worker cut the p95 from 1,200 ms to 380 ms. The p99 values are noisy because other jobs shared the machine.

**Sign-in throughput.** `scripts/loadtest/signin_rate.py` signs in a set of fresh cards with a fixed number of simultaneous clients and reports sign-ins per second. A first sign-in sends the eight-digit setup PIN (100,000 hash iterations) and then sets the six-digit PIN (one verification at 100,000 iterations and one hash at 1,000,000 iterations). A returning observer sends the six-digit PIN once (one verification at 1,000,000 iterations). The 1,000,000-iteration work factor was left unchanged. On this CPU one such hash takes 0.13 seconds.

```bash
python scripts/loadtest/signin_rate.py --cards cards.txt --clients 16
```

| Gunicorn | First sign-in | Returning sign-in |
| --- | ---: | ---: |
| 1 worker on 1 CPU (4 threads), 60 and 100 observers | 5.2 and 5.4 per second | 6.7 and 6.6 per second |
| 2 workers on 2 CPUs (as shipped), 200 observers | 10.1 per second | 13.3 per second |

Throughput scales with the number of CPUs given to workers: about 5.3 first sign-ins and 6.6 returning sign-ins per second for each worker that has a CPU to itself. Sign-ins and reports share the same worker threads, so a rush of sign-ins slows reports for as long as it lasts. As a sizing rule, divide the number of observers who sign in at the same time by 5.3, and divide again by the number of seconds the rush may take, to get the number of workers on their own CPU. For example, 1,000 observers who all sign in within one minute need about 17 sign-ins per second, or three to four dedicated workers; spread over ten minutes they need less than one.

**What this does not show.**
- The gateway (nginx, TLS), the Next.js web client, mobile-network latency and a separate database host were not in the path. PostgreSQL ran on the same four CPUs as the server and the client.
- Photos are synthetic and written to a local disk; Azure Files or Blob storage will be slower.
- All observers belonged to one organisation, and each report writes to a tamper-evident audit log that is locked per organisation. That serialises report creation inside an organisation. It did not limit the runs above, but it is the first place to look if one organisation needs a much higher report rate.
- Each simulated observer used its own client address. The server limits sign-ins and PIN setups per client address (30 PIN setups in 10 minutes, 180 sign-ins in 10 minutes), so many observers behind one shared mobile-network address may be asked to wait.
- A 120-second window shows speed at that pace, not whether memory or the database slow down over hours.

**Changes found by this run.**
- The report-creation path counted every report the organisation had received in the last ten minutes, without an index, to decide whether to raise an intake-burst alert. The work grew with the size of the burst. It now counts up to the alert threshold of 100 reports and uses a new index on organisation and creation time. On the 8,000-report test database the check fell from about 1.2 ms (counting 4,481 rows, even with the index in place) to 0.07 ms.
- The Locust file sent plain requests to a development server. It now behaves like the gateway, keeps sign-in out of the percentiles, starts all observers together and stops after a fixed window. Its earlier pace (a report every 1 to 3 seconds) hit the 30-uploads-an-hour limit and produced HTTP 429 responses, so it was slowed to stay under the limit.

### Earlier run on the development server (historical)

On 24 November 2026 a first run used the Django development server (single process) with PostgreSQL 18 on a Windows laptop (Intel Core i7-1185G7, 8 logical CPUs, 31.7 GiB RAM), and the percentiles included PIN setup:

| Profile | Requests | Requests/sec | p50 | p95 | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 users, 55 seconds | 66 | 1.53 | 1000 ms | 15000 ms | 6/66 (9.09%) |
| 4 users, 70 seconds | 57 | 0.90 | 650 ms | 15000 ms | 3/57 (5.26%) |

The failures were 15-second client timeouts on PIN setup requests. Those numbers say nothing about the Gunicorn deployment and are kept only for the record.

## National capacity model

Nigeria has about 176,846 polling units and over 93 million registered voters. Large citizen observer groups deploy thousands of observers: Yiaga Africa's 2023 Watching The Vote used 3,030 observers at 1,515 sampled polling units. The table turns the Gunicorn measurement above into the servers needed for 1,000, 10,000 and 50,000 observers.

**Measured inputs (from the runs above).**
- One worker with a CPU to itself (4 threads) served about 25 requests a second with p95 under 400 ms (75.5 requests a second on three workers). The plan uses **20 requests a second per worker** to leave headroom.
- One worker handles about **6.6 returning sign-ins a second** and 5.3 first sign-ins a second.

**Assumptions (not measured).**
- Each observer makes about 30 API calls on polling day: sign-in, six checklist stages, three photo reports (about six calls each with photo chunks) and a few messages.
- The busiest minute carries 10 times the average rate over a 12-hour day. Observer peak = 30 × N × 10 ÷ 43,200 = **N ÷ 144 requests a second**.
- Citizen reports and rumour checks can match the observer peak during a viral rumour, so the plan **doubles** the peak. Rumour checks have not been load-tested separately.
- First sign-in (choosing a PIN) happens at training, before polling day. On the day, every observer signs in within 30 minutes of opening, with the busiest minute at three times the average: **N ÷ 600 sign-ins a second**. Opening sign-ins come before the reporting peak, so the servers are sized for the larger of the two, not their sum.
- About 50 KB of database rows per observer (reports, checklist answers, triage, audit events, indexes) and 1.5 MB of photos.

| | 1,000 observers | 10,000 observers | 50,000 observers |
|---|---:|---:|---:|
| Peak requests a second (observers + citizen surge) | 14 | 139 | 694 |
| Workers for the reporting peak (÷ 20) | 1, run **2** for redundancy | **7** | **35** |
| Opening sign-ins a second | 1.7 | 17 | 83 |
| Workers for opening sign-ins (÷ 6.6) | 1 | 3 | 13 |
| Database connections (workers × 4 threads) | 8 | 28 | 140, needs connection pooling |
| Database size after polling day | about 50 MB | about 0.5 GB | about 2.5 GB |
| Photo storage | 1.5 GB | 15 GB | 75 GB |
| Database server | 1 burstable vCPU | 2 vCPU general purpose | 8 vCPU general purpose with PgBouncer |

**What could break first.**
1. **The audit lock.** Each organisation's audit chain is written under one lock, so report creation within one organisation runs one at a time. At 50,000 observers in one organisation that is about 115 new records a second through one lock, (about a third of the observer peak), which has not been measured. A national network can run one organisation per state or zone, each with its own chain and lock; the system already separates organisations. **Measure the lock before claiming more than 10,000 observers in a single organisation.**
2. **Shared mobile addresses.** Sign-in limits are per client address (180 sign-ins in 10 minutes). Many observers behind one carrier address could be asked to wait. Raise the limit for known carrier ranges or do sign-ins at training.
3. **Photo uploads on weak networks.** Uploads resume and retry safely, but the outbox will hold reports for longer on a congested network. The server does not need to be bigger for that.

## Cost per election day by size

Compute is sized from the table above. Every replica has 1 vCPU and 2 GiB of memory. Besides the backend workers, the web client and gateway get one replica for every four workers (at least two), and there is one media worker (two at 50,000).

| | 1,000 | 10,000 | 50,000 |
|---|---:|---:|---:|
| Total vCPUs | 5 | 10 | 46 |
| **Azure Container Apps**, 24 hours of compute | $13 | $26 | $119 |
| **Hetzner dedicated-vCPU servers** (CCX23, 4 vCPU), 24 hours | 2 servers, $7 | 4 servers, $14 | 14 servers, $47 |

- **Azure formula:** vCPUs × 86,400 seconds × ($0.000024 per vCPU-second + 2 × $0.000003 per GiB-second) = about $2.59 per vCPU a day. These are the published pay-as-you-go consumption rates at the time of writing; the 2026 page did not show rates when checked, so confirm in the [Azure pricing calculator](https://azure.microsoft.com/pricing/details/container-apps/). The monthly free grant (180,000 vCPU-seconds and 360,000 GiB-seconds, [Microsoft billing guide](https://learn.microsoft.com/en-us/azure/container-apps/billing)) covers about two vCPU-days and is not subtracted.
- **Hetzner formula:** servers × $102.99 a month ÷ 730 hours × 24. The CCX23 price is the US price after the June 2026 increase, as reported by [WZ-IT](https://wz-it.com/en/blog/hetzner-price-increase-june-2026-cpx-ccx-alternatives/); confirm on hetzner.com. One server of each set runs PostgreSQL. A self-hosted setup needs someone to run backups and updates, which a managed service does for you.
- Database, storage and traffic are extra. At 1,000 observers they are the $4.32 of retained storage and database in the Azure table below. At 50,000 observers, an 8 vCPU managed database and 75 GB of photos for 30 days add to the Azure figure; price them in the calculator for the chosen region.
- Either way, a national observer network's compute bill for election day is in the tens to low hundreds of dollars, because servers only need to run at this size for polling day and the days around it.

## Azure budget per election day and per 1,000 observers

Assume 1,000 observers, one sign-in per observer and three incident reports with one 0.5 MB photo each. That gives 3,000 reports and roughly 1.5 GB of incoming media. Budget 3 GB of retained photo and staging data for 30 days, and 5 GB of outbound traffic including reviews. One sign-in and three photo reports take roughly 19 API calls per observer when each photo needs two chunks, or 19,000 calls across the day. A 10× peak over a 12-hour reporting window is about 4.4 requests/second. Actual sign-ins may bunch more sharply at opening.

| Meter | Assumption | Estimated USD |
| --- | --- | ---: |
| Linux web and API compute | Two B1 plans, $13.14 each per 730-hour month, provisioned for 24 hours | 0.86 |
| PostgreSQL compute | One Flexible Server B1ms at $12.41 per 730-hour month, running for 24 hours | 0.41 |
| PostgreSQL storage | 32 GiB at $0.115/GiB-month, retained for 30 days | 3.68 |
| Private Blob storage and operations | 3 GB for 30 days at a planning rate of $0.025/GB-month, plus an assumed $0.15 for operations | 0.23 |
| Internet egress | 5 GB within an unspent account-level 100 GB monthly allowance | 0.00 |
| **Total** | **One day of compute, 30 days of retained data** | **5.18** |

This is a USD planning estimate based on public pay-as-you-go prices and stated allowances. It was priced on App Service plans and a Flexible Server; the deployment templates in `deploy/azure/` target Azure Container Apps, so the compute lines would need to be repriced. If both compute tiers run for the entire month, the same storage and traffic assumptions bring the estimate to about $42.60. Taxes, SMS gateway charges, premium monitoring, high availability, and staff labour are excluded. Confirm regional availability, account rates and deployment sizing after Azure access arrives. Rerun the same synthetic flow on Azure and re-measure throughput, latency, errors, startup bursts and billing meters.

[App Service Linux pricing](https://azure.microsoft.com/en-us/pricing/details/app-service/linux/) · [PostgreSQL Flexible Server pricing](https://azure.microsoft.com/en-us/pricing/details/postgresql/flexible-server/) · [Blob storage pricing](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) · [Bandwidth pricing](https://azure.microsoft.com/en-us/pricing/details/bandwidth/)
