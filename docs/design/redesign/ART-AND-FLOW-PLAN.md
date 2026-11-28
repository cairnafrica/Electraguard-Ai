# ElectraGuard: art, icons and flow plan

Status: DRAFT for the owner's approval · 27 November 2026

## 1. Problems found (checked in the code, not guessed)

| # | Problem | Cause | Fix |
|---|---|---|---|
| 1 | Inside the observer app there is no way back to the website. | The logo in the app bar is not a link, and the menu has no "Website" item. | Logo opens the website home. Menu gets "ElectraGuard website". Check the staff console and citizen pages for the same gap. |
| 2 | Language: after switching to Hausa in the app and going back, the website shows English with some Hausa (footer). | Reproduced. The browser shows its saved copy of the page, which was built in English. The new choice is stored, but the saved copy is not rebuilt. | When the language changes, or a saved page is shown again, rebuild the page in the chosen language. Add a browser test for this exact path. |
| 3 | Onboarding sometimes appears, sometimes not. | By design it shows once per device and per web address. During today's test the phone used two addresses (192.168.0.200, then localhost), and each remembers separately. Citizens reporting from the website never see it. | Keep "once per device", but: skip the language screen when the website language is already set; add "See the introduction again" in Settings; give citizens one short intro screen before their first report; make the welcome screens match the new art. |

## 2. Art direction: documentary illustration

Researched references (all loaded): GOV.UK Design System and Notify, Ushahidi, e-Estonia, Linear, Raycast, Mercury, Stripe, Apple iOS 18, Plaid, Wise, Dataphyte, The Pudding, Duolingo's character system (Rive), Blush, Open Peeps.

What we take:
- Linear: numbered figures with captions, UI shown in true states.
- Apple and Plaid: one real phone state per picture, one callout, real messages with times.
- Stripe: an outcome panel beside the form (our "AI suggests, a person decides").
- Duolingo, Blush, Open Peeps: a fixed cast built from one rig, so faces stay the same in every scene.
- Dataphyte and GOV.UK Notify: real evidence, a date and a source under every number.

The look:
- **People with faces.** A fixed cast of seven fictional Nigerians in semi-realistic 3/4 view: natural proportions, real skin tones, hair, hands and clothing (kaftan and cap, buba and iro, ankara, hijab, office wear). Calm, competent expressions. No cartoon, no stock smiles.
- **Places and systems.** Precise isometric scenes with real objects: BVAS, sealed ballot box, EC8A on the wall, a feature phone running USSD, a mast, the situation-room desk.
- **Phones.** Real app screens built in code inside a phone frame, tilted with light 3D. They are readable, they switch with the five languages, and they weigh almost nothing.
- **Colour.** Paper, ink and one gold accent, as now. Colour only for status. No gradients, glass or glow.

The cast: woman observer (30s), young man observer, grandmother voter with a walking stick, man voter in a wheelchair, student with a basic phone, presiding officer, situation-room reviewer (the coordinator reuses this rig in other clothes).

How it is made: each person is built once as a 3D model (Blender is connected here) with a stylised, non-photographic finish, then posed per scene and exported as small images (about 30 to 60 KB each). Callouts and phones sit on top in code. No live 3D in the browser, no AI-generated faces (they drift between scenes). The home page art stays under 400 KB, loads lazily, and motion is off for people who turn it off.

Risk: making believable faces is the hardest part. So the first step is one character in one scene, shown to the owner before the rest are made.

## 3. "How a report travels": six detailed panels

One synthetic report is followed end to end, with the same codes in every panel.
1. **At the polling unit.** The observer beside the queue and the BVAS. Phone: category "Queues", polling unit KN-04-07-012, 08:42.
2. **No signal.** The mast greyed out. Phone: "Saved on this phone. 2 reports will send when the network returns."
3. **A voter with a basic phone.** The grandmother or the student. Screen: the USSD menu, then "Receipt EG-7K3Q-92KD. Keep this code", in Hausa or Pidgin.
4. **Privacy.** The report text with a name and number turning into tokens.
5. **Situation room.** The reviewer at a desk. Screen: "Suggested: Queues, confidence high. Accept / Correct / Ask the observer". Caption: "AI suggests, a person decides."
6. **Public page.** A citizen reads "Queues: 8 reviewed reports, Kano" and "Numbers below 5 are hidden", and checks "EG-7K3Q-92KD: reviewed".

## 4. Icons

- One family for the whole product: Phosphor (MIT). Regular weight for interface icons, Fill for the selected state.
- Ten custom pictograms for the report categories on the same grid, each with its text label: late materials (sealed box and clock), queues, equipment failure (BVAS with a slash), intimidation or violence, access barrier (step and wheelchair), lack of information (blank notice board), misinformation (speech bubble, broken link), vote buying (ballot passing a banknote), good practice (box with a stamp), not sure (dashed question mark).
- Replaces today's three separate sets (57 interface icons and two pictogram sets that do not match).

## 5. Rules

1. Every picture states one fact from the text, with a numbered callout. No caption, no picture.
2. No placeholder bars. Phones show real codes, times, polling units and counts, labelled as synthetic.
3. A fixed, named cast. No per-scene generated faces.
4. Real Nigerian election objects, not laptops, globes and glowing networks.
5. Motion acts out a step or does not exist. Every screen is tested at 360 px on a slow connection.

## 6. Order of work

1. Fix the three problems in section 1, with tests, and check them on the phone.
2. Build one character and panel 1 of "How a report travels". Show the owner.
3. After approval: the rest of the cast, the six panels, the hero and the empty states.
4. Icons and category pictograms.
5. Welcome and onboarding screens in the new art.
6. Design review, full browser tests, phone test, then merge before the 13 December deadline.
