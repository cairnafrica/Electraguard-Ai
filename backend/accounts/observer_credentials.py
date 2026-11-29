import re
import secrets
from hashlib import sha256
from ipaddress import ip_address, ip_network
from math import ceil
from datetime import timedelta

from django.conf import settings

from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AuthThrottle, ObserverCode, User, ObserverCode

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
ALIASES = str.maketrans("OIL", "011")
HASHER = PBKDF2PasswordHasher()
PIN_ITERATIONS = 1_000_000
SETUP_PIN_ITERATIONS = 100_000
# Same KDF and work factor for absent and present credentials.
DUMMY_HASH = f"pbkdf2_sha256${PIN_ITERATIONS}$public-dummy-salt$invalid"
SETUP_DUMMY_HASH = f"pbkdf2_sha256${SETUP_PIN_ITERATIONS}$public-dummy-salt$invalid"
SETUP_PIN_LIFE = timedelta(days=14)
TOKEN_LIFE = timedelta(minutes=10)
CODE_WINDOW = timedelta(minutes=15)
DAY = timedelta(hours=24)


def check_symbol(payload):
    return ALPHABET[sum(i * ALPHABET.index(char) for i, char in enumerate(payload, 1)) % 31]


def normalize_code(raw):
    if not isinstance(raw, str) or not raw.isascii() or len(raw) > 64:
        return None
    compact = re.sub(r"[\s-]+", "", raw.upper())
    if not compact.startswith("OBS"):
        return None
    code = compact[3:].translate(ALIASES)
    if len(code) == 6 and all(char in ALPHABET for char in code) and check_symbol(code[:5]) == code[-1]:
        return "OBS-" + code
    return None


def generate_code():
    payload = "".join(secrets.choice(ALPHABET) for _ in range(5))
    return f"OBS-{payload}{check_symbol(payload)}"


def pin_hash(pin, iterations=PIN_ITERATIONS):
    return HASHER.encode(pin, HASHER.salt(), iterations=iterations)


def verify_pin(pin, encoded):
    return HASHER.verify(pin, encoded or DUMMY_HASH)


def new_setup_pin(credential):
    pin = f"{secrets.randbelow(100_000_000):08d}"
    while credential.setup_hash and verify_pin(pin, credential.setup_hash):
        pin = f"{secrets.randbelow(100_000_000):08d}"
    credential.setup_hash = pin_hash(pin, iterations=SETUP_PIN_ITERATIONS)
    credential.setup_prefix_hash = pin_hash(pin[:6], iterations=SETUP_PIN_ITERATIONS)
    credential.setup_expires_at = timezone.now() + SETUP_PIN_LIFE
    credential.pin_hash = ""
    credential.token_digest = None
    credential.token_expires_at = None
    credential.token_attempts = 0
    credential.status = ObserverCode.Status.UNCLAIMED
    credential.save()
    return pin


def issue_code(organisation, label):
    while True:
        code = generate_code()
        throttle = locked_throttle("code", code)
        if not ObserverCode.objects.filter(code=code).exists():
            break
    user = User.objects.create_user(
        email=f"{code.lower()}@observer.invalid", role=User.Role.OBSERVER, organisation=organisation,
    )
    credential = ObserverCode(user=user, code=code, organisation=organisation, label=label)
    pin = new_setup_pin(credential)
    throttle.delete()
    return credential, pin


def digest(namespace, value):
    return salted_hmac(f"electraguard.{namespace}", value, algorithm="sha256").hexdigest()


def locked_throttle(namespace, value):
    # Code lockouts survive application secret rotation. IP keys remain keyed.
    key = sha256(f"code:{value}".encode()).hexdigest() if namespace == "code" else digest(namespace, value)
    row, _ = AuthThrottle.objects.select_for_update().get_or_create(key=key)
    return row


def _is_trusted_proxy(peer):
    if not peer:
        return False
    try:
        addr = ip_address(peer)
    except ValueError:
        return False
    for entry in getattr(settings, "AUTH_TRUSTED_PROXY_IPS", ()):
        if isinstance(entry, str):
            try:
                if "/" in entry:
                    if addr in ip_network(entry, strict=False):
                        return True
                elif addr == ip_address(entry):
                    return True
            except ValueError:
                continue
        elif hasattr(entry, "network_address") and addr in entry:
            return True
    return False


def client_address(request):
    peer = (request.META.get("REMOTE_ADDR") or "").strip()
    address = peer or "unknown"
    if _is_trusted_proxy(peer):
        # The trusted ingress overwrites this header; take the first valid IP.
        forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
        if forwarded:
            try:
                address = str(ip_address(forwarded))
            except ValueError:
                pass
    return address


@transaction.atomic
def rate_limit(namespace, address, limit, seconds):
    row = locked_throttle(namespace, address)
    now = timezone.now().timestamp()
    row.attempts = [timestamp for timestamp in row.attempts if timestamp > now - seconds]
    if len(row.attempts) >= limit:
        return max(1, ceil(seconds - now + row.attempts[0]))
    row.attempts.append(now)
    row.save(update_fields=["attempts", "updated_at"])
    return None


def too_simple(pin):
    return len(set(pin)) == 1 or any(
        all((int(right) - int(left)) % 10 == step for left, right in zip(pin, pin[1:]))
        for step in (1, 9)
    )
