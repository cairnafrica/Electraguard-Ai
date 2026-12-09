"""Multilingual claim matching over coordinator-approved responses.

Scores come from the LaBSE sentence encoder when its model is installed (`RUMOUR_MODEL_DIR`), and
otherwise from word and character TF-IDF. Each scorer has its own threshold, because their scores
are on different scales. Both thresholds are explained in docs/eval/claim-matching.md.
"""

import re

from django.conf import settings
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion

from privacy.redactor import EXISTING_TOKEN_PATTERN

from .encoder import load_encoder
from .models import Claim
from .places import places_conflict
from .translator import english_version

# Chosen on the training split of docs/eval/data/claim-paraphrases.jsonl by scripts/eval/claim_matching.py.
ENCODER_THRESHOLD = 0.85
TFIDF_THRESHOLD = 0.35
# A match that disagrees on negation or on place keeps only this share of its score. At 0.8 even a
# perfect match about another state (1.0 x 0.8) stays below the encoder threshold.
NEGATION_PENALTY = 0.5
PLACE_PENALTY = 0.8


def _without_redaction_tokens(text: str) -> str:
    """Stored claims have personal details replaced by tokens such as [PHONE_ab12]. The tokens stand
    for hidden details, not meaning, and would pull a sentence model's score down."""
    return " ".join(EXISTING_TOKEN_PATTERN.sub(" ", text).split())


def _score_texts(query: str, texts: list[str]) -> list[float]:
    if not query.strip() or not texts:
        return [0.0] * len(texts)
    query, texts = _without_redaction_tokens(query), [_without_redaction_tokens(text) for text in texts]

    encoder = load_encoder()
    if encoder is not None:
        vectors = encoder.encode([query, *texts])
        return [float(score) for score in vectors[1:] @ vectors[0]]

    vectorizer = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, lowercase=True)),
    ])
    matrix = vectorizer.fit_transform([query, *texts])
    return [float(score) for score in cosine_similarity(matrix[0:1], matrix[1:])[0]]


def match_threshold() -> float:
    configured = getattr(settings, "COMMUNITY_MATCH_THRESHOLD", None)
    if configured is not None:
        return float(configured)
    return ENCODER_THRESHOLD if load_encoder() is not None else TFIDF_THRESHOLD


NEGATIONS = frozenset({"not", "never", "no", "false", "ko", "kò", "ba", "mba", "no_be"})


def _has_negation(text: str) -> bool:
    tokens = set(re.findall(r"[^\W_]+", text.casefold()))
    return bool(tokens & NEGATIONS)


def _penalised_scores(query: str, texts: list[str]) -> list[float]:
    q_neg = _has_negation(query)
    scores = []
    for text, score in zip(texts, _score_texts(query, texts)):
        if q_neg != _has_negation(text):
            score *= NEGATION_PENALTY
        if places_conflict(query, text):
            score *= PLACE_PENALTY
        scores.append(score)
    return scores


def scored_texts(query: str, texts: list[str], lang: str | None = None) -> list[float]:
    """Similarity of the query to each text, lowered where negation or place disagrees.

    For a Hausa, Yoruba or Igbo query, and when translation is installed, the English translation is
    scored as well and each text keeps the better of the two scores.
    """
    scores = _penalised_scores(query, texts)
    english = english_version(query, lang)
    if english is None:
        return scores
    return [max(original, translated) for original, translated in zip(scores, _penalised_scores(english, texts))]


def _candidate_texts(claim: Claim) -> list[str]:
    texts = []
    if (claim.text or "").strip():
        texts.append(claim.text.strip())
    resp = claim.response or {}
    answer_by_lang = resp.get("answer_by_lang") or {}
    if isinstance(answer_by_lang, dict):
        for val in answer_by_lang.values():
            if isinstance(val, str) and val.strip():
                texts.append(val.strip())
    return texts


def match_candidates(query: str, claims: list[Claim], threshold: float | None = None, lang: str | None = None):
    """Return (best_claim, best_score, matched_bool) over the given claims."""
    if threshold is None:
        threshold = match_threshold()
    candidates = [c for c in claims if _candidate_texts(c)]
    if not query or not query.strip() or not candidates:
        return None, 0.0, False

    flat_texts = []
    owner_idx = []
    for i, c in enumerate(candidates):
        for txt in _candidate_texts(c):
            flat_texts.append(txt)
            owner_idx.append(i)

    claim_scores = [0.0] * len(candidates)
    for score, idx in zip(scored_texts(query, flat_texts, lang), owner_idx):
        claim_scores[idx] = max(claim_scores[idx], score)

    best_idx = max(range(len(candidates)), key=lambda i: claim_scores[i])
    best_claim = candidates[best_idx]
    best_score = round(claim_scores[best_idx], 4)
    if best_score < threshold:
        return best_claim, best_score, False
    return best_claim, best_score, True


def match_approved(query: str, organisation_id, threshold: float | None = None, lang: str | None = None):
    """Match against coordinator-approved claims ONLY. Never returns an unapproved verdict."""
    approved = list(
        Claim.objects.filter(organisation_id=organisation_id, status="response_approved").order_by("-created_at")
    )
    claim, score, matched = match_candidates(query, approved, threshold=threshold, lang=lang)
    if not matched:
        return None, score
    return claim, score


def match_existing(query: str, organisation_id, threshold: float | None = None, lang: str | None = None):
    """Match against any existing claim in the organisation (for CHK-02 deduplication)."""
    existing = list(Claim.objects.filter(organisation_id=organisation_id).order_by("-created_at"))
    claim, score, matched = match_candidates(query, existing, threshold=threshold, lang=lang)
    if not matched:
        return None, score
    return claim, score
