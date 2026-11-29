# Problem Statement: ElectraGuard AI

**Challenge:** #AI4Elections Track 5, Election Observation and Citizen Accountability (5A to 5E), with supporting capabilities from Tracks 1 (1A, 1B), 2 (2A, 2C), 3 (3A, 3B) and 4 (4A, 4C).
**Team:** Cairn (lead: Kara Wari Sylva). **Status:** working prototype on synthetic data.

## The problem

On election day, thousands of observers and millions of voters see what happens at Nigeria's 176,846 polling units. Very little of it reaches the people who could act. Networks drop out, chat groups bury reports, and rumours spread faster than facts. The people who report are exposed if their phone is checked. Citizens who report hear nothing back, so they stop reporting.

## Who it hurts

| Who | The pain | What it costs |
|---|---|---|
| **Accredited observers** (5A, 5C) | Patchy 2G, tense places, phones that can be inspected, notes that can be taken | Late or vague reports with no clear place or time; observers put at risk |
| **Citizens** (5A, 5E, 3A, 3B) | Many have basic phones or no data; reports vanish with no acknowledgement | "Nobody listens", so people stop reporting |
| **Reviewers** (5B, 1A) | A flood of duplicate reports in five languages and slang inside a few hours | Time spent sorting duplicates instead of on threats to life |
| **Operations coordinators** (2A, 2C, 1B) | No live picture of where things are going wrong; rumours drown out field facts | Observers sent to the wrong places; slow response to crises and false claims |
| **The public** (5D, 5E, 4C) | Dashboards publish raw allegations that can expose people, or publish nothing | Trust falls either way |

## What ElectraGuard AI does

1. **Report safely, even offline (5A, 5C).** Observers sign in with a code and PIN, never a name. Reports wait on the phone without a network and send themselves later. Basic phones use SMS and USSD (simulated in this prototype until a short code is leased).
2. **Help reviewers, never replace them (5B, 1A, 2A).** Local models suggest a category and urgency with their reasons, say "not sure" when unsure, flag duplicates and surges, and flag result sheets whose numbers do not add up. A person decides every case.
3. **Protect the people in the reports (4A, 4C).** Phone numbers, ID numbers and names are replaced with tokens before any reviewer sees the text. Every staff action is written to a tamper-evident record.
4. **Answer rumours and check in with the field (1A, 2A).** Citizens check a claim on the web or by SMS against answers a second reviewer has approved. Coordinators ask observers in chosen wards short questions, and safety notices need two coordinators.
5. **Close the loop, without exposing anyone (5D, 5E, 4C).** Every reporter gets a receipt code to follow their report. The public sees only reviewed totals by state, an hour late, with numbers under 5 hidden. ElectraGuard never counts votes or names winners.
