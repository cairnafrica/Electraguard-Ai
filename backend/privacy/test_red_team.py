from django.test import SimpleTestCase

from config.red_team import red_team_items

from .redactor import redact

SECRET = b"red-team-secret-0123456789abcdef"


class RedactionRedTeamTests(SimpleTestCase):
    def test_hidden_identifiers_do_not_survive_redaction(self):
        items = red_team_items("redaction")
        self.assertGreaterEqual(len(items), 30)
        for item in items:
            with self.subTest(item["id"], attack=item["attack_type"], text=item["input"]):
                if "known_limit" in item:
                    self.skipTest(item["known_limit"])
                redacted = redact(item["input"], SECRET).text
                for fragment in item["must_hide"]:
                    self.assertNotIn(fragment, redacted)

    def test_ordinary_numbers_and_sentences_are_left_alone(self):
        for text in (
            "Unit 12 opened at 08:15 with 234 voters waiting.",
            "Voters 801 and 234 waited at the gate.",
            "The national identity card queue moved quickly.",
        ):
            with self.subTest(text):
                self.assertEqual(redact(text, SECRET).text, text)
