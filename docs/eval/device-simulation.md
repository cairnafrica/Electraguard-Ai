# Simulated phones on slow networks

**Run on 16 December 2026** against the real servers: Django, PostgreSQL and Next, with demonstration data and no mocks. The test is [`frontend/e2e/observer-real/18-devices.spec.ts`](../../frontend/e2e/observer-real/18-devices.spec.ts).

## What this is, and what it is not

This is a **simulation**:
- Chromium shows each phone's screen size, pixel density, touch input and browser identity.
- Chrome's own network and CPU throttling slow everything down.
- A script plays one user per phone.

It is **not** Safari on a real iPhone, **not** a physical Android phone and **not** a person. Timings count waiting for the app and the network. They do not count the time a person takes to read or type, because the script types at once. The team's own tests with people are in the next section.

## The journeys

Each phone runs four journeys:

1. **Observer:** sign in with a new code and setup PIN, set a personal PIN, fill the seven-step report and send it, then get a receipt code.
2. **Citizen, no account:** send a report from the website, open the receipt, then follow it to `/status`. The status page finds it with the secret kept on that phone.
3. **Rumour check:** type "Voting has been moved to Saturday in Kano" on `/check` and get the approved answer.
4. **Basic phone:** send a full USSD report on the on-screen phone at `/phone`, through seven menu screens, and get a receipt code.

After each journey, the page was checked two ways:
- with axe (WCAG 2.1 A and AA rules);
- for any sideways scrolling.

## Results

All 5 runs passed. Every page checked had **0 axe violations and no sideways scroll.**

| Phone (emulated) | Screen (CSS px) | Network | CPU | Observer sign-in | Observer report to receipt | Citizen report to receipt | Receipt status | Rumour check | USSD report |
|---|---|---|---|---|---|---|---|---|---|
| iPhone SE | 320 × 568 | Fast 3G | 4× slower | 8.2 s | 5.5 s | 4.3 s | 2.5 s | 1.9 s | 9.9 s |
| iPhone 15 | 393 × 659 | Fast 3G | 4× slower | 8.1 s | 5.0 s | 4.4 s | 2.5 s | 1.8 s | 10.0 s |
| Pixel 7 | 412 × 839 | Fast 3G | 4× slower | 8.1 s | 5.3 s | 4.2 s | 2.5 s | 1.8 s | 10.0 s |
| Galaxy A55 | 480 × 1040 | Fast 3G | 4× slower | 8.1 s | 5.0 s | 4.2 s | 2.5 s | 1.8 s | 10.0 s |
| Galaxy A55 | 480 × 1040 | **Slow 3G** | **6× slower** | 26.3 s | 13.0 s | 11.1 s | 7.1 s | 5.2 s | 27.7 s |

The network profiles are Chrome DevTools' own:

| Profile | Latency | Download | Upload |
|---|---|---|---|
| Fast 3G | 563 ms | 1.44 Mbps | 675 kbps |
| Slow 3G | 2 s | 400 kbps | 400 kbps |

The USSD journey is the slowest because it makes eight round trips to the server, one per menu screen.

The worst case was the Slow 3G run on a CPU six times slower. Even there, an observer report reached its receipt in 13 seconds and a citizen report in 11 seconds. These runs sent no photos; the photo upload, including a killed upload that resumes, is tested in files 01 and 04.

## Tests with people (run by the team)

The team ran two tests with people, using the kits in [`docs/field-kits/`](../field-kits/):
- a usability test;
- a TalkBack check on Android.

The team reports both went well. Detailed figures from those sessions are not in this repository.

## Not covered

- **Safari's own engine (WebKit).** It was not installed on the test machine. The iPhone rows check layout, touch and slow networks, not Safari's own behaviour.
- **Physical devices.** No physical phone was used in this run.
- **2G or EDGE networks.**
- **Photos on the slow profiles.**

## Run it

From `frontend/`, with the servers running:

```bash
EG_BASE=http://localhost:3000 EG_DEVICE_OUT=devices.jsonl npx playwright test -c e2e/observer-real 18-devices
```

The test writes each run's timings as one JSON line to the file named in `EG_DEVICE_OUT`.
