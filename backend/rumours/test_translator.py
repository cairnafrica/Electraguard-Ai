from unittest import mock, skipUnless

import numpy as np
from django.conf import settings
from django.test import SimpleTestCase, override_settings

from . import matching, translator
from .test_matching import FakeEncoder, claim


class FakeTranslator:
    def __init__(self, english):
        self.english = english
        self.calls = []

    def translate(self, text, lang):
        self.calls.append((text, lang))
        return self.english


class TranslatorLoadingTests(SimpleTestCase):
    def setUp(self):
        translator.load_translator.cache_clear()
        self.addCleanup(translator.load_translator.cache_clear)

    @override_settings(RUMOUR_TRANSLATION_DIR="")
    def test_no_model_folder_means_no_translation(self):
        self.assertIsNone(translator.load_translator())
        self.assertIsNone(translator.english_version("An daga zabe?", "ha"))

    @override_settings(RUMOUR_TRANSLATION_DIR="/nonexistent/translation-model")
    def test_unreadable_model_is_logged_and_skipped(self):
        with self.assertLogs("rumours.translator", "ERROR"):
            self.assertIsNone(translator.load_translator())


class EnglishVersionTests(SimpleTestCase):
    def test_only_hausa_yoruba_and_igbo_are_translated(self):
        fake = FakeTranslator("Has voting moved?")
        with mock.patch.object(translator, "load_translator", return_value=fake):
            for lang in ("ha", "yo", "ig"):
                self.assertEqual(translator.english_version("text", lang), "Has voting moved?")
            for lang in ("en", "pcm", None):
                self.assertIsNone(translator.english_version("text", lang))
        self.assertEqual([lang for _, lang in fake.calls], ["ha", "yo", "ig"])

    def test_a_failing_translator_is_logged_and_skipped(self):
        fake = mock.Mock(translate=mock.Mock(side_effect=RuntimeError("model crashed")))
        with mock.patch.object(translator, "load_translator", return_value=fake):
            with self.assertLogs("rumours.translator", "ERROR"):
                self.assertIsNone(translator.english_version("An daga zabe?", "ha"))


class VaryingEncoder:
    """Scores 1.0 for texts that start with the query's first word, 0.0 for the rest."""

    def encode(self, texts):
        first_word = texts[0].split()[0]
        return np.array([[1.0, 0.0] if text.split()[0] == first_word else [0.0, 1.0] for text in texts])


@mock.patch.object(matching, "load_encoder", return_value=VaryingEncoder())
class TranslatedScoringTests(SimpleTestCase):
    texts = ["Voting moved to next week in Kano LGA-1", "Ballot photos earn a cash reward"]

    def test_each_text_keeps_the_better_of_the_two_scores(self, _):
        query = "An daga zabe zuwa mako mai zuwa a Kano LGA-1?"
        self.assertEqual(matching.scored_texts(query, self.texts, lang="ha"), [0.0, 0.0])
        fake = FakeTranslator("Voting moved to next week in Kano LGA-1")
        with mock.patch.object(translator, "load_translator", return_value=fake):
            self.assertEqual(matching.scored_texts(query, self.texts, lang="ha"), [1.0, 0.0])

    def test_translation_is_scored_with_the_same_penalties(self, _):
        fake = FakeTranslator("Voting moved to next week in Kaduna LGA-1")
        with mock.patch.object(translator, "load_translator", return_value=fake):
            scores = matching.scored_texts("An daga zabe a Kano LGA-1?", self.texts[:1], lang="ha")
        self.assertAlmostEqual(scores[0], matching.PLACE_PENALTY)

    def test_other_languages_are_not_translated(self, _):
        fake = FakeTranslator("Voting moved to next week in Kano LGA-1")
        with mock.patch.object(translator, "load_translator", return_value=fake):
            matching.scored_texts("Has voting moved?", self.texts, lang="en")
            matching.scored_texts("Has voting moved?", self.texts)
        self.assertEqual(fake.calls, [])

    def test_match_candidates_passes_the_language_on(self, _):
        fake = FakeTranslator("Voting moved to next week in Kano LGA-1")
        claims = [claim(text) for text in self.texts]
        with mock.patch.object(translator, "load_translator", return_value=fake):
            best, _, matched = matching.match_candidates("An daga zabe a Kano LGA-1?", claims, threshold=0.85, lang="ha")
        self.assertIs(best, claims[0])
        self.assertTrue(matched)


@skipUnless(settings.RUMOUR_TRANSLATION_DIR, "set RUMOUR_TRANSLATION_DIR to run against the real model")
class RealTranslatorTests(SimpleTestCase):
    def setUp(self):
        translator.load_translator.cache_clear()
        self.addCleanup(translator.load_translator.cache_clear)

    def test_hausa_yoruba_and_igbo_questions_come_out_in_english(self):
        for lang, query in (("ha", "An daga zabe zuwa mako mai zuwa a Kano LGA-1?"),
                            ("yo", "Se won ti sun idibo siwaju si ose to nbo ni Kano LGA-1?"),
                            ("ig", "Ha ebugharịla ntuli aka ruo izu na-abịa na Kano LGA-1?")):
            english = translator.english_version(query, lang)
            self.assertIn("Kano LGA-1", english, query)
            self.assertRegex(english.casefold(), r"election|vot", query)

    def test_repeated_text_is_answered_from_the_cache(self):
        model = translator.load_translator()
        first = model.translate("An daga zabe zuwa mako mai zuwa a Kano?", "ha")
        with mock.patch.object(model, "_run", side_effect=AssertionError("should be cached")):
            self.assertEqual(model.translate("An daga zabe zuwa mako mai zuwa a Kano?", "ha"), first)
