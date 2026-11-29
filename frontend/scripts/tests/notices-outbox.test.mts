import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { registerHooks } from "node:module";
import { beforeEach, test } from "node:test";
import { fileURLToPath } from "node:url";

registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier.startsWith(".") && !/\.[a-z]+$/i.test(specifier) && context.parentURL?.startsWith("file:")) {
      const candidate = new URL(`${specifier}.ts`, context.parentURL);
      if (existsSync(fileURLToPath(candidate))) {
        return { url: candidate.href, shortCircuit: true };
      }
    }
    return nextResolve(specifier, context);
  },
});

const store = new Map<string, string>();
Object.defineProperty(globalThis, "localStorage", {
  value: {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => store.set(k, v),
    removeItem: (k: string) => store.delete(k),
  },
  configurable: true,
});
Object.defineProperty(globalThis, "navigator", {
  value: { onLine: true },
  configurable: true,
});
Object.defineProperty(globalThis, "window", {
  value: globalThis,
  configurable: true,
});
Object.defineProperty(globalThis, "document", {
  value: { cookie: "csrftoken=test-token" },
  configurable: true,
});

const { answerNotice, flushNoticeAnswers } = await import("../../lib/outbox/notices.ts");

function readRows(owner: string): Array<{ notice_id: string; state: string }> {
  const raw = JSON.parse(store.get("eg.noticeAnswers.v1") ?? "[]") as Array<{ owner: string; notice_id: string; state: string }>;
  return raw.filter((r) => r.owner === owner);
}

function mockFetch(status: number, body: unknown) {
  globalThis.fetch = (async () =>
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    })) as typeof fetch;
}

beforeEach(() => {
  store.clear();
});

async function waitSettled(owner: string) {
  for (let i = 0; i < 40; i++) {
    const rows = readRows(owner);
    if (rows.length > 0 && rows[0].state !== "sending") return rows;
    await new Promise((r) => setTimeout(r, 5));
  }
  return readRows(owner);
}

test("403 csrf_failed keeps the queued answer for retry", async () => {
  mockFetch(403, { error: { code: "csrf_failed", message: "CSRF check failed." } });
  answerNotice("OBS-1", "notice-1", "yes");
  const rows = await waitSettled("OBS-1");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].state, "queued");
});

test("403 out_of_scope settles the queued answer as expired", async () => {
  mockFetch(403, { error: { code: "out_of_scope", message: "Notice is outside your area." } });
  answerNotice("OBS-2", "notice-2", "no");
  const rows = await waitSettled("OBS-2");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].state, "expired");
});

test("network error keeps the queued answer for retry", async () => {
  globalThis.fetch = (async () => {
    throw new TypeError("Failed to fetch");
  }) as typeof fetch;
  answerNotice("OBS-3", "notice-3", "not_seen");
  const rows = await waitSettled("OBS-3");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].state, "queued");
});
