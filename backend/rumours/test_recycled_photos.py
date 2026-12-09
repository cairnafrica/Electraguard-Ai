from io import BytesIO
from random import Random
from uuid import uuid4

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from PIL import Image, ImageDraw

from accounts.models import Organisation, User
from accounts.staff_sessions import VERIFIED
from staff.test_support import bind_staff_session

from .models import Claim, ReviewedPhoto
from .recycled_photos import MAX_HAMMING_DISTANCE, hamming_distance, photo_hash, previously_reviewed


def synthetic_photo(seed: int) -> Image.Image:
    """A smooth random background with a few coloured shapes, standing in for a photograph."""
    rng = Random(seed)
    background = Image.new("RGB", (8, 6))
    background.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(48)])
    photo = background.resize((640, 480), Image.Resampling.BICUBIC)
    canvas = ImageDraw.Draw(photo)
    for _ in range(6):
        x, y = rng.randrange(500), rng.randrange(380)
        box = (x, y, x + rng.randrange(40, 140), y + rng.randrange(40, 100))
        colour = tuple(rng.randrange(256) for _ in range(3))
        canvas.ellipse(box, fill=colour) if rng.random() < 0.5 else canvas.rectangle(box, fill=colour)
    return photo


def jpeg_bytes(image: Image.Image, quality=90) -> bytes:
    output = BytesIO()
    image.save(output, format="JPEG", quality=quality)
    return output.getvalue()


def distance_between(first: Image.Image, second: Image.Image) -> int:
    return hamming_distance(photo_hash(first), photo_hash(second))


class RecycledPhotoTests(TestCase):
    url = "/api/v1/rumours/claims"

    def client_for(self, email, organisation=None):
        user = User.objects.create_user(email, role="coordinator")
        if organisation is not None:
            user.organisation = organisation
            user.save()
        client = Client()
        client.force_login(user)
        session = client.session
        session[VERIFIED] = True
        session.save()
        bind_staff_session(session, user)
        return client

    def upload(self, client, image: Image.Image):
        return client.post(self.url, {
            "seen_on": "whatsapp", "language": "en",
            "image": SimpleUploadedFile("photo.jpg", jpeg_bytes(image), content_type="image/jpeg"),
        }, HTTP_IDEMPOTENCY_KEY=str(uuid4()))

    def approve_photo(self, drafter, approver, image):
        claim_url = f'{self.url}/{self.upload(drafter, image).json()["id"]}'
        drafter.put(claim_url + "/response", {
            "text": "This photo is from the 2019 election, not today.", "version": 0, "language": "en",
        }, content_type="application/json")
        approved = approver.post(
            claim_url + "/response/approve", {"version": 1}, content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=str(uuid4()),
        )
        self.assertEqual(approved.json()["status"], "response_approved")

    def setUp(self):
        self.drafter = self.client_for("drafter@example.org")
        self.approver = self.client_for("approver@example.org")
        self.original = synthetic_photo(seed=1)
        self.approve_photo(self.drafter, self.approver, self.original)

    def reviewed(self, image):
        response = self.upload(self.drafter, image)
        self.assertEqual(response.status_code, 201)
        return response.json()["image_check"]["previously_reviewed"]

    def test_approval_registers_the_photo_hash(self):
        reviewed = ReviewedPhoto.objects.get()
        self.assertEqual(reviewed.claim.status, "response_approved")
        self.assertEqual(len(reviewed.photo_hash), 16)

    def test_unapproved_photo_is_not_registered(self):
        self.upload(self.drafter, synthetic_photo(seed=2))
        self.assertEqual(ReviewedPhoto.objects.count(), 1)

    def test_identical_photo_returns_the_approved_answer_and_review_date(self):
        match = self.reviewed(self.original)
        self.assertEqual(match["answer"], "This photo is from the 2019 election, not today.")
        self.assertEqual(match["reviewed_on"], ReviewedPhoto.objects.get().approved_at.date().isoformat())
        self.assertEqual(match["claim_id"], str(ReviewedPhoto.objects.get().claim_id))

    def test_recompressed_copy_matches(self):
        with Image.open(BytesIO(jpeg_bytes(self.original, quality=30))) as copy:
            self.assertLessEqual(distance_between(self.original, copy), MAX_HAMMING_DISTANCE)
            self.assertIsNotNone(self.reviewed(copy))

    def test_half_size_copy_matches(self):
        copy = self.original.resize((self.original.width // 2, self.original.height // 2))
        self.assertLessEqual(distance_between(self.original, copy), MAX_HAMMING_DISTANCE)
        self.assertIsNotNone(self.reviewed(copy))

    def test_lightly_cropped_copy_matches(self):
        margin_x, margin_y = self.original.width // 40, self.original.height // 40
        copy = self.original.crop((margin_x, margin_y, self.original.width - margin_x, self.original.height - margin_y))
        self.assertLessEqual(distance_between(self.original, copy), MAX_HAMMING_DISTANCE)
        self.assertIsNotNone(self.reviewed(copy))

    def test_different_photo_does_not_match(self):
        other = synthetic_photo(seed=2)
        self.assertGreater(distance_between(self.original, other), MAX_HAMMING_DISTANCE)
        self.assertIsNone(self.reviewed(other))

    def test_another_organisations_photo_never_matches(self):
        other_org = Organisation.objects.create(name="Other observers")
        outsider = self.client_for("outsider@example.org", organisation=other_org)
        self.assertIsNone(self.upload(outsider, self.original).json()["image_check"]["previously_reviewed"])
        self.assertIsNone(previously_reviewed(self.original, other_org.pk))

    def test_photo_whose_claim_is_no_longer_approved_does_not_match(self):
        Claim.objects.update(status="response_draft")
        self.assertIsNone(self.reviewed(self.original))
