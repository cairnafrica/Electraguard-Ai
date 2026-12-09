"""Exercise synthetic observer reports and private photo uploads on loopback.

The client stands in for the deployment gateway in front of Gunicorn: it sends the
public host name, the forwarded protocol, a distinct client address per observer
and the origin header that Django checks on HTTPS writes. Like the gateway, it
opens a new connection to Gunicorn for every request.

Signing in costs about a second of password hashing per observer, so it is not
part of the report measurement. Every observer signs in first, then all of them
start reporting together, the statistics restart and the run ends after
LOAD_WINDOW seconds (default 120), so every profile measures the same duration.
Sign-in load is measured by signin_rate.py.

The server allows an observer 30 new uploads an hour, so the wait between
reports keeps one observer under that limit for a window of up to 180 seconds.
This pace is far faster than a real observer, who files a few reports a day:
one simulated observer stands for many real ones.
"""

import hashlib
import itertools
import os
from collections import deque
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import gevent.event
import requests
from locust import HttpUser, between, events, task
from locust.exception import StopUser
from PIL import Image

HOST = os.environ.get("LOAD_HOST", "http://127.0.0.1:8131")
PUBLIC_HOST = os.environ.get("LOAD_PUBLIC_HOST", "loadtest.invalid")
WINDOW_SECONDS = float(os.environ.get("LOAD_WINDOW", "120"))
API = "/api/v1"
CARDS = deque(
    line.split()
    for line in Path(os.environ.get("LOAD_CARDS", ".c13-local/cards.txt")).read_text().splitlines()
    if line.strip()
)
CLIENT_NUMBERS = itertools.count(1)

# Synthetic noise gives a realistic payload without using a real photo.
image = Image.effect_noise((960, 720), 32).convert("RGB")
buffer = BytesIO()
image.save(buffer, format="JPEG", quality=83)
PHOTO = buffer.getvalue()
PHOTO_DIGEST = hashlib.sha256(PHOTO).hexdigest()

observers_ready = 0
all_ready = gevent.event.Event()


def observer_ready(environment):
    """Release every observer when the last one has finished signing in, then restart the statistics."""
    global observers_ready
    observers_ready += 1
    if observers_ready >= environment.runner.target_user_count:
        environment.stats.reset_all()
        gevent.spawn_later(WINDOW_SECONDS, environment.runner.quit)
        all_ready.set()


def accept_cookies_over_http(cookies):
    # The gateway terminates HTTPS, so Django marks its cookies Secure. This client
    # talks plain HTTP to Gunicorn and must still send them back.
    for cookie in cookies:
        cookie.secure = False


class Observer(HttpUser):
    host = HOST
    wait_time = between(4, 8)

    def on_start(self):
        if not self.host.startswith("http://127.0.0.1:"):
            raise ValueError("Use an isolated loopback server")
        if not CARDS:
            raise ValueError("Issue at least one unused observer card per user")
        number = next(CLIENT_NUMBERS)
        self.gateway_headers = {
            "Connection": "close",
            "Host": PUBLIC_HOST,
            "Origin": f"https://{PUBLIC_HOST}",
            "X-Forwarded-Proto": "https",
            "X-Forwarded-For": f"10.{number >> 8 & 255}.{number & 255}.1",
        }
        try:
            self.sign_in(*CARDS.popleft())
        except (requests.RequestException, KeyError, ValueError) as error:
            self.environment.events.request.fire(
                request_type="SETUP", name="Sign in", response_time=0, response_length=0, exception=error,
            )
            raise StopUser()
        finally:
            observer_ready(self.environment)
        all_ready.wait()

    def sign_in(self, code, setup_pin):
        session = requests.Session()
        session.headers.update(self.gateway_headers)

        token = session.get(HOST + API + "/auth/csrf", timeout=60)
        token.raise_for_status()
        accept_cookies_over_http(session.cookies)

        def post(path, body):
            response = session.post(
                HOST + API + path, json=body, timeout=60, allow_redirects=False,
                headers={"X-CSRFToken": token.json()["csrf_token"], "Idempotency-Key": str(uuid4())},
            )
            accept_cookies_over_http(session.cookies)
            response.raise_for_status()
            return response.json()

        setup = post("/auth/observer/sign-in", {"code": code, "pin": setup_pin})
        pin = "482605" if setup_pin[:6] != "482605" else "593716"
        post("/auth/observer/pin", {"setup_token": setup["setup_token"], "new_pin": pin})
        self.client.cookies.update(session.cookies)
        self.refresh_csrf()

    def refresh_csrf(self):
        token = self.request("GET", "/auth/csrf", 200, "CSRF")
        if token is None:
            raise StopUser()
        self.csrf = token["csrf_token"]

    def request(self, method, path, status, name, *, headers=None, **kwargs):
        with self.client.request(
            method, API + path, name=name, headers=dict(self.gateway_headers, **(headers or {})),
            timeout=15, allow_redirects=False, catch_response=True, **kwargs,
        ) as response:
            accept_cookies_over_http(self.client.cookies)
            if response.status_code != status:
                response.failure(f"Expected {status}, got {response.status_code}")
                return None
            try:
                return response.json()
            except ValueError:
                response.failure("Expected JSON")
                return None

    def write(self, method, path, status, name, **kwargs):
        headers = dict(kwargs.pop("headers", {}), **{"X-CSRFToken": self.csrf})
        if method == "POST":
            headers["Idempotency-Key"] = str(uuid4())
        return self.request(method, path, status, name, headers=headers, **kwargs)

    @task
    def report_with_photo(self):
        now = datetime.now(timezone.utc).isoformat()
        report = self.write("POST", "/reports", 201, "Create report", json={
            "kind": "incident", "language": "en", "occurred_at": now,
            "place": {"polling_unit_code": "SYN-KN-01-01-001", "ward_code": "SYN-KN-01-01"},
            "category_observer": "access_barrier", "access_barrier_details": ["steps_no_ramp"],
            "danger_now": False, "firsthand": True, "description": "Synthetic load observation.",
            "input_method": "typed", "device_saved_at": now,
        })
        if report is None:
            return
        created = self.write("POST", f"/reports/{report['id']}/uploads", 201, "Start photo", json={
            "kind": "photo", "purpose": "evidence", "content_type": "image/jpeg",
            "size_bytes": len(PHOTO), "sha256": PHOTO_DIGEST,
            "client_attachment_id": str(uuid4()), "blur_faces": False,
        })
        if created is None:
            return
        upload = created["upload"]
        path = f"/uploads/{upload['id']}"
        for offset in range(0, len(PHOTO), upload["chunk_bytes"]):
            chunk = PHOTO[offset:offset + upload["chunk_bytes"]]
            received = self.write("PATCH", path, 200, "Send photo chunk", data=chunk, headers={
                "Content-Type": "application/offset+octet-stream", "Upload-Offset": str(offset),
            })
            if received is None:
                return
        self.write("POST", path + "/complete", 201, "Complete photo", json={})
