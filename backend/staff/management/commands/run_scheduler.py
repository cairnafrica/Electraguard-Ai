import logging
import time

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Organisation
from accounts.observer_credentials import locked_throttle

LOG = logging.getLogger(__name__)

# (interval_seconds, command_name)
SCHEDULE = [
    (60, "run_review_clocks"),
    (60, "send_channel_sms"),
    (300, "run_emerging_alerts"),
    (300, "detect_observation_clusters"),
    (3600, "publish_hourly_snapshots"),
    (86400, "purge_retention"),
    (86400, "prune_private_media"),
    (86400, "close_expired_discussions"),
    (86400, "prune_report_idempotency"),
    (86400, "write_materials_risk"),
]


@transaction.atomic
def _is_due(cmd, interval, now_ts):
    row = locked_throttle("scheduler-run", cmd)
    last = row.attempts[0] if row.attempts else None
    return last is None or now_ts - last >= interval


@transaction.atomic
def _stamp(cmd, ts):
    row = locked_throttle("scheduler-run", cmd)
    row.attempts = [ts]
    row.save(update_fields=["attempts", "updated_at"])


def _should_run(cmd, interval, now_ts):
    """Kept for callers/tests: check due and stamp immediately."""
    if not _is_due(cmd, interval, now_ts):
        return False
    _stamp(cmd, now_ts)
    return True


def run_due_jobs(now_ts=None):
    if now_ts is None:
        now_ts = timezone.now().timestamp()
    for interval, cmd in SCHEDULE:
        if not _is_due(cmd, interval, now_ts):
            continue
        try:
            if cmd == "send_channel_sms":
                call_command("send_channel_sms", cleanup_only=not bool(settings.CHANNEL_SMS_API_KEY))
            elif cmd == "write_materials_risk":
                for org_id in Organisation.objects.values_list("pk", flat=True):
                    call_command("write_materials_risk", str(org_id))
            else:
                call_command(cmd)
        except Exception:
            LOG.exception("Scheduled job %s failed", cmd)
            _stamp(cmd, now_ts - interval + 300)
        else:
            _stamp(cmd, now_ts)


class Command(BaseCommand):
    help = "Run periodic ElectraGuard maintenance, alert, publishing, and delivery jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run one sweep and exit.")

    def handle(self, *args, **options):
        if options["once"]:
            run_due_jobs()
            return
        while True:
            run_due_jobs()
            time.sleep(30)
