from datetime import timedelta
from uuid import uuid4

from django.test import Client, TestCase
from django.utils import timezone

from accounts.models import ObserverCode, Organisation, User
from accounts.observer_credentials import PIN_ITERATIONS, SETUP_PIN_ITERATIONS, check_symbol, new_setup_pin, pin_hash
from accounts.staff_sessions import VERIFIED
from phone_channels.handlers import status_text
from phone_channels.models import decrypt_destination
from publicdata.aggregate import build
from publicdata.models import Snapshot
from reports.models import Report, ReviewEvent
from rumours.matching import match_candidates
from rumours.models import Claim
from staff.audit import record as audit_record
from staff.management.commands.run_scheduler import _should_run
from staff.test_support import bind_staff_session


class IntegrityRegressionTests(TestCase):
    def setUp(self):
        self.org = Organisation.objects.create(name="Integrity Org")
        self.coord1 = User.objects.create_user("c1@int.example", role=User.Role.COORDINATOR, organisation=self.org)
        self.coord2 = User.objects.create_user("c2@int.example", role=User.Role.COORDINATOR, organisation=self.org)
        self.admin = User.objects.create_user("adm@int.example", role=User.Role.ORG_ADMIN, organisation=self.org)
        self.observer = User.objects.create_user("obs@int.example", role=User.Role.OBSERVER, organisation=self.org)
        self.client1 = self._verified_client(self.coord1)
        self.client2 = self._verified_client(self.coord2)
        self.admin_client = self._verified_client(self.admin)

    def _verified_client(self, user):
        c = Client()
        c.force_login(user)
        s = c.session
        s[VERIFIED] = True
        s.save()
        bind_staff_session(s, user)
        return c

    def test_party_labels_locked_after_result_sheet(self):
        Report.objects.create(
            organisation=self.org,
            observer=self.observer,
            kind="result_sheet",
            status=Report.Status.SUBMITTED,
            receipt_code="EG-RES1-0001",
            submission_key=uuid4(),
            occurred_at=timezone.now(),
            description="Result sheet",
            incident_details={"area": {"state_code": "SYN-KN"}},
        )
        res = self.admin_client.patch(
            "/api/v1/admin/settings",
            {"party_labels": ["Z", "Y", "X"], "version": self.org.settings_version},
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(uuid4()),
        )
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.json()["error"]["code"], "invalid_transition")

    def test_audit_verify_catches_tampered_review_event_change(self):
        rep = Report.objects.create(
            organisation=self.org,
            observer=self.observer,
            kind="incident",
            status=Report.Status.CLOSED,
            receipt_code="EG-AUD1-0001",
            submission_key=uuid4(),
            occurred_at=timezone.now(),
            description="Incident",
            incident_details={"area": {"state_code": "SYN-KN"}},
        )
        ev = ReviewEvent.objects.create(
            organisation=self.org,
            report=rep,
            actor=self.coord1,
            action=ReviewEvent.Action.CLOSE,
            version=1,
            change={"outcome": "insufficient_evidence"},
        )
        self.assertTrue(self.admin_client.get("/api/v1/audit/verify").json()["intact"])
        ReviewEvent.objects.filter(pk=ev.pk).update(change={"outcome": "corroborated"})
        self.assertFalse(self.admin_client.get("/api/v1/audit/verify").json()["intact"])

    def test_setup_pin_uses_fast_iterations_and_chosen_pin_keeps_full(self):
        cred = ObserverCode.objects.create(user=self.observer, organisation=self.org, code="OBS-INT1")
        new_setup_pin(cred)
        self.assertEqual(int(cred.setup_hash.split("$")[1]), SETUP_PIN_ITERATIONS)
        chosen = pin_hash("294718")
        self.assertEqual(int(chosen.split("$")[1]), PIN_ITERATIONS)

    def test_public_receipt_and_sms_status_hide_observer_receipts(self):
        payload = "ABCD123"
        code = f"EG-{payload[:4]}-{payload[4:]}{check_symbol(payload)}"
        Report.objects.create(
            organisation=self.org,
            observer=self.observer,
            kind="incident",
            status=Report.Status.SUBMITTED,
            receipt_code=code,
            submission_key=uuid4(),
            occurred_at=timezone.now(),
            description="Observer report",
            incident_details={"simulated": False},
        )
        res = Client().get(f"/api/v1/public/receipts/{code}")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(status_text(self.org, code, False), "We could not find that code.")

    def test_rumour_matching_supports_translations_and_penalizes_negation(self):
        claim = Claim(
            organisation=self.org,
            text="Voting has been moved to Sunday.",
            status="response_approved",
            response={
                "answer_by_lang": {"en": "Voting remains on Saturday.", "ha": "An dage zabe zuwa Lahadi."},
            },
        )
        matched, _, ok = match_candidates("An dage zabe zuwa Lahadi", [claim], threshold=0.35)
        self.assertTrue(ok)
        self.assertIs(matched, claim)
        _, score_neg, _ = match_candidates("Voting has not been moved to Sunday.", [claim], threshold=0.35)
        _, score_pos, _ = match_candidates("Voting has been moved to Sunday.", [claim], threshold=0.35)
        self.assertLess(score_neg, score_pos)

    def test_snapshot_differencing_suppresses_small_changes(self):
        for i in range(7):
            r = Report.objects.create(
                organisation=self.org,
                observer=self.observer,
                kind="incident",
                status=Report.Status.CLOSED,
                receipt_code=f"EG-DIF1-{i:04d}",
                submission_key=uuid4(),
                occurred_at=timezone.now() - timedelta(hours=3),
                description="Closed incident",
                incident_details={"category_observer": "late_materials", "area": {"state_code": "SYN-KN", "state_name": "Kano"}},
            )
            ReviewEvent.objects.create(
                organisation=self.org,
                report=r,
                actor=self.coord1,
                action=ReviewEvent.Action.CLOSE,
                version=1,
                change={"outcome": "corroborated"},
            )
        s1 = Snapshot(organisation=self.org, cutoff=timezone.now() - timedelta(hours=1), status=Snapshot.Status.PUBLISHED, published_at=timezone.now() - timedelta(minutes=30), created_by=self.coord1)
        build(s1)
        s1.save()
        self.assertEqual(s1.preview["total"]["count"], 7)

        r8 = Report.objects.create(
            organisation=self.org,
            observer=self.observer,
            kind="incident",
            status=Report.Status.CLOSED,
            receipt_code="EG-DIF1-0008",
            submission_key=uuid4(),
            occurred_at=timezone.now() - timedelta(hours=3),
            description="Closed incident 8",
            incident_details={"category_observer": "late_materials", "area": {"state_code": "SYN-KN", "state_name": "Kano"}},
        )
        ReviewEvent.objects.create(
            organisation=self.org,
            report=r8,
            actor=self.coord1,
            action=ReviewEvent.Action.CLOSE,
            version=1,
            change={"outcome": "corroborated"},
        )
        s2 = Snapshot(organisation=self.org, cutoff=timezone.now() - timedelta(hours=1))
        build(s2)
        self.assertTrue(s2.preview["total"]["suppressed"])
        for row in s2.preview["outcomes"]:
            if row["suppressed"]:
                self.assertIsNone(row["share_percent"])

        # After 2 more reports (9 total, diff = 2 < 5 vs s1's 7), still differs by < 5 from s1,
        # so s3 stays suppressed against s1 even if s2 was never published.
        for j in (9, 10):
            r = Report.objects.create(
                organisation=self.org,
                observer=self.observer,
                kind="incident",
                status=Report.Status.CLOSED,
                receipt_code=f"EG-DIF1-{j:04d}",
                submission_key=uuid4(),
                occurred_at=timezone.now() - timedelta(hours=3),
                description=f"Closed incident {j}",
                incident_details={"category_observer": "late_materials", "area": {"state_code": "SYN-KN", "state_name": "Kano"}},
            )
            ReviewEvent.objects.create(
                organisation=self.org,
                report=r,
                actor=self.coord1,
                action=ReviewEvent.Action.CLOSE,
                version=1,
                change={"outcome": "corroborated"},
            )
        s3 = Snapshot(organisation=self.org, cutoff=timezone.now() - timedelta(hours=1))
        build(s3)
        self.assertTrue(s3.preview["total"]["suppressed"])

    def test_audit_verify_tolerates_retention_purge_and_withdrawal(self):
        r_purged = Report.objects.create(
            organisation=self.org,
            observer=self.observer,
            kind="incident",
            status=Report.Status.CLOSED,
            receipt_code="EG-AUD-0001",
            submission_key=uuid4(),
            occurred_at=timezone.now() - timedelta(days=40),
            description="Old purged report",
            incident_details={"category_observer": "late_materials"},
        )
        audit_record(self.org.pk, "close_report", "report", str(r_purged.pk), actor=self.coord1, content={"status": "closed"})
        r_purged.delete()
        audit_record(self.org.pk, "hide_message", "message", str(uuid4()), actor=self.coord1, content={"reason": "pii"})
        res = self.admin_client.get("/api/v1/audit/verify")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["intact"], res.json())

    def test_decrypt_destination_raises_on_invalid_token_and_scheduler_persists_state(self):
        with self.assertRaises(ValueError):
            decrypt_destination("not-a-valid-fernet-token")
        now_ts = timezone.now().timestamp()
        self.assertTrue(_should_run("purge_retention", 86400, now_ts))
        self.assertFalse(_should_run("purge_retention", 86400, now_ts + 60))
        self.assertTrue(_should_run("purge_retention", 86400, now_ts + 86401))
