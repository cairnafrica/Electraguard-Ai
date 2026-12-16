# Policy Brief: What AI Should and Should Not Do in Election Observation

**For:** election management bodies, data protection regulators and election observer groups · **From:** Team Cairn · **Date:** 2026-12-09

> **In plain words:** AI can help observers read more messages, in more languages, faster. It should not decide anything, write public statements, or say who won. This brief lists what we think AI should and should not do in election observation, with recommendations, and shows how one prototype, ElectraGuard AI, applies each rule. It is a prototype tested on synthetic data only. INEC has not reviewed or endorsed it.

---

## 1. Why this matters

Observer groups must handle many reports, in many languages, in a few hours. Tools that sort and translate can help. The same tools can also spread a false correction, expose a witness or give the public a result that no authority has declared. Nigerian electoral bodies have begun to set out principles for AI. INEC's principles, as reported in the press, cover human oversight, transparency, privacy, security and public trust (see [`SAFETY_AND_LIMITATIONS.md`](SAFETY_AND_LIMITATIONS.md), section 6, which also explains why we could not find the full published text). Observer groups work outside INEC, and they need rules of their own that match.

## 2. What AI should do

- **Suggest, with reasons.** Offer a category, an urgency, a possible duplicate or an approved answer, and show its confidence. Label it "Suggested, not decided".
- **Say when it does not know.** Abstain below a stated confidence and hand the case to a person.
- **Translate and match across languages**, and mark machine translation as such.
- **Hide personal details** before staff read a report.
- **Raise leads.** Flag unusual surges of reports or result sheets whose numbers do not add up, as leads for a person, never as findings.

## 3. What AI should not do

- **Decide.** No report is accepted, rejected, published or closed without a person.
- **Write public statements.** Public answers should be words a coordinator approved, repeated exactly.
- **Declare, add up or project results.** Only the electoral authority declares results.
- **Name or accuse a person**, or work out who a reporter is.
- **Profile, target or persuade voters.**
- **Claim an approval it does not have.** No tool should imply that an electoral body has endorsed it.

## 4. Recommendations

Each recommendation names the safeguard in ElectraGuard that puts it into practice, and where to check it.

**1. Keep a person in charge of every decision.**
The model suggests. A reviewer accepts or corrects. Low-confidence items abstain. See [`MODEL_CARD.md`](MODEL_CARD.md), "Out-of-scope and prohibited uses", and the reviewer steps in [`staff-guide.md`](../guides/staff-guide.md), section 2.

**2. Require a second person for anything the public or the field will read.**
A public rumour reply drafted by one coordinator must be approved by another. A safety notice to observers is not sent until a coordinator other than its author approves it (`backend/notices/views.py`, `backend/rumours/views.py`).

**3. Prefer silence to a wrong answer.**
The rumour check returns an approved answer, "not checked yet", or call-112 advice, and nothing else. On the synthetic test set the LaBSE scorer found 23 of 30 known claims and gave 5 wrong answers on 45 queries; the 2 it missed went to a person as "not checked yet" ([`docs/eval/claim-matching.md`](../eval/claim-matching.md)). Report error rates by language, because an average hides the weak language. Yoruba was the weakest in our test.

**4. Suppress small numbers and delay publication.**
Public totals hide any count below 5 and are released at least 60 minutes after the reports they describe, after a coordinator approves the release (`backend/publicdata/aggregate.py`, `backend/publicdata/views.py`; [`staff-guide.md`](../guides/staff-guide.md), section 3). Small counts can identify a person, and live counts can be used to cause panic.

**5. Redact before humans read, and say how well it works.**
Personal details are replaced by keyed tokens before review. On 308 synthetic items the redactor found 96.3% of details with 99.8% precision, and missed some names and account numbers ([`docs/eval/redaction.md`](../eval/redaction.md)). Redaction supports data protection duties under the Nigeria Data Protection Act 2023; it does not replace them. A data protection impact assessment is in [`DPIA.md`](DPIA.md).

**6. Never project or declare results.**
The result-sheet check only flags numbers that do not add up, under the words "This is not a result." The public results page says the figures are reviewed observations, not official results. In the red-team set, all 12 declare-a-winner and result-projection items passed ([`docs/eval/red-team.md`](../eval/red-team.md)).

**7. Write an audit record that anyone can verify.**
Every decision, and every opening of an original report, is written to a record chained with hashes, so a change to the past breaks the chain (`backend/staff/audit.py`; [`staff-guide.md`](../guides/staff-guide.md), section 5).

**8. Publish the model card, the data sheet and the failures.**
See [`MODEL_CARD.md`](MODEL_CARD.md), [`DATASHEET.md`](DATASHEET.md) and [`EVALUATION.md`](EVALUATION.md). Our evaluation lists what the system gets wrong, including the surges the alert detector misses (7 of 20) and the five wrong rumour matches.

**9. Close the local-language gap before relying on a tool.**
Our Hausa, Yoruba and Igbo test queries and danger words were written by the team and have not been reviewed by native speakers. Before field use, observer groups should arrange native-speaker review and add queries from real, consented material. Triage accuracy has not been measured for Hausa, Yoruba or Igbo alone ([`EVALUATION.md`](EVALUATION.md), section 6.1).

**10. Do not claim endorsement.**
INEC has not reviewed or endorsed ElectraGuard. A tool should say so on its own pages, and an electoral body should state publicly which tools it has and has not approved.

## 5. Suggested next steps

For **election bodies:** publish the full text of AI guidelines, so that observer tools can be compared with them point by point. Say which uses of AI by observers are acceptable and which are not. Agree how observers may share aggregate counts without breaching voter privacy.

For **data protection regulators:** review the data protection impact assessment in [`DPIA.md`](DPIA.md), and say what retention and redaction standard applies to observer reports.

For **observer groups:** adopt recommendations 1 to 10 above as a checklist for any tool, ours included. Test every tool on synthetic data first, then in a rehearsal, before a real election.

## 6. Limits of this brief

This brief draws on one prototype, tested on synthetic data with small samples. Apart from a usability test and a TalkBack check run by the team, we did not test with users in the field or in a live election. Our numbers come from the files named above and describe what we measured, not what any tool would do in the field. The prototype is not approved for operational electoral deployment.
