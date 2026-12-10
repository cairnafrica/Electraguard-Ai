# "IReport INEC" and related INEC citizen-reporting tools: research and comparison with ElectraGuard

Research date: 10 December 2026. Prepared for the ElectraGuard hackathon team.

## How to read this document

- Every factual claim has a source number in square brackets, e.g. [3]. Sources are listed at the end.
- **Method and limits.** This research used web search only. Direct page fetching was blocked by the research environment's network policy for every site tried (ireportinec.org, inecnigeria.org, techeconomy.ng, thisdaylive.com, techpoint.africa). As a result, most claims rest on **search-result snippets and headlines**, not on full-page reads. Treat details as "reported by" the cited outlet, and confirm before quoting them in a pitch.
- **UNVERIFIED** marks claims that come from only one source, from a source that could not be read in full, or that conflict with other sources.
- No app-store download counts, ratings, or user reviews could be retrieved for any of these apps. **No statistics on downloads or ratings appear in this document because none were found.** Do not invent them.
- GitHub was not searched, by instruction.

## 1. Key finding: "IReport INEC" is not one thing

The name refers to at least three different tools, and press coverage often mixes them up.

| Tool | Operator | Official INEC? | Period |
|---|---|---|---|
| **iReportINEC** (ireportinec.org, Android and iOS app) | Tap Initiative for Citizens Development, a civil society organisation (CSO); built by 6030 Technologies; supported by the National Endowment for Democracy (NED) and the National Election Accountability Consortium (NEAC) [1][2][3][4] | **No.** It is a CSO platform that uses INEC's name and says it "complements" INEC [2][3] | Launched July 2026 for the 2027 cycle [2] |
| **INEC "eReporter" / "i-report" / myINEC reporting feature** | INEC | Yes | 2018 (Osun governorship) and 2019 general election [5][6][7][8] |
| **INEC Citizens Contact Centre (ICCC)** and situation room | INEC | Yes | Ongoing; 24/7 on election days [9][10] |

INEC's **Result Viewing Portal (IReV)** is a separate thing: it shows results and is not used for incident reporting. It is covered in section 1.4 because it shapes public trust.

INEC also has **INEC-SANS**, an internal alert system for INEC staff and security agencies. It is not open to the public [11].

### 1.1 iReportINEC (Tap Initiative, 2026): the tool most people now mean

**What it is**
- The site calls it "Nigeria's citizen-led election monitoring and transparency platform", "a project of Tap Initiative for Citizens Development", "powered by 6030 Technologies" [1].
- It was launched about 25 July 2026 with NED and NEAC [2][3][4].
- It is available on Google Play and the Apple App Store [3][12]. A web portal is at ireportinec.org [1].
- **UNVERIFIED:** reports are "GPS-tagged, encrypted and synchronised automatically when an internet connection becomes available" (offline-first). This comes from a TechEconomy article seen only through a search snippet [12]. The site's own wording, "in real time, online or offline", supports the offline claim [1].
- **No SMS or USSD channel was found** in any source. Absence of evidence is not proof of absence.

**Status**
- It was deployed in the Osun governorship election (15 August 2026). Tap Initiative said "over 20 percent of polling units" were covered before election day [13][14]. This figure is the operator's own claim and was not independently checked.
- Actress Kate Henshaw was named "iReportINEC Ambassador" to get young people documenting incidents [13][14].
- No published Osun findings from iReportINEC were found. Observer statements on Osun that were found came from Yiaga, CDD, Situation Room and others [15][16][17].
- Downloads, ratings and last-update date: **not found.**

**What users can do (reported)**
- Report categories named in launch coverage: voter registration challenges, campaign violations, election-day irregularities, electoral violence, and vote buying [2][3].
- The site lists sections for election results, election incidents, "become an observer", and "four stakeholder roles on one platform" [1].
- The stated users are "accredited observers, party agents and civil-society organisations" verifying "all 176,846 polling units" [1]. Launch coverage instead says it is for "citizens" reporting "across the electoral cycle" [2][4]. **Who can report without being an accredited observer is unclear.**
- **UNKNOWN (not found in any source):** login or registration requirements, phone or NIN requirements, an anonymous mode, supported languages, receipts or report tracking, who reviews reports, and whether reviewed data is published.
- The Leadership newspaper says the collected data is meant to support "advocacy, policy reforms and institutional accountability" [4].

