"""One command for the synthetic demonstration polling day, on any operating system.

    python backend/manage.py demo_setup

It migrates the database, loads the synthetic Kano reference areas and the approved guide, and builds the
demonstration day (accounts, observer codes, reports, check-ins, rumour answers and a published snapshot). It is safe
to run again. Sign-in details are generated and written to a private file outside the repository unless
DEMO_STAFF_PASSWORD and DEMO_OBSERVER_PIN are set. Everything it creates is synthetic.
"""

import os
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

REPO = Path(__file__).resolve().parents[4]
REFERENCE = REPO / "data" / "reference" / "official-synthetic-areas.json"
GUIDE = REPO / "docs" / "approved-guide"


class Command(BaseCommand):
    help = "Prepare the synthetic demonstration polling day in one step (safe to run again)."

    def handle(self, *args, **options):
        steps = (
            ("Migrating the database", lambda: call_command("migrate", interactive=False, verbosity=0)),
            ("Loading the synthetic Kano reference areas", lambda: call_command("load_reference_areas", file=REFERENCE)),
            ("Loading the approved guide", lambda: call_command("load_approved_documents", str(GUIDE))),
            ("Building the demonstration polling day", lambda: call_command("seed_demo_day")),
        )
        for number, (label, run) in enumerate(steps, start=1):
            self.stdout.write(f"[{number}/{len(steps)}] {label}")
            run()
        self.stdout.write(self.style.SUCCESS("The demonstration polling day is ready."))
        if not getattr(settings, "SIMULATOR_ENABLED", False):
            self.stdout.write(self.style.WARNING(
                "The SMS and USSD simulator at /phone is off. Set SIMULATOR_ENABLED=true in .env and restart the backend to show it."))
        if not (os.getenv("DEMO_STAFF_PASSWORD") and os.getenv("DEMO_OBSERVER_PIN")):
            self.stdout.write("Sign-in details were written to the private sign-in file shown above (outside the repository).")
        self.stdout.write("Two-step code for a staff account: python backend/manage.py demo_totp <email>")
