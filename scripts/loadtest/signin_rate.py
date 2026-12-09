"""Measure observer sign-in throughput against one isolated loopback server.

First sign-in sends the eight-digit setup PIN and then chooses a six-digit PIN.
A returning observer sends the six-digit PIN once. Both are measured with a fixed
number of simultaneous clients and one fresh card per observer.
"""

import argparse
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

API = "/api/v1"
PUBLIC_HOST = os.environ.get("LOAD_PUBLIC_HOST", "loadtest.invalid")
NEW_PIN = "482605"


def sign_in_steps(host, number, code, pin, new_pin=None):
    """Return the seconds each request took, in order."""
    session = requests.Session()
    session.headers.update({
        "Connection": "close",
        "Host": PUBLIC_HOST,
        "Origin": f"https://{PUBLIC_HOST}",
        "X-Forwarded-Proto": "https",
        "X-Forwarded-For": f"10.{number >> 8 & 255}.{number & 255}.1",
    })
    token = session.get(host + API + "/auth/csrf", timeout=120).json()["csrf_token"]
    for cookie in session.cookies:
        cookie.secure = False
    headers = {"X-CSRFToken": token}
    durations = []

    def post(path, body):
        started = time.perf_counter()
        response = session.post(host + API + path, json=body, headers=headers, timeout=120)
        durations.append(time.perf_counter() - started)
        response.raise_for_status()
        return response.json()

    reply = post("/auth/observer/sign-in", {"code": code, "pin": pin})
    if new_pin:
        post("/auth/observer/pin", {"setup_token": reply["setup_token"], "new_pin": new_pin})
    return durations


def measure(label, host, clients, jobs):
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=clients) as pool:
        results = list(pool.map(lambda job: sign_in_steps(host, *job), jobs))
    elapsed = time.perf_counter() - started
    totals = sorted(sum(steps) for steps in results)
    print(
        f"{label}: {len(results)} sign-ins in {elapsed:.1f} s = {len(results) / elapsed:.2f}/s, "
        f"median {statistics.median(totals):.2f} s, p95 {totals[int(len(totals) * 0.95) - 1]:.2f} s "
        f"({clients} simultaneous clients)"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cards", type=Path, required=True, help="file of 'code setup-pin' lines")
    parser.add_argument("--host", default="http://127.0.0.1:8131")
    parser.add_argument("--clients", type=int, default=16)
    args = parser.parse_args()
    if not args.host.startswith("http://127.0.0.1:"):
        parser.error("use an isolated loopback server")
    cards = [line.split() for line in args.cards.read_text().splitlines() if line.strip()]
    first = [(number, code, pin, NEW_PIN) for number, (code, pin) in enumerate(cards, 1)]
    returning = [(number, code, NEW_PIN) for number, code, _, _ in first]
    measure("First sign-in (setup PIN, then new PIN)", args.host, args.clients, first)
    measure("Returning sign-in (six-digit PIN)", args.host, args.clients, returning)


if __name__ == "__main__":
    main()