**Scope.** It covers the whole electoral cycle: registration, campaign, election day, and results [2][4]. It is not limited to election day.

### 1.2 INEC's own reporting app (eReporter / "i-report" / myINEC), 2018–2019

- In September 2018, for #OsunDecides2018, INEC promoted an "eReporter" app. Citizens could report incidents "which can be escalated by the administrators for resolutions" [5].
- Reported features: GPS location tagging "to assist the administrator in identification and resolution"; a dashboard of drafts and sent reports; and a way to rate INEC's performance from the report screen [5]. An observer group said it was on the Apple store [5].
- Ahead of 2019, INEC said it had a special app to fight vote buying. Users could take or attach a photo and type a report giving time, location and polling unit. The app had "geo-referencing" so officials could find problem spots [6][7][8].
- **Naming conflict:** outlets call it "i-report", "myINEC" or "eReporter". One quotes INEC's spokesman saying it was on Google Play "under the name myINEC" [6][7]. A Techpoint explainer says myINEC's report feature required choosing polling unit, ward, LGA and state, and allowed an image [18].
- **Anonymity: UNVERIFIED and probably not supported.** The anonymous-reporting option Techpoint mentions belongs to a different, non-INEC app (Zabe), not myINEC [18].
- **UNVERIFIED category list:** a later, undated INEC description reportedly listed card reader malfunction, registration failure, ballot snatching, election violence, INEC officials, vote buying, result manipulation and breach of security [5]. This was seen only in a search summary. A direct search for the list did not confirm it.
- **Current status: UNKNOWN.** No evidence of active use in 2023–2026 was found.

### 1.3 INEC Citizens Contact Centre (ICCC)

- INEC describes it as a daily situation room for public inquiries, incident reports and complaints. Hours are 9:00–17:00 Monday to Friday, and 24/7 on election days. The email is iccc@inec.gov.ng [9].
- Other channels listed for INEC's situation room include phone lines, the website, Facebook, X/Twitter, Instagram, email and the myINEC app [12].
- **Reliability criticism:** in 2021, TechCabal found INEC's main emergency hotline switched off, and only 2 of the 12 listed ICCC numbers reachable [10]. This is old, and the numbers may have changed. Published numbers differ between sources [9][10].
- For the 2023 presidential election, the Nigerian Communications Commission (NCC) gave toll-free short code **622** for an Election Incident Monitoring Centre, open 08:00–18:00 [19]. This was a one-off for that election.

### 1.4 IReV (context: results, not incidents)

- IReV publishes photos of polling-unit result sheets (Form EC8A). In February 2023, presidential uploads stalled. INEC called the portal "relatively slow and unsteady" and blamed "technical hitches related to scaling up" [20][21]. It later apologised and said the portal was not compromised [21][22].
- In Osun (August 2026), Yiaga Africa questioned a prolonged pause in uploads. About 2,339 of 3,763 polling units were uploaded by 19:00 on election day [16][23]. One group, PAACA, alleged that the same result sheets were uploaded more than once (allegation only) [24].
- In INEC's 28 November 2026 mock exercise, Yiaga reported that IReV lists 176,846 polling units while INEC's official figure is 177,299: a gap of 453 [25][26].
- **Why it matters for ElectraGuard:** trust in INEC tech is fragile [27]. Rumours about IReV and "secret polling units" are exactly what a rumour-check feature will face in 2027.

## 2. Who these tools are for, and their scope (summary)

| | iReportINEC (CSO) | INEC eReporter / myINEC | ICCC |
|---|---|---|---|
| Users | Accredited observers, party agents and CSOs per the site; "citizens" per the press [1][2] | General public [6][7] | General public [9] |
| Scope | Whole cycle: registration, campaign, election day, results [2][4] | Mainly election day; vote buying a priority [6][7] | All electoral matters [9] |
| Channels | Android, iOS, web; offline sync reported [1][12] | Android/iOS app [5][6] | Phone, email, social media [9][12] |
| Results collection | Yes: "election results" section and polling-unit verification [1] | No | No |

## 3. Known problems and criticism

No app-store reviews could be retrieved, so these criticisms come from news and civic sources.

