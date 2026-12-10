# Data Protection Impact Assessment: ElectraGuard AI

**Team:** Cairn · **Date:** 9 December 2026 · **Status:** prototype, synthetic data only

> **In plain words:** this document asks what personal data ElectraGuard would hold if an observer organisation used it, why, what could go wrong for observers and citizens, and what the system does about it. It follows the shape of a data protection impact assessment under the Nigeria Data Protection Act 2023 (NDPA). **No formal legal review has been done, and this is not a statement of legal compliance.** The prototype has only ever held synthetic data.

## 1. Why an assessment is needed

A real deployment would process reports about elections, which can reveal political opinions, and free text that may name people or describe violence. Observers and citizens who report problems can face retaliation. Processing like this is likely to carry high risk to people, which is when the NDPA expects an impact assessment before processing starts.

## 2. Who is responsible

ElectraGuard is software. In a deployment, the **observer organisation** that runs it is the data controller and decides the lawful basis, the retention period and who gets staff accounts. The hosting provider would be a data processor. Team Cairn holds no deployment data.

## 3. Purposes

1. Receive structured reports from accredited observers on polling day.
2. Receive anonymous incident reports and rumour questions from citizens by web, SMS and USSD.
3. Help staff sort, review and answer those reports.
4. Publish aggregated, delayed totals for the public.

The data is not used for anything else: no profiling, no advertising, no political targeting, and no model training on live reports without a separate decision by the controller.

## 4. Data inventory

| Record | Personal data in it | Who can see it | How long it is kept |
|---|---|---|---|
| Staff account (`accounts.User`, `StaffCredential`) | Work email, role, password hash, encrypted TOTP secret | Admins of the same organisation | Until offboarded; offboarding ends every session and keeps past actions attributable |
| Observer code (`accounts.ObserverCode`) | No name, email or phone. A random code and a PIN hash | Coordinators of the same organisation | Until revoked |
| Report and evidence (`reports.Report`, `Evidence`) | Free text that may name people; checklist answers; polling unit. **No reporter position**: "near me" uses the phone's position on the phone only and sends nothing | Staff see automatically redacted text. Only the assigned reviewer can open the original, with a written reason, audited | Organisation retention period, 30 to 730 days, deleted by `purge_retention` |
| Photos and audio (`reports.MediaItem`) | Faces and scenes. Metadata is removed on upload; faces can be blurred. Before removal, two coarse answers are kept for the reviewer: how far the photo's own position was from the polling unit (within 1 km, 1 to 5 km, more than 5 km, or none) and whether its date is the report's day. The position itself is never sent from the phone or stored | Assigned reviewer, through an audited, organisation-scoped download | Deleted with the report |
| Citizen receipt and replies (`reports.CitizenReply`) | Receipt code and messages; no name or contact details asked | The citizen holding the receipt, and the assigned reviewer | Deleted with the report or when the citizen withdraws it |
| Phone reporter (`phone_channels.PhoneReporter`, `PhoneLanguage`) | The sender's number, **stored only as a keyed hash**, plus a language choice | Not shown to staff | Not yet covered by the retention purge (see section 8) |
| Rumour questions (`rumours.Claim`, `PublicCheckRequest`) | Question text, redacted before staff see it; rate-limit counters | Coordinators | Not yet covered by the retention purge |
| Security records (`security.Alert`, `SeenNetwork`, `accounts.AuthThrottle`) | Staff ID and a keyed hash of the network range (IPv4 /24, IPv6 /64), not the raw address | Admins | Not yet covered by the retention purge |
| Audit record (`staff.AuditEvent`) | Staff ID, action, case reference and the reason given for opening an original. No report text | Admins and auditors | Kept to protect integrity; events for purged reports stay verifiable |
| Public snapshots (`publicdata.Snapshot`) | None: totals by state, type and hour, counts below 5 hidden, published at least 60 minutes after the reports | Everyone | Kept as published record |

## 5. Lawful basis options for a controller

The controller chooses and documents the basis. The likely options under section 25 of the NDPA are:

- **Legitimate interests** of an accredited observer group in monitoring an election, balanced against the risks in section 7. The minimisation in section 6 is what makes the balance workable.
- **Public interest**, where the controller has a recognised public mandate.
- **Consent** for citizen reports, given through the "What this app keeps" notice shown before first use and the public privacy notice at `/privacy`.

Because reports can reveal political opinions, the controller should also check the conditions for sensitive personal data in section 30 of the NDPA.

## 6. Necessity and proportionality

| Principle | What ElectraGuard does |
|---|---|
| Collect only what is needed | Observers and citizens are never asked for a name, email or phone number. Reports name a polling unit, not a position. Phone numbers become keyed hashes on arrival |
| Purpose limitation | No feature uses report data for anything outside section 3 |
| Accuracy | Reviewers correct the suggested category and urgency; every change is audited |
| Storage limitation | Retention period per organisation, purge command, citizen withdrawal |
| Integrity and confidentiality | Redaction, role and organisation scoping, TOTP for staff, encrypted backups, hash-chained audit record. See [`SECURITY_ASSESSMENT.md`](SECURITY_ASSESSMENT.md) |
| Rights of data subjects | A citizen can see the status of their report and withdraw it with the receipt code. Because the system does not know who a reporter is, other requests depend on the reporter holding the receipt |

## 7. Risks to people and safeguards

| Risk | Who | Likelihood before safeguards | Safeguards | Residual |
|---|---|---|---|---|
| An observer is identified and targeted | Observers | Medium | No personal identifiers stored; random code and PIN; no reporter position sent or stored; unsent reports stay on the phone in the browser's storage until sent | Low. A report's content can still point to the writer in a small place |
| A citizen is identified from public data | Citizens | Medium | Totals only, by state, type and hour; counts below 5 hidden; 60-minute delay | Low to medium in very small areas |
| A person named in a report is exposed or accused | Bystanders, officials | High | Automatic redaction (recall 96.3%, precision 99.8% on 308 items, [`docs/eval/redaction.md`](../eval/redaction.md)); staff see redacted text; nothing from report text is published | Medium: about 4 in 100 personal details are missed by the redactor |
| Staff misuse access to originals | Reporters | Low | Assigned reviewer only, written reason, 30 an hour, audited, security alerts | Low |
| A breach exposes the database | Everyone | Low | Keyed hashes for phone numbers, encrypted TOTP secrets, PBKDF2 hashes, private media store, encrypted backups | Medium: report text is stored in readable form in the database |
| Wrong AI suggestion delays help | Voters near an incident | Medium | Urgency is a suggestion, never an action; low-confidence items abstain; danger words raise urgency | Low to medium |
| Rumour answer is wrong or partisan | Public | Low | Public answers come only from text approved by two coordinators; otherwise the checker abstains | Low |

## 8. Gaps a controller must close before going live

1. Extend the retention purge to phone reporter hashes, rumour questions and security records. Today it deletes reports, evidence and what depends on them.
2. Schedule `purge_retention` on the server.
3. Choose and record the lawful basis, and appoint a Data Protection Officer if the NDPA requires one for the controller.
4. Sign a data processing agreement with the hosting provider and keep the data in a region the controller approves.
5. Have the privacy notice and this assessment reviewed by a lawyer and, where required, filed with the Nigeria Data Protection Commission.
6. Have native speakers review the redaction name list and cues for Hausa, Yoruba and Igbo.

## 9. Conclusion

With the safeguards above, the remaining risk to observers and citizens is low to medium. The main remaining risks are personal details the redactor misses and report text held in readable form in the database. A controller should close the gaps in section 8 and obtain a legal review before processing real reports.
