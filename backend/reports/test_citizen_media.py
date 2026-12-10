from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image

from accounts.models import User

from .citizen_views import CACHE
from .models import MediaItem, Report, ReviewEvent, UploadSession


def jpeg():
    raw = BytesIO()
    Image.new("RGB", (10, 10), "orange").save(raw, format="JPEG")
    return raw.getvalue()


class CitizenMediaTests(TestCase):
    """A citizen attaches photos to their own report with the receipt secret (MED-01..03), never to anyone else's."""

    @classmethod
    def setUpTestData(cls):
        call_command("load_reference_areas", stdout=StringIO())
        cls.observer = User.objects.create_user("observer@citizen-media.example", role=User.Role.OBSERVER)

    def setUp(self):
        CACHE.clear()
        self.addCleanup(CACHE.clear)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        setting = override_settings(PRIVATE_MEDIA_ROOT=Path(directory.name))
        setting.enable()
        self.addCleanup(setting.disable)
        self.client = Client(enforce_csrf_checks=True)
        self.raw = jpeg()

    def csrf(self):
        return self.client.get("/api/v1/auth/csrf").json()["csrf_token"]

    def citizen_report(self):
        secret = token_urlsafe(32)
        body = {
            "kind": "incident", "language": "en", "occurred_at": timezone.now().isoformat(),
            "place": {"ward_code": "SYN-KN-01-01"}, "category_observer": "not_sure",
            "danger_now": False, "firsthand": True, "description": "Synthetic citizen observation with a photo.",
            "receipt_secret": secret,
        }
        response = self.client.post(
            "/api/v1/public/reports", body, content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf(), HTTP_IDEMPOTENCY_KEY=str(uuid4()),
        )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["id"], secret

    def start(self, report_id, secret, key=None, **extra):
        body = {
            "kind": "photo", "purpose": "evidence", "content_type": "image/jpeg", "size_bytes": len(self.raw),
            "sha256": sha256(self.raw).hexdigest(), "duration_ms": None, "blur_faces": True,
            "client_media_id": "citizen-photo-1", **extra,
        }
        headers = {"HTTP_X_RECEIPT_SECRET": secret} if secret is not None else {}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"/api/v1/reports/{report_id}/uploads", body, content_type="application/json",
                HTTP_X_CSRFTOKEN=self.csrf(), HTTP_IDEMPOTENCY_KEY=str(key or uuid4()), **headers,
            )

    def patch(self, upload_id, secret):
        return self.client.patch(
            f"/api/v1/uploads/{upload_id}", self.raw, content_type="application/offset+octet-stream",
            HTTP_UPLOAD_OFFSET="0", HTTP_X_CSRFTOKEN=self.csrf(), HTTP_X_RECEIPT_SECRET=secret,
        )

    def complete(self, upload_id, secret, key=None):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"/api/v1/uploads/{upload_id}/complete", {}, content_type="application/json",
                HTTP_X_CSRFTOKEN=self.csrf(), HTTP_IDEMPOTENCY_KEY=str(key or uuid4()), HTTP_X_RECEIPT_SECRET=secret,
            )

    def test_citizen_uploads_a_photo_to_their_own_report(self):
        report_id, secret = self.citizen_report()
        key = uuid4()
        started = self.start(report_id, secret, key=key, place_check="at_unit", time_check="same_day")
        self.assertEqual(started.status_code, 201, started.content)
        self.assertEqual(self.start(report_id, secret, key=key, place_check="at_unit", time_check="same_day").status_code, 200)
        upload_id = started.json()["upload"]["id"]
        self.assertEqual(self.patch(upload_id, secret).status_code, 200)
        done_key = uuid4()
        done = self.complete(upload_id, secret, key=done_key)
        self.assertEqual(done.status_code, 201, done.content)
        replay = self.complete(upload_id, secret, key=done_key)
        self.assertEqual((replay.status_code, replay.json()), (200, done.json()))
        item = MediaItem.objects.get(report_id=report_id)
        self.assertTrue(item.blurred)
        self.assertEqual((item.place_check, item.time_check), ("at_unit", "same_day"))

        # MED-05: the citizen can remove it while the report is still waiting; nobody else can.
        path = f"/api/v1/reports/{report_id}/media/{item.pk}"
        self.assertEqual(self.client.delete(path, HTTP_X_CSRFTOKEN=self.csrf(), HTTP_X_RECEIPT_SECRET=token_urlsafe(32)).status_code, 404)
        self.assertEqual(self.client.delete(path, HTTP_X_CSRFTOKEN=self.csrf(), HTTP_X_RECEIPT_SECRET=secret).status_code, 204)
        self.assertFalse(MediaItem.objects.filter(pk=item.pk).exists())

    def test_without_the_right_secret_nothing_happens(self):
        report_id, secret = self.citizen_report()
        other_id, other_secret = self.citizen_report()
        self.assertEqual(self.start(report_id, None).status_code, 401)  # anonymous, no secret
        self.assertEqual(self.start(report_id, "not-a-secret").status_code, 401)
        self.assertEqual(self.start(report_id, token_urlsafe(32)).status_code, 404)
        self.assertEqual(self.start(report_id, other_secret).status_code, 404)  # another citizen's report

        upload_id = self.start(report_id, secret).json()["upload"]["id"]
        self.assertEqual(self.patch(upload_id, other_secret).status_code, 404)
        self.assertEqual(self.complete(upload_id, other_secret).status_code, 404)
        self.assertEqual(UploadSession.objects.get(pk=upload_id).received_bytes, 0)

        # A signed-in observer cannot use a citizen's secret to reach the citizen's report.
        self.client.force_login(self.observer)
        self.assertEqual(self.start(other_id, other_secret).status_code, 404)

    def test_citizen_can_cancel_an_unfinished_upload(self):
        report_id, secret = self.citizen_report()
        upload_id = self.start(report_id, secret).json()["upload"]["id"]
        response = self.client.delete(
            f"/api/v1/uploads/{upload_id}", HTTP_X_CSRFTOKEN=self.csrf(), HTTP_X_RECEIPT_SECRET=secret,
        )
        self.assertEqual(response.status_code, 204)
        event = ReviewEvent.objects.filter(report_id=report_id, action=ReviewEvent.Action.REMOVE_MEDIA).get()
        self.assertIsNone(event.actor)
        self.assertEqual(Report.objects.get(pk=report_id).media_items.count(), 0)