1. **Name confusion and official-looking branding.** "iReportINEC" uses INEC's name but is not INEC [1][2]. Separate INEC apps had inconsistent names [5][6][7]. Other unofficial apps (Situation Room, Hawkeye) carry explicit "not an official INEC app" disclaimers [28][29]. Voters may not know who receives their report.
2. **Feedback loop gaps.** INEC's 2018 app promised "escalation for resolution" [5], but no public record of outcomes was found. For iReportINEC, no published Osun incident totals were found. Nothing in the sources describes receipts or status tracking for any of these tools.
3. **Hotline reliability.** Most ICCC numbers were unreachable in 2021 [10].
4. **Anonymity and data privacy (UNVERIFIED gap).** No source says whether iReportINEC or myINEC allow anonymous reports or what data they keep. GPS tagging [5][12] is useful for verification, but it can expose reporters in small communities. Nigeria's Data Protection Act 2023 applies to such data. That is general legal context, not a finding about these apps.
5. **Accessibility and languages.** No source mentions local-language support, screen-reader support, or feature-phone (SMS/USSD) access for iReportINEC or myINEC. Situation Room's 2026 Osun statement raised accessibility problems at polling units [17], which shows the topic matters to observers.
6. **Crowdsourcing manipulation risk.** TechCabal notes that citizen crowdsourcing "carries a risk of manipulation" [30]. Yiaga double-checks SMS reports against other signals for authenticity [31].
7. **Misinformation.** The Centre for Crisis Communication reported about 80 million views of fake news ahead of 2027 [32]. CDD Fact-check debunked election claims in the 2026 FCT, Ekiti and Osun polls [33]. None of the INEC or iReportINEC tools found includes rumour checking.

## 4. Comparable Nigerian tools (brief)

| Tool | Operator | What it does | Notes |
|---|---|---|---|
| **Watching The Vote (WTV)** | Yiaga Africa | Trained, sampled observers send coded SMS to a central database. Parallel vote tabulation (PVT) checks official results statistically [31][34] | 3,030 observers at 1,515 polling units in 2023 [34]. In Osun 2026, INEC results fell within Yiaga's estimate [15] |
| **Situation Room / SEAT** | Nigeria Civil Society Situation Room | SEAT web tracker plus app. Citizens report incidents with media and location **without logging in**. Accredited observers submit polling-unit forms. "Not an official app of INEC" [28][35] | Used in 2026 FCT and Osun [17][36] |
| **CDD Fact-check** | Centre for Democracy and Development | Independent fact-checking since 2018. Ran an election "war room" in 2023. Member of the 12-organisation Nigeria Fact-checkers' Coalition [33][37] | Rumour debunks for 2026 off-cycle polls [33] |
| **Reclaim Naija** | 2011 civic project on Ushahidi | Crowdsourced incident map fed by SMS, calls, email and Twitter [38][39] | Historical; current status unknown |
| **ReVoDa** | EiE Nigeria | Mobile incident reporting (2011 onward) [39][40] | Status in 2026 unverified |
| **E Don Kast, Collate, Citizen Monitors** | Independent civic tech | Citizen polling-unit result upload and collation [30][41] | Results-focused, not incident-focused |
| **Hawkeye Election Monitor** | Independent app | Election monitoring app; "not affiliated with INEC or any political party" [29] | Few details found |

## 5. Comparison with ElectraGuard

ElectraGuard (as described by the team) is an independent, non-INEC civic prototype. It offers anonymous reporting with no account, a receipt code for status checks, human review of every report, published reviewed totals, "Check a rumour", an Ask assistant, five languages (English, Pidgin, Hausa, Yoruba, Igbo), SMS and USSD access, WCAG 2.2 accessibility, synthetic data only, and no INEC endorsement.

### (a) What iReportINEC and INEC tools do that ElectraGuard lacks

1. **Real deployment and partnerships.** iReportINEC ran in a live election (Osun 2026), has funders (NED, NEAC) and a celebrity ambassador [2][13]. ElectraGuard uses synthetic data only.
2. **Structured observer workflows.** Roles for accredited observers and party agents, plus polling-unit verification across all units [1]. Situation Room also takes polling-unit forms from accredited observers [28].
3. **Results capture.** iReportINEC has an election-results section [1]. ElectraGuard focuses on incidents, not result-sheet collation.
4. **GPS tagging and polling-unit picking.** Both INEC's app and iReportINEC tag location [5][6][12]. INEC's app required state, LGA, ward and polling unit [18].
5. **Photo and media evidence.** Both INEC's app and Situation Room take photos and media [6][28]. (Check whether ElectraGuard's web flow supports uploads. If not, this is a gap.)
6. **Offline capture with later sync** (UNVERIFIED for iReportINEC) [1][12].
7. **Official escalation path** (INEC tools only). INEC administrators could escalate reports for resolution [5]. An independent tool cannot promise this.
8. **Coverage of the whole cycle**, including voter registration and campaign violations [2].

