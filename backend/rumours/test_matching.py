from types import SimpleNamespace
from unittest import mock, skipUnless

import numpy as np
from django.conf import settings
from django.test import SimpleTestCase, override_settings

from . import encoder, matching
from .places import places_conflict


class FakeEncoder:
    """Every text gets the same vector, so any difference in score comes from the penalties."""

    def encode(self, texts):
        return np.ones((len(texts), 4)) / 2.0


def claim(text):
    return SimpleNamespace(text=text, response={})


class PlaceTests(SimpleTestCase):
    def test_different_places_conflict(self):
        self.assertTrue(places_conflict("Voting moved in Kano LGA-1?", "Voting moved in Kaduna LGA-1"))
        self.assertTrue(places_conflict("Kano LGA-1", "Kano LGA-2"))

    def test_same_or_unstated_place_does_not_conflict(self):
        self.assertFalse(places_conflict("Is voting moved in Kano?", "Voting moved in Kano LGA-1"))
        self.assertFalse(places_conflict("Is voting moved?", "Voting moved in Kano LGA-1"))
        self.assertFalse(places_conflict("Akwa-Ibom polls", "Akwa Ibom polls"))

    def test_lowercase_words_are_not_places(self):
        # "imo" is a Yoruba word; "delta" and "rivers" are English ones.
        self.assertFalse(places_conflict("imo ni agbara, the river delta", "Voting moved in Kano LGA-1"))


class EncoderLoadingTests(SimpleTestCase):
    def setUp(self):
        encoder.load_encoder.cache_clear()
        self.addCleanup(encoder.load_encoder.cache_clear)

    @override_settings(RUMOUR_MODEL_DIR="")
    def test_no_model_folder_means_tfidf(self):
        self.assertIsNone(encoder.load_encoder())

    @override_settings(RUMOUR_MODEL_DIR="/nonexistent/rumour-model")
    def test_unreadable_model_is_logged_and_falls_back(self):
        with self.assertLogs("rumours.encoder", "ERROR"):
            self.assertIsNone(encoder.load_encoder())


class ThresholdTests(SimpleTestCase):
    @override_settings(COMMUNITY_MATCH_THRESHOLD=None)
    def test_each_scorer_uses_its_own_threshold(self):
        with mock.patch.object(matching, "load_encoder", return_value=None):
            self.assertEqual(matching.match_threshold(), matching.TFIDF_THRESHOLD)
        with mock.patch.object(matching, "load_encoder", return_value=FakeEncoder()):
            self.assertEqual(matching.match_threshold(), matching.ENCODER_THRESHOLD)

    @override_settings(COMMUNITY_MATCH_THRESHOLD=0.5)
    def test_configured_threshold_wins(self):
        with mock.patch.object(matching, "load_encoder", return_value=FakeEncoder()):
            self.assertEqual(matching.match_threshold(), 0.5)


@mock.patch.object(matching, "load_encoder", return_value=FakeEncoder())
class EncoderScoringTests(SimpleTestCase):
    def test_place_and_negation_mismatches_lower_the_score(self, _):
        scores = matching.scored_texts("Voting moved to next week in Kano LGA-1", [
            "Voting moved to next week in Kano LGA-1",
            "Voting moved to next week in Kaduna LGA-1",
            "Voting was not moved in Kano LGA-1",
        ])
        self.assertAlmostEqual(scores[0], 1.0)
        self.assertAlmostEqual(scores[1], matching.PLACE_PENALTY)
        self.assertAlmostEqual(scores[2], matching.NEGATION_PENALTY)

    def test_redaction_tokens_are_ignored(self, _):
        with mock.patch.object(FakeEncoder, "encode", autospec=True, side_effect=FakeEncoder.encode) as encode:
            matching.scored_texts("Someone said ballot boxes were taken", ["Mr [NAME_a1b2] [PHONE_c3d4] said so"])
        self.assertEqual(encode.call_args.args[1], ["Someone said ballot boxes were taken", "Mr said so"])

    def test_same_rumour_in_another_state_is_not_answered(self, _):
        best, _, matched = matching.match_candidates(
            "Has voting moved to next week in Kano LGA-1?",
            [claim("Voting moved to next week in Kaduna LGA-1")],
            threshold=matching.ENCODER_THRESHOLD,
        )
        self.assertIsNotNone(best)
        self.assertFalse(matched)


@skipUnless(settings.RUMOUR_MODEL_DIR, "set RUMOUR_MODEL_DIR to run against the real model")
class RealModelTests(SimpleTestCase):
    def setUp(self):
        encoder.load_encoder.cache_clear()
        self.addCleanup(encoder.load_encoder.cache_clear)

    def test_hausa_and_igbo_questions_find_the_english_claim(self):
        claims = [
            claim("Voting has been moved to next week in Kano LGA-1, share to warn others."),
            claim("Anyone who posts a photo of their ballot gets a cash reward."),
        ]
        for query in ("An daga zabe zuwa mako mai zuwa a Kano LGA-1?",
                      "Ha ebugharịla ntuli aka ruo izu na-abịa na Kano LGA-1?"):
            best, score, matched = matching.match_candidates(query, claims)
            self.assertIs(best, claims[0], query)
            self.assertTrue(matched, f"{query}: {score}")

    def test_vectors_are_unit_length_and_cached(self):
        model = encoder.load_encoder()
        first = model.encode(["Results collation in Oyo LGA-3 was cancelled."])
        self.assertAlmostEqual(float(np.linalg.norm(first[0])), 1.0, places=5)
        with mock.patch.object(model, "_run", side_effect=AssertionError("should be cached")):
            np.testing.assert_array_equal(model.encode(["Results collation in Oyo LGA-3 was cancelled."]), first)
