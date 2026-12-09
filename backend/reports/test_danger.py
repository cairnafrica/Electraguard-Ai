from django.test import SimpleTestCase

from .danger import has_danger_signal


class DangerSignalTests(SimpleTestCase):
    def test_terms_match_with_or_without_diacritics(self):
        self.assertTrue(has_danger_signal("Ha gbara égbè n'ebe a"))
        self.assertTrue(has_danger_signal("Ha gbara egbe n'ebe a"))
        self.assertTrue(has_danger_signal("Won ti yin ìbọn nitosi ibudo idibo"))
        self.assertTrue(has_danger_signal("ARMED men at the gate"))

    def test_ordinary_reports_have_no_signal(self):
        for text in ("Voting is slow and the queue is long.", "Materials arrived late.", "", None):
            self.assertFalse(has_danger_signal(text))

    def test_terms_match_whole_words_only(self):
        self.assertFalse(has_danger_signal("The shotgun-free zone sign was missing; hurtful rumour"))