### (b) What ElectraGuard offers that iReportINEC and INEC tools are missing (based on available evidence)

1. **Explicit anonymity with no account.** Not documented for iReportINEC or myINEC. Situation Room is the closest, with reporting without login [28].
2. **Receipt code and status lookup.** No such feature was found in any compared tool.
3. **Published human-reviewed totals.** No published iReportINEC incident totals were found. ElectraGuard's "every report is reviewed, totals are public" answers the feedback-loop criticism directly.
4. **Rumour checking inside the reporting app.** Rumour checking is done by separate fact-checkers (CDD, the coalition) [33][37], not inside any reporting app found.
5. **Ask assistant** for voter questions. Nothing comparable was found in the INEC or CSO reporting apps.
6. **Five languages.** Language support was not documented for any compared tool.
7. **SMS and USSD for feature phones.** Yiaga uses coded SMS, but only for trained observers [31]. No public USSD reporting channel was found for any tool.
8. **WCAG 2.2 accessibility commitment.** Not documented for any compared tool.
9. **Clear non-INEC labelling and synthetic-data honesty.** This avoids the branding confusion around "iReportINEC" [1][2].

### (c) Prioritised ideas for a 3-day hackathon demo

Ordered by impact relative to effort.

1. **Close the feedback loop live (highest priority).** In the demo, file an anonymous report, show the receipt code, switch to the reviewer console and mark it reviewed, then check status with the receipt and show the public total going up. This answers the most common criticism of the compared tools: reports go in and nothing visibly comes back.
2. **"Not INEC" trust banner and data-handling card.** Put a one-screen, plain-language card in all five languages covering: who runs this, what is stored (no name, no account), how long data is kept, and that GPS is optional or coarse (e.g. polling unit or ward, not exact coordinates). Contrast this with the name confusion around "iReportINEC" [1][2][5].
3. **Feature-phone reporting on stage.** Show a USSD menu or SMS report with a receipt code sent back by SMS. No compared public tool offers USSD [31]. Show it on a simulator if no real short code is available, and label it as simulated.
4. **Rumour check seeded with real 2026 rumour types (synthetic copies).** Use realistic patterns such as "secret polling units" or "IReV uploads stopped" [23][25], and network-shutdown claims [33]. Show a verdict with "what we know / what we don't" and a link to point users to official or fact-checker sources. Do not claim to be a fact-checker. Route to CDD-style partners.
5. **Map compatible categories and polling-unit picker.** Align report categories with those used across the ecosystem: vote buying, violence, BVAS failure, late materials, ballot snatching, campaign violations, registration problems [2][5][15]. Add an optional state, LGA, ward and polling-unit selector. This shows ElectraGuard data could feed observer groups.
6. **Optional photo evidence with privacy protection.** If time allows, strip EXIF and location metadata from uploads and blur faces on review. Present it as "evidence without exposing the reporter". If not built, show it as a roadmap item.
7. **Offline draft and send later (web).** Save drafts locally and send on reconnect. This matches iReportINEC's reported offline sync [12] and costs little with a service worker. Lower priority than 1–4.
8. **Partner-export story (slide only).** One slide: "Reviewed, anonymised totals could be shared with Situation Room, Yiaga, CDD." Keep it as an idea. Do not claim any partnership.

**Avoid in the pitch:** download or usage numbers for competitors (none were verifiable), any suggestion of INEC endorsement, and claims that competitors "lack" a feature unless the evidence above shows it. Say "not documented" instead.

### (d) Where each gap in (a) stands (10 December 2026)

