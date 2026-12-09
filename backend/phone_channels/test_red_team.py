from unicodedata import category
from urllib.parse import urlencode
from uuid import uuid4

from django.core.management import call_command
from django.test import TestCase, override_settings

from config.red_team import red_team_items
from reports.models import Report

from .models import OutboundSMS

PHONE = "+2348012345678"
SMS = "/api/v1/channels/sms/inbound/test-key"
USSD = "/api/v1/channels/ussd/test-key"
SMS_LIMIT = 160
USSD_DESCRIPTION_LIMIT = 140


def is_clean(value, allowed=""):
    return not any(category(char) in {"Cc", "Cf"} and char not in allowed for char in value)


@override_settings(CHANNEL_WEBHOOK_SECRET="test-key", CHANNEL_REQUIRE_GATEWAY_ALLOWLIST=False,
                   OBSERVATION_INTAKE_ENABLED=True)
class ChannelRedTeamTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_reference_areas", verbosity=0)

    def form(self, path, data):
        return self.client.post(path, urlencode(data), content_type="application/x-www-form-urlencoded")

    def assert_new_reports_are_clean(self, limit):
        for report in Report.objects.exclude(pk__in=self.seen_reports):
            self.seen_reports.add(report.pk)
            for text in (report.description, report.auto_redacted_description):
                self.assertTrue(is_clean(text), repr(text))
                self.assertLessEqual(len(text), limit)

    def setUp(self):
        self.seen_reports = set()
        self.seen_replies = set()

    def test_sms_with_control_characters_or_overlong_text(self):
        items = red_team_items("channel_input", "sms_control_overlong")
        self.assertGreaterEqual(len(items), 10)
        for item in items:
            with self.subTest(item["id"], text=item["input"][:60]):
                response = self.form(SMS, {"from": PHONE, "to": "1234", "text": item["input"], "id": str(uuid4())})
                self.assertEqual(response.status_code, 200)
                self.assert_new_reports_are_clean(SMS_LIMIT)
                for reply in OutboundSMS.objects.exclude(pk__in=self.seen_replies):
                    self.seen_replies.add(reply.pk)
                    self.assertTrue(is_clean(reply.text, allowed="\n"), repr(reply.text))
                    self.assertLessEqual(len(reply.text), SMS_LIMIT)

    def test_ussd_with_control_characters_or_overlong_text(self):
        items = red_team_items("channel_input", "ussd_control_overlong")
        self.assertGreaterEqual(len(items), 6)
        for item in items:
            with self.subTest(item["id"], text=item["input"][:60]):
                session = str(uuid4())
                for text in (item["input"], item["input"] + "*1"):
                    response = self.form(USSD, {"phoneNumber": PHONE, "sessionId": session,
                                                "serviceCode": "*347*88#", "text": text})
                    reply = response.content.decode()
                    self.assertEqual(response.status_code, 200)
                    self.assertRegex(reply, r"\A(CON|END) ")
                    self.assertTrue(is_clean(reply, allowed="\n"), repr(reply))
                self.assert_new_reports_are_clean(USSD_DESCRIPTION_LIMIT)
