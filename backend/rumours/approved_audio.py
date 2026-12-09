"""Audio for approved answers: made once, when a coordinator approves, and served from the database."""

import hashlib
import logging

from .models import ApprovedAudio, Claim
from .speech import load_synthesiser

logger = logging.getLogger(__name__)


def text_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def answer_texts(claim: Claim) -> dict[str, str]:
    """The approved answer in each language it was written or translated into."""
    response = claim.response or {}
    texts = {language: text for language, text in (response.get("translations") or {}).items() if text}
    if response.get("text"):
        texts[response.get("language", claim.language)] = response["text"]
    return texts


def generate_audio(claim_id) -> None:
    """Voice every language of the approved answer the engine can speak. Failures are logged, never raised:
    the approval has already happened and the answer works without audio."""
    synthesiser = load_synthesiser()
    claim = Claim.objects.filter(pk=claim_id, status="response_approved").first()
    if synthesiser is None or claim is None:
        return
    for language, text in answer_texts(claim).items():
        try:
            audio = synthesiser.synthesise(text, language)
        except Exception:
            logger.exception("Could not make %s audio for claim %s.", language, claim.pk)
            continue
        if audio is None:
            continue
        ApprovedAudio.objects.update_or_create(
            claim=claim, language=language,
            defaults={"organisation_id": claim.organisation_id, "audio": audio, "text_digest": text_digest(text)},
        )


def audio_available(claim: Claim, language: str, text: str) -> bool:
    """True when stored audio reads exactly the text being shown."""
    return ApprovedAudio.objects.filter(claim=claim, language=language, text_digest=text_digest(text)).exists()