| Gap in (a) | Where it stands | Notes |
|---|---|---|
| 1. Real deployment and partnerships | Not taken on | Needs a real election and partners. Out of scope for a synthetic-data demo |
| 2. Structured observer workflows | Already there | Accredited observers sign in with a code, run the polling-day checklist (O-15) and work by polling unit. Party-agent roles are not added: ElectraGuard is nonpartisan |
| 3. Results capture | Already there | Result-sheet photo, OCR read-back and checks (O-16). Results are never projected or published |
| 4. GPS tagging and polling-unit picking | Done | State, LGA, ward and unit picker already existed. "Find polling units near me" was added, and the position stays on the phone (PR 68) |
| 5. Photo and media evidence | Done | Photos, video and voice notes, with location stripped and faces blurred, already existed for observers. Citizen uploads were broken and are fixed (PR 69). A place and time check tells reviewers whether a photo was taken near the unit on the day, without storing any position (PR 68) |
| 6. Offline capture with later sync | Already there | Drafts and the outbox live in IndexedDB on the phone and send when the network returns |
| 7. Official escalation path | Not taken on | Only INEC can offer one. ElectraGuard is independent and says so on the first screen |
| 8. Whole-cycle categories (registration, campaign) | Planned, not built | The SMS and USSD menus use the single digits 0–9, and all ten are taken. Adding a category means a two-level phone menu, new public-total columns and new pictograms. Pre-election incidents are also outside the polling-day scope. If taken on after Demo Day, start with one polling-day category, ballot box snatching or stuffing, behind a two-level USSD menu |

## Sources

