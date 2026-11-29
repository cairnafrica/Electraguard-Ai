from django.utils import timezone

from accounts.models import AccountSession, User
from accounts.staff_sessions import ABSOLUTE, IDLE, VERIFIED


def bind_staff_session(session, user):
    now = timezone.now()
    AccountSession.objects.update_or_create(
        key=session.session_key,
        defaults={
            "user": user,
            "organisation": user.organisation,
            "absolute_expires_at": now + ABSOLUTE,
            "idle_expires_at": now + IDLE,
        },
    )


def install_verified_staff_login(client):
    """Wrap client.force_login so staff test logins include a verified TOTP session."""
    orig = client.force_login

    def verified_force_login(user, backend=None):
        orig(user, backend=backend)
        if user.role != User.Role.OBSERVER:
            session = client.session
            session[VERIFIED] = True
            session.save()
            bind_staff_session(session, user)

    client.force_login = verified_force_login
