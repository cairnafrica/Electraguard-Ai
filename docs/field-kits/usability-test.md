# Usability Test Kit: Time-to-File and Completeness

Track 5 names "report completeness and time-to-file (usability test)" as a success criterion. This kit lets one facilitator run that test with five people in about two hours in total, and record numbers we can publish.

## What you need

- One budget Android phone (the Redmi), charged, with Chrome. Set the phone language to the tester's choice.
- The QA app running with synthetic data (see [field operations](../field-operations.md), Redmi USB steps).
- Printed observer cards with a test code and PIN, one per tester.
- A stopwatch (the phone's clock app on a second phone is fine).
- This sheet printed, or the results table copied into a spreadsheet.

## Who to test with

Five people is enough to find most problems. Aim for:

- at least two who have observed or worked at an election before,
- at least two who will use a language other than English,
- at least one who rarely uses smartphone apps,
- a spread of ages.

Use a code for each person (T1 to T5), never their name.

## Consent (read aloud before starting)

> "We are testing the app, not you. There are no wrong answers. This takes about 20 minutes. We will time how long tasks take and write down what you say, but not your name. You can stop at any time. All the data in the app is made up. Is it okay to continue?"

Write "yes" and the time in the results table. If they say no, thank them and stop.

## The tasks

Read each scenario card aloud, hand over the phone, and start the stopwatch when they touch the screen. Do not help unless they are stuck for 60 seconds; if you help, note it.

**Task 1. Observer incident report (time-to-file).**
> "You are an observer at polling unit 007 in Kano. At 9:40 the voting machine stopped working and people have been waiting for 30 minutes. Nobody is in danger. You saw it yourself. Report it."

- **Start:** they tap to start a new report.
- **Stop:** the receipt or "saved" screen appears.
- **Completeness:** check five facts in the sent report: category (equipment failure), polling unit (007), time (about 9:40), firsthand (yes), danger (no). Score 0 to 5.

**Task 2. Report with no network.**
> "Turn on aeroplane mode. Report that ballot papers have not arrived at your unit. Then turn aeroplane mode off."

- **Pass** if they notice the report is waiting and see it send after the network returns, without help.

**Task 3. Citizen report and status (no account).**
> "You are a voter. You saw someone giving money to voters near the queue. Report it on the website, then find out what happened to your report."

- **Start:** home page. **Stop:** receipt code shown.
- **Pass** for status if they find their report's status using the receipt code.

**Task 4. Rumour check.**
> "Someone sent you this message on WhatsApp: 'INEC has moved the election to next week.' Check if it is true."

- **Pass** if they reach an answer or the "not checked yet" message and can say in their own words what it means.

## After the tasks: ten questions (System Usability Scale)

Ask each question and record 1 (strongly disagree) to 5 (strongly agree). Translate aloud if needed.

1. I think I would like to use this app often.
2. I found the app more complicated than it needed to be.
3. I thought the app was easy to use.
4. I think I would need help from a technical person to use this app.
5. I found the parts of the app worked well together.
6. I thought there was too much that did not make sense.
7. I think most people would learn to use this app very quickly.
8. I found the app very awkward to use.
9. I felt confident using the app.
10. I needed to learn a lot before I could use this app.

**Score:** for odd questions subtract 1 from the answer; for even questions subtract the answer from 5. Add the ten numbers and multiply by 2.5. The result is 0 to 100; 68 is about average, above 80 is good.

Then ask: "What was the hardest part?" and "What one thing would you change?" Write down their words.

## Results table

| Tester | Consent | Language | Task 1 time (s) | Task 1 facts (0–5) | Help? | Task 2 pass | Task 3 time (s) | Status found | Task 4 pass | SUS | Hardest part / change |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | | | | | | | | | | | |
| T2 | | | | | | | | | | | |
| T3 | | | | | | | | | | | |
| T4 | | | | | | | | | | | |
| T5 | | | | | | | | | | | |

## What to report

Send the filled table back. We will publish the median and range of time-to-file, average completeness, pass rates and the mean SUS score in `docs/submission/EVALUATION.md`, with the problems found and what we changed. Five people give a direction, not a statistic, and the write-up will say so.
