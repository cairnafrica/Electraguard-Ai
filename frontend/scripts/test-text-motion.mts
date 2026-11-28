// Tests for the home page text motion: the word splitter, the receipt pattern and the message keys.
// Run: node --test scripts/test-text-motion.mts   (npm run test:text-motion)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { isAsciiCode, splitWords } from "../app/(public)/_components/landing/text-motion/splitWords.ts";

const root = join(import.meta.dirname, "..");
const locales = ["en", "pcm", "ha", "yo", "ig"];
const messages = (l: string) => JSON.parse(readFileSync(join(root, "messages", `${l}.json`), "utf8"));
const joined = (pieces: ReturnType<typeof splitWords>) => pieces.map((p) => p.text).join("");
const words = (text: string) => splitWords(text).filter((p) => !p.space).map((p) => p.text);

test("Yoruba keeps every mark on its letter, precomposed or combining", () => {
  const text = "Ṣé o rí ìṣòro?";
  assert.equal(joined(splitWords(text)), text);
  assert.deepEqual(words(text), ["Ṣé", "o", "rí", "ìṣòro?"]);
  const nfd = text.normalize("NFD");
  assert.equal(joined(splitWords(nfd)), nfd);
  assert.deepEqual(words(nfd), ["Ṣé", "o", "rí", "ìṣòro?"].map((w) => w.normalize("NFD")));
});

test("Hausa keeps hooked letters and punctuation", () => {
  assert.deepEqual(words("Ka ga matsala?"), ["Ka", "ga", "matsala?"]);
  const hook = "Ƙwararren mai dubawa ɗaya, ɓoye";
  assert.equal(joined(splitWords(hook)), hook);
  assert.deepEqual(words(hook), ["Ƙwararren", "mai", "dubawa", "ɗaya,", "ɓoye"]);
});

test("hyphens and apostrophes stay inside words; no-break spaces do not split", () => {
  assert.deepEqual(words("kóòdù ìwé-ẹ̀rí gbà"), ["kóòdù", "ìwé-ẹ̀rí", "gbà"]);
  assert.deepEqual(words("Ịkọ n'ebe ntuli aka"), ["Ịkọ", "n'ebe", "ntuli", "aka"]);
  assert.deepEqual(words("a b c d e f"), ["a b", "c d", "e f"]);
  assert.deepEqual(splitWords("  two  words "), [
    { text: "  ", space: true },
    { text: "two", space: false },
    { text: "  ", space: true },
    { text: "words", space: false },
    { text: " ", space: true },
  ]);
});

test("every split heading in every language joins back to itself and never cuts a word", () => {
  for (const l of locales) {
    const m = messages(l);
    for (const text of [m.p02.how.title, m.p02.ways.title, m.p08.homeCard.title, m.p02.help.title, m.p02.results.title]) {
      assert.equal(typeof text, "string", `${l}: heading present`);
      const pieces = splitWords(text);
      assert.equal(joined(pieces), text, `${l}: ${text}`);
      assert.deepEqual(words(text), text.split(/ +/).filter(Boolean), `${l}: ${text}`);
    }
  }
});

test("only ASCII codes may animate letter by letter", () => {
  assert.equal(isAsciiCode("*347*88#"), true);
  assert.equal(isAsciiCode("EG-XXXX-XXXX"), true);
  assert.equal(isAsciiCode("ṣé"), false);
  assert.equal(isAsciiCode(""), false);
});

test("the basic-phone sentence names the USSD code once in every language", () => {
  for (const l of locales) {
    const text: string = messages(l).p02.basicPhone;
    assert.equal(text.split("{ussd}").length, 2, `${l}: ${text}`);
  }
});

test("the receipt pattern can never be a real code", () => {
  const src = readFileSync(join(root, "app/(public)/_lib/public.ts"), "utf8").replace(/\r\n/g, "\n");
  const pattern = src.match(/RECEIPT_CODE_PATTERN = "([^"]+)"/)?.[1];
  assert.equal(pattern, "EG-XXXX-XXXX");
  // same rules as normaliseReceiptCode: alphabet 0-9 A-H J K M N P-T V-Z, check symbol over the first seven
  const ALPHABET = src.match(/ALPHABET = "([^"]+)"/)?.[1];
  assert.ok(ALPHABET);
  const body = pattern!.replace(/-/g, "").slice(2);
  let sum = 0;
  for (let i = 0; i < 7; i++) sum += (i + 1) * ALPHABET!.indexOf(body[i]);
  assert.notEqual(ALPHABET![sum % 31], body[7]);
});

test("the underlined phrase ends the headline and each key phrase is inside its sentence, in all five languages", () => {
  for (const l of locales) {
    const m = messages(l);
    const extra = JSON.parse(readFileSync(join(root, "messages-extra", "home", `${l}.json`), "utf8"));
    const emphasis = extra.p02.headingEmphasis;
    assert.ok(emphasis && m.p02.heading.endsWith(emphasis), `${l} emphasis`);
    assert.ok(emphasis.length < m.p02.heading.length, `${l} emphasis is only part of the headline`);
    for (let n = 1; n <= 6; n++) {
      const { body } = m.p02.how.panels[n];
      const { key } = extra.p02.how.panels[n];
      assert.ok(key && body.includes(key), `${l} panel ${n}`);
      assert.equal(body.indexOf(key), body.lastIndexOf(key), `${l} panel ${n}: the phrase appears once`);
    }
  }
});
