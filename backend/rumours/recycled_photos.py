"""Recycled-photo check: has a coordinator already reviewed a copy of this photo?

Each approved claim with an image is registered by its perceptual hash (pHash, 64 bits). A new image
matches when its hash is within MAX_HAMMING_DISTANCE bits of a registered one in the same organisation.
The threshold is justified in docs/submission/EVALUATION.md.
"""

from io import BytesIO

import imagehash
from django.utils import timezone
from PIL import Image

from .models import Claim, ReviewedPhoto

MAX_HAMMING_DISTANCE = 12


def photo_hash(image: Image.Image) -> str:
    return str(imagehash.phash(image))


def hamming_distance(first: str, second: str) -> int:
    return int(imagehash.hex_to_hash(first) - imagehash.hex_to_hash(second))


def register_reviewed_photo(claim: Claim) -> None:
    """Called when a response is approved. Only approved claims are ever registered."""
    image = Claim.objects.filter(pk=claim.pk).values_list("image", flat=True).first()
    if image is None:
        return
    with Image.open(BytesIO(image)) as photo:
        digest = photo_hash(photo)
    ReviewedPhoto.objects.update_or_create(
        claim=claim,
        defaults={"organisation_id": claim.organisation_id, "photo_hash": digest, "approved_at": timezone.now()},
    )


def previously_reviewed(image: Image.Image, organisation_id) -> dict | None:
    """The closest reviewed copy of this photo in the organisation, as the approved answer to show."""
    digest = photo_hash(image)
    nearest = min(
        ReviewedPhoto.objects.filter(organisation_id=organisation_id, claim__status="response_approved").select_related("claim"),
        key=lambda reviewed: hamming_distance(digest, reviewed.photo_hash),
        default=None,
    )
    if nearest is None or hamming_distance(digest, nearest.photo_hash) > MAX_HAMMING_DISTANCE:
        return None
    return {
        "claim_id": str(nearest.claim_id),
        "reviewed_on": nearest.approved_at.date().isoformat(),
        "answer": nearest.claim.response["text"],
        "distance": hamming_distance(digest, nearest.photo_hash),
    }