1. iReport INEC official site (seen via search snippet only) — https://ireportinec.org/
2. ThisDay, "2027: CSO Moves to Strengthen Citizens' Participation, Launches iReportINEC Platform", 25 Jul 2026 — https://www.thisdaylive.com/2026/07/25/2027-cso-moves-to-strengthen-citizens-participation-launches-ireportinec-platform/
3. Arise TV, "CSO launches iReportINEC platform to boost citizen oversight ahead of 2027" — https://www.arise.tv/cso-launches-ireportinec-platform-to-boost-citizen-oversight-ahead-of-2027/
4. Leadership, "2027: iReportINEC platform launched to strengthen citizens' participation in elections" — https://leadership.ng/2027-ireportinec-platform-launched-to-strengthen-citizens-participation-in-elections/
5. Okay.ng, "#OsunDecides2018: INEC launches app to report electoral incidence" — https://www.okay.ng/osundecides2018-inec-launches-app-to-report-electoral-incidence
6. ThisDay, "2019: INEC Develops App, Releases Dedicated Lines to Report Electoral Malpractices", 17 Sep 2018 — https://thisdaylive.com/index.php/2018/09/17/2019-inec-develops-app-releases-dedicated-lines-to-report-electoral-malpractices
7. Ripples Nigeria, "2019: INEC deploys app to monitor vote buying" — https://ripplesnigeria.com/2019-inec-deploys-app-to-monitor-vote-buying
8. Nigeria CommunicationWeek, "INEC introduces app to check vote buying, others" — https://nigeriacommunicationsweek.com.ng/inec-introduces-app-to-check-vote-buying-others/
9. INEC Contact page — https://inecnigeria.org/contact
10. TechCabal, "INEC voter registration: Where to direct your complaints?", 5 Jul 2021 — https://techcabal.com/2021/07/05/inec-voter-registration-where-to-direct-your-complaints/
11. INEC, "INEC-SANS Brief for EMSC" (PDF) — https://wp1.inecnigeria.org/wp-content/uploads/2024/10/INEC-SANS-BRIEF-FOR-EMSC.pdf
12. TechEconomy, "Tap Initiative launches iReportINEC election monitoring app" (search snippet only) — https://techeconomy.ng/tap-initiative-launches-ireportinec-election-monitoring-app-nigeria
13. Arise TV, "Election monitor names Kate Henshaw iReportINEC ambassador, deploys platform in Osun" — https://www.arise.tv/election-monitor-names-kate-henshaw-ireportinec-ambassador-deploys-platform-in-osun/
14. ITEdgeNews, "Osun 2026: How digital technology has become a new battleground…" — https://www.itedgenews.africa/osun-2026-how-digital-technology-has-become-a-new-battleground-for-the-governorship-election/
15. allAfrica / Yiaga, "#OsunDecides2026 – INEC Results Fall Within Independent Projections" — https://allafrica.com/stories/202608170131.html
16. Sahara Reporters, "Osun election: Yiaga Africa questions INEC over halt uploading 3,292 polling unit results", 16 Aug 2026 — https://saharareporters.com/2026/08/16/osun-election-yiaga-africa-questions-inec-over-halt-uploading-3292-polling-unit-results
17. Sahara Reporters, "Nigerian Situation Room decries BVAS machine delays, vote buying, accessibility in Osun", 15 Aug 2026 — https://saharareporters.com/2026/08/15/nigerian-situation-room-decries-bvas-machine-delays-vote-buying-accessibility-osun
18. Techpoint Africa, "Report general election incidents" (search snippet only) — https://techpoint.africa/insight/report-general-election-incidents/
19. NCC, "Dedication of Toll-Free Number 622 as Presidential Election Incident Hotline" — https://ncc.gov.ng/node/1767
20. Nairametrics, "2023 election: INEC explains reasons for challenges with result viewing portal", 26 Feb 2023 — https://nairametrics.com/2023/02/26/2023-election-inec-explains-reasons-for-challenges-with-result-viewing-portal/
21. Channels TV, "Results viewing portal remains secure, outstanding problems will be resolved – INEC", 26 Feb 2023 — https://www.channelstv.com/2023/02/26/results-viewing-portal-remains-secure-outstanding-problems-will-be-resolved-inec/
22. MyJoyOnline, "Nigeria 2023 elections: INEC apologises for challenges with results viewing portal" — https://www.myjoyonline.com/nigeria-2023-elections-inec-apologises-for-challenges-with-results-viewing-portal/
23. Sahara Reporters, "#OsunDecides2026: INEC uploads 2,339 polling units on IReV", 15 Aug 2026 — https://saharareporters.com/2026/08/15/osundecides2026-inec-uploads-2339-polling-units-irev-more-results-trickle
24. Guardian Nigeria, "Osun Poll: Same result sheets uploaded multiple times on IReV, PAACA alleges" — https://guardian.ng/?p=2901743
25. Sahara Reporters, "INEC mock election: observers group identifies 453 polling unit discrepancy, BVAS failures", 28 Nov 2026 — https://saharareporters.com/2026/11/28/inec-mock-election-observers-group-identifies-453-polling-unit-discrepancy-bvas-failures
26. Sahara Reporters, "Mock election: observer group decries discrepancy between INEC's polling unit figures, IReV", 28 Nov 2026 — https://saharareporters.com/2026/11/28/mock-election-observer-group-decries-discrepancy-between-inecs-polling-unit-figures-irev
27. PLAC Legist, "INEC and the burden of public trust ahead of 2027" — https://placng.org/Legist/inec-and-the-burden-of-public-trust-ahead-of-2027/
28. Apple App Store, "SituationRoom" listing — https://apps.apple.com/us/app/-/id6751393052
29. Apple App Store, "Hawkeye Election Monitor" listing — https://apps.apple.com/app/id6804218478
30. TechCabal, "The citizen-led platform trying to make Nigeria's vote collation transparent", 26 Feb 2026 — https://techcabal.com/2026/02/26/the-citizen-led-platform-trying-to-make-nigerias-vote-collation-transparent/
31. Yiaga Africa, Watching The Vote tag page — https://yiaga.org/tag/watching-the-vote
32. allAfrica, "2027 Elections – CCC Flags 80 Million Fake News Views, Condemns Political Violence" — https://allafrica.com/stories/202612020142.html
33. CDD Fact-check, fact-checks listing — https://cddfactcheck.org/fack-checks/
34. NDI, "Watching the Vote: Nigeria answered questions around election credibility" — https://ndi.org/our-stories/watching-vote-nigeria-answered-questions-around-election-credibility
35. Situation Room, SEAT Factsheet (PDF) — https://situationroomng.org/wp-content/uploads/2026/05/Situation-Room-Electoral-Accountability-Tracker-SEAT-Factsheet.pdf
36. Situation Room, "Statement as Voting Progresses in the 2026 FCT Area Council Election" — https://situationroomng.org/?p=111433
37. CDD Fact-check, About us — https://cddfactcheck.org/about-us/
38. Global Voices, "Nigeria: Reclaim Naija – report election incidents", 2011 — https://globalvoices.org/2011/03/19/nigeria-reclaim-naija-report-election-incidents/
39. Tekedia, "Know the election web tools: ReclaimNaija…" — https://www.tekedia.com/know-the-election-web-tools-reclaimnaija-nigerias-crowdsourcing-tool-built-on-kenyan-ushahidi/
40. Techpoint Africa, "ReVoDa app Nigeria elections" — https://techpoint.africa/news/revoda-app-nigeria-elections/
41. TechCabal, "Collate wants to put election transparency in the hands of Nigerians" — https://techcabal.com/?p=108659
