import logging
import time
from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

LOG = logging.getLogger(__name__)

# (interval_seconds, command_name, requires_sms_key)
SCHEDULE = [
    (60, "run_review_clocks", False),
    (60, "send_channel_sms", True),
    (300, "run_emerging_alerts", False),
    (300, "detect_observation_clusters", False),
    (3600, "publish_hourly_snapshots", False),
    (86400, "purge_retention", False),
    (86400, "prune_private_media", False),
    (86400, "close_expired_discussions", False),
    (86400, "prune_report_idempotency", False),
    (86400, "write_materials_risk", False),
]


def run_due_jobs(last_run, now_ts):
    for interval, cmd, needs_sms in SCHEDULE:
        if needs_sms and not settings.CHANNEL_SMS_API_KEY:
            continue
        prev = last_run.get(cmd)
        if prev is not None and now_ts - prev < interval:
            continue
        try:
            call_command(cmd)
        except Exception:
            LOG.exception("Scheduled job %s failed", cmd)
        last_run[cmd] = now_ts


class Command(BaseCommand):
    help = "Run periodic ElectraGuard maintenance, alert, publishing, and delivery jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run one sweep and exit.")

    def handle(self, *args, **options):
        last_run = {}
        if options["once"]:
            run_due_jobs(last_run, time.monotonic())
            return
        while True:
            run_due_jobs(last_run, time.monotonic())
            time.sleep(30)
