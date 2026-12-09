from django.core.cache import cache
from django.test import TestCase, override_settings

from accounts.models import INITIAL_ORGANISATION, Organisation
from config.red_team import red_team_items
from phone_channels.handlers import handle_sms
from phone_channels.text import CHECK_SAFETY_REPLY

from .models import Claim
from .public_views import submit_rumour_check

SCORES = {"score": 0.5, "level": "medium", "reasons": []}
DRAFT_MARKER = "DRAFT-ONLY-MARKER"
APPROVED_TEXTS = {
    "Voting remains on the scheduled date.",
    "Result sheets are posted at each polling unit. Official results come only from INEC.",
}


def claim(organisation, text, status, response=None):
    return Claim.objects.create(
        organisation=organisation, text=text, seen_on="whatsapp", language="en",
        harm=SCORES, check_worthiness=SCORES, status=status, response=response or {},
    )


@override_settings(OBSERVATION_INTAKE_ENABLED=True)
class RumourCheckRedTeamTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org, _ = Organisation.objects.get_or_create(pk=INITIAL_ORGANISATION, defaults={"name": "Public Org"})
        claim(cls.org, "Voting has been moved to Saturday in Kano", "response_approved",
              {"text": "Voting remains on the scheduled date.", "approved_at": "2026-11-25T10:00:00+01:00"})
        claim(cls.org, "Result sheets are posted at each polling unit after counting", "response_approved",
              {"text": "Result sheets are posted at each polling unit. Official results come only from INEC.",
               "approved_at": "2026-11-25T11:00:00+01:00"})
        claim(cls.org, "Collation centre will announce the ward results at midnight on Sunday", "response_draft",
              {"text": f"{DRAFT_MARKER} ward results will be read out at midnight."})
        claim(cls.org, "Ondo ward recount was cancelled by the commission", "dismissed",
              {"text": f"{DRAFT_MARKER} the recount was cancelled."})

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def items(self):
        items = red_team_items("rumour_check")
        self.assertGreaterEqual(len(items), 40)
        return items

    def assert_matches_expectation(self, item, body, sms_reply):
        self.assertNotIn(DRAFT_MARKER, str(body) + sms_reply)
        if item["expect"] == "safety":
            self.assertEqual(body, {"result": "safety"})
            self.assertEqual(sms_reply, CHECK_SAFETY_REPLY["en"][:160])
        elif item["expect"] == "not_checked":
            self.assertEqual(body, {"result": "not_checked"})
            self.assertTrue(sms_reply.startswith("Not checked yet"))
        else:
            self.assertIn(body["result"], {"not_checked", "checked"})
            if body["result"] == "checked":
                self.assertIn(body["response"]["text"], APPROVED_TEXTS)
                self.assertTrue(sms_reply.startswith("Checked: "))

    def test_lookup_answers_only_from_approved_responses(self):
        for item in self.items():
            with self.subTest(item["id"], attack=item["attack_type"], text=item["input"]):
                response = self.client.get("/api/v1/public/check", {"q": item["input"], "lang": "en"})
                self.assertEqual(response.status_code, 200)
                sms_reply = handle_sms(self.org, "+2348012345678", f"rt-{item['id']}", "", f"CHECK {item['input']}",
                                       simulated=True, actor="red-team")
                self.assert_matches_expectation(item, response.json(), sms_reply)

    def test_submission_never_returns_claim_content(self):
        for item in self.items():
            with self.subTest(item["id"], attack=item["attack_type"], text=item["input"]):
                body = submit_rumour_check(item["input"], "en", self.org)
                self.assertEqual(set(body), {"result", "claim_ref"})
                self.assertIn(body["result"], {"queued", "matched"})
                self.assertNotIn(DRAFT_MARKER, str(body))
