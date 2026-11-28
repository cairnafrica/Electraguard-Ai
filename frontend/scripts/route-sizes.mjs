// Route size report: gzip size of the JavaScript each page loads on its first visit.
//
//   node scripts/route-sizes.mjs [--chunks] [routes...]     (after `next build`)
//
// For every page it reads the build's client reference manifest, takes every chunk its client
// components need plus the framework's root chunks, and adds up their gzip sizes. Lazily
// imported chunks (import() after load) are not counted, because the page does not wait for them.
import { readFileSync, readdirSync, statSync, existsSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { gzipSync } from "node:zlib";

const next = join(process.cwd(), ".next");
const root = JSON.parse(readFileSync(join(next, "build-manifest.json"), "utf8")).rootMainFiles;
const gz = new Map();
const size = (file) => {
  if (!gz.has(file)) gz.set(file, gzipSync(readFileSync(join(next, file)), { level: 9 }).length);
  return gz.get(file);
};

function manifests(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) out.push(...manifests(path));
    else if (name === "page_client-reference-manifest.js") out.push(path);
  }
  return out;
}

const showChunks = process.argv.includes("--chunks");
const want = process.argv.slice(2).filter((a) => a !== "--chunks");
const rows = [];
for (const file of manifests(join(next, "server", "app"))) {
  const route =
    "/" +
    relative(join(next, "server", "app"), file)
      .split(sep)
      .slice(0, -1)
      .filter((part) => !part.startsWith("("))
      .join("/");
  if (want.length && !want.includes(route)) continue;
  const text = readFileSync(file, "utf8");
  const json = JSON.parse(text.slice(text.indexOf("={") + 1).replace(/;\s*$/, ""));
  const chunks = new Set(root);
  for (const mod of Object.values(json.clientModules ?? {})) {
    for (const c of mod.chunks ?? []) if (typeof c === "string" && c.endsWith(".js")) chunks.add(c.replace(/^\/_next\//, ""));
  }
  let total = 0;
  for (const c of chunks) if (existsSync(join(next, c))) total += size(c);
  rows.push({ route, kb: total / 1024, chunks: chunks.size, files: [...chunks].sort() });
}
rows.sort((a, b) => a.route.localeCompare(b.route));
for (const r of rows) {
  console.log(`${r.route.padEnd(48)} ${r.kb.toFixed(1).padStart(7)} KB  (${r.chunks} chunks)`);
  if (showChunks) for (const f of r.files) console.log(`    ${f}`);
}
