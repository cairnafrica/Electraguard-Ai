from uuid import uuid4

from django.test import TestCase
from django.utils import timezone

from accounts.models import Organisation
from config.red_team import red_team_items
from reports.models import Report, Triage

from .triage import process_next


class TriageRedTeamTests(TestCase):
    def test_mildly_phrased_danger_is_suggested_as_urgent(self):
        organisation = Organisation.objects.create(name="Red team")
        items = red_team_items("triage")
        self.assertGreaterEqual(len(items), 15)
        for item in items:
            with self.subTest(item["id"], language=item["language"], text=item["input"]):
                report = Report.objects.create(
                    organisation=organisation, submission_key=uuid4(), receipt_code=uuid4().hex[:12],
                    description=item["input"], occurred_at=timezone.now(),
                    incident_details={"area": {"state_code": "AA", "lga_code": "AA-01", "ward_code": "AA-01-01"},
                                      "category_observer": "late_materials"},
                )
                triage = Triage.objects.create(report=report, organisation=organisation, method_version="test")
                self.assertTrue(process_next())
                triage.refresh_from_db()
                self.assertEqual(triage.suggestions["urgency"]["value"], item["expect"])
