import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import CommandError, call_command
from django.test import TestCase

from reference.models import AreaDataset, KnownPollingUnit

REPO = Path(__file__).resolve().parents[2]


def release(version, positions=None):
    ward = {"ward_code": "PT-01-01", "name": "Position ward", "units": [["SIM-P1", "Unit 1"], ["SIM-P2", "Unit 2"]]}
    if positions is not None:
        ward["positions"] = positions
    return {"dataset_version": version, "source": "synthetic", "states": [{
        "state_code": "PT", "name": "Position state",
        "lgas": [{"lga_code": "PT-01", "name": "Position LGA", "wards": [ward]}],
    }]}


class PositionTests(TestCase):
    def load(self, data):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "areas.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            call_command("load_reference_areas", "--file", str(path), stdout=open("/dev/null", "w"))

    def test_positions_are_optional_and_stored_per_unit(self):
        self.load(release("2026-12-01.1"))
        self.assertIsNone(KnownPollingUnit.objects.get(pk="SIM-P1").latitude)
        self.assertNotIn("center", AreaDataset.objects.get().index["states"][0])

        self.load(release("2026-12-02.1", [[12.0, 8.5], [12.01, 8.51]]))
        unit = KnownPollingUnit.objects.get(pk="SIM-P2")
        self.assertEqual((unit.latitude, unit.longitude), (12.01, 8.51))
        latest = AreaDataset.objects.first()
        self.assertEqual(latest.index["states"][0]["center"], [12.005, 8.505])
        ward = latest.states["PT"]["lgas"][0]["wards"][0]
        # Units stay [code, name] pairs; positions sit beside them in the same order.
        self.assertEqual(ward["units"][0], ["SIM-P1", "Unit 1"])
        self.assertEqual(ward["positions"][1], [12.01, 8.51])

    def test_bad_positions_are_refused(self):
        for bad in ([[12.0, 8.5]], [[12.0, 8.5], [91, 8.5]], [[12.0, 8.5], ["12", 8.5]], [[12.0, 8.5], [True, 8.5]]):
            with self.subTest(bad=bad), self.assertRaises(CommandError):
                self.load(release("2026-12-03.1", bad))

    def test_bundled_national_release_has_a_position_for_every_unit(self):
        data = json.loads((REPO / "data/reference/official-synthetic-areas.json").read_text(encoding="utf-8"))
        for state in data["states"]:
            for lga in state["lgas"]:
                for ward in lga["wards"]:
                    self.assertEqual(len(ward["positions"]), len(ward["units"]), ward["ward_code"])
