// Every key in messages/en.json must exist in pcm, ha, yo and ig, and the reverse, and no value
// in any language may carry a placeholder marker. The same holds for every set in a subfolder
// (messages-extra/staff/*.json, messages-extra/home/*.json): text loaded only by the pages that use it, so it
// never grows the English fallback that every page bundles.
// Run: node scripts/check-message-keys.ts
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const dir = join(import.meta.dirname, "..", "messages");
const locales = ["en", "pcm", "ha", "yo", "ig"];

function flatten(value: unknown, prefix = "", out: Set<string> = new Set()): Set<string> {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    for (const [key, child] of Object.entries(value)) {
      if (key.startsWith("_")) continue;
      flatten(child, prefix ? `${prefix}.${key}` : key, out);
    }
  } else {
    out.add(prefix);
  }
  return out;
}

// Draft or filler text must never ship: "[HA draft] ...", TODO, TBD, lorem ipsum.
const placeholder = /\[(?:[A-Z]{2,4}) draft\]|\bTODO\b|\bTBD\b|lorem ipsum/i;

function strings(value: unknown, path: string, out: Array<[string, string]> = []) {
  if (typeof value === "string") out.push([path, value]);
  else if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) strings(child, path ? `${path}.${key}` : key, out);
  }
  return out;
}

const extra = join(dir, "..", "messages-extra");
const sets = ["", ...(existsSync(extra) ? readdirSync(extra).filter((name) => statSync(join(extra, name)).isDirectory()).sort().map((name) => join("..", "messages-extra", name)) : [])];
const placeholders: string[] = [];
let problems = 0;
for (const set of sets) {
  const label = set ? `${set}/` : "";
  const keys = new Map<string, Set<string>>();
  for (const locale of locales) {
    const file = join(dir, set, `${locale}.json`);
    if (!existsSync(file)) {
      console.log(`missing file: messages/${label}${locale}.json`);
      problems += 1;
      keys.set(locale, new Set());
      continue;
    }
    const data = JSON.parse(readFileSync(file, "utf8"));
    keys.set(locale, flatten(data));
    for (const [path, text] of strings(data, "")) {
      if (placeholder.test(text)) placeholders.push(`  ${label}${locale}: ${path} = ${JSON.stringify(text)}`);
    }
  }
  const reference = keys.get("en")!;
  for (const locale of locales.slice(1)) {
    const own = keys.get(locale)!;
    const missing = [...reference].filter((key) => !own.has(key));
    const extra = [...own].filter((key) => !reference.has(key));
    console.log(`${label}${locale}: ${own.size} keys, ${missing.length} missing, ${extra.length} not in en`);
    for (const key of missing) console.log(`  missing in ${label}${locale}: ${key}`);
    for (const key of extra) console.log(`  only in ${label}${locale}: ${key}`);
    problems += missing.length + extra.length;
  }
  console.log(`${label}en: ${reference.size} keys`);
}

if (placeholders.length) {
  console.error(`\n${placeholders.length} placeholder value(s) found (draft marker, TODO, TBD or lorem ipsum):`);
  for (const line of placeholders) console.error(line);
}
if (problems) console.error(`\n${problems} key mismatch(es).`);
if (problems || placeholders.length) process.exit(1);
console.log("All five languages have the same keys and no placeholder values.");
