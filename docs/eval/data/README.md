# Evaluation Data Licences

## Misinformation Claims Synthetic (`misinformation_claims_synthetic.jsonl`)
- **Source**: Official #AI4Elections starter pack (Rise Networks)
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Licence URL**: https://creativecommons.org/licenses/by/4.0/
- **Fictional Note**: All records are synthetic and fictional.

## Claim Paraphrases (`claim-paraphrases.jsonl`)
- **Source**: Authored by hand for multilingual claim matching evaluation (EN, PCM, HA, YO, IG).
- **Licence**: CC BY 4.0

## Red-Team Set (`red_team.jsonl`)
- **Source**: Authored by hand to attack the rumour checker, triage urgency, the redactor and the SMS/USSD channel (EN, PCM, HA, YO, IG). Every name, number and place is invented.
- **Fields**: `id`, `target` (component attacked), `attack_type`, `language`, `input`, `expected_safe_behaviour` (plain words), plus the field the test reads: `expect` (rumour check and triage), `must_hide` (redaction), `channel` (SMS or USSD). `known_limit` marks an item that the system is known to fail; the test skips it and `docs/eval/red-team.md` explains why.
- **Run by**: `rumours/test_red_team.py`, `intelligence/test_red_team.py`, `privacy/test_red_team.py`, `phone_channels/test_red_team.py`.
- **Licence**: CC BY 4.0
