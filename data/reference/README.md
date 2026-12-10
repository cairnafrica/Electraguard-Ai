# Polling-unit reference releases

The bundled fixture is synthetic. Its place names and identifiers are for training and testing.

From the repository root, run the migrations, then load the fixture:

```text
python backend/manage.py migrate
python backend/manage.py load_reference_areas
```

For a replacement release, use `python backend/manage.py load_reference_areas --file path/to/areas.json`. Use the same envelope and hierarchy as `synthetic-areas.json`. Set `source` to `official` only for the official starter dataset. Use a new `YYYY-MM-DD.N` version each time the content changes.

The API serves the latest version by date and numeric revision. An identical import is safe to repeat. Historical releases stay in PostgreSQL, and unit identifiers from those releases remain available for validation.

## Positions

A ward may list `positions`: one `[latitude, longitude]` pair for each unit, in the same order as `units`. They let the phone suggest polling units near the person (the position stays on the phone) and tell a reviewer whether a photo was taken near the unit the report names. `official-synthetic-areas.json` carries synthetic positions placed around each state capital. They are for training and the demo only; they do not mark where real polling units are.
