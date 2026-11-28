// Builds the staff reports map's state outlines from Nigeria's official boundary data.
// States only, on purpose: the map never draws anything finer than a state (data/maps/SOURCE.md).
//
//   npm run maps:build          (reads data/maps/raw/, writes public/maps/)
//
// Build time only: mapshaper cleans and simplifies the outlines, d3-geo projects them once into
// SVG path strings. Neither ships to the browser. data/maps/SOURCE.md says where the raw files
// come from, their licence and the attribution line printed under the map.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import mapshaper from "mapshaper";
import { geoArea, geoMercator, geoPath } from "d3-geo";

const here = dirname(fileURLToPath(import.meta.url));
const frontend = join(here, "..", "..");
const repo = join(frontend, "..");
const raw = join(repo, "data", "maps", "raw");
const out = join(frontend, "public", "maps");
const ADM1 = join(raw, "geoBoundaries-NGA-ADM1_simplified.geojson");
const VERSION = "geoBoundaries gbOpen NGA ADM1, GRID3 2022";
const ATTRIBUTION = "Boundaries: GRID3 via geoBoundaries (CC BY 4.0).";
const BOX = { w: 1000, h: 820, pad: 12 };
const BUDGET = { states: 25 * 1024 };

for (const file of [ADM1]) {
  if (!existsSync(file)) {
    console.error(`Missing ${file}. See data/maps/SOURCE.md for where to download it.`);
    process.exit(1);
  }
}

/** Runs mapshaper on one GeoJSON string and returns the cleaned, simplified collection. */
async function simplify(text, percent) {
  const result = await mapshaper.applyCommands(
    `-i in.json -clean -simplify ${percent}% keep-shapes -filter-fields shapeName,shapeISO,shapeID -o out.json format=geojson precision=0.0001`,
    { "in.json": text },
  );
  return JSON.parse(result["out.json"]);
}

/** d3-geo wants clockwise outer rings; files written for the web often use the opposite. */
function rewind(feature) {
  if (geoArea(feature) <= 2 * Math.PI) return feature;
  const flip = (poly) => poly.map((ring) => [...ring].reverse());
  const g = feature.geometry;
  const geometry = g.type === "Polygon" ? { ...g, coordinates: flip(g.coordinates) } : { ...g, coordinates: g.coordinates.map(flip) };
  return { ...feature, geometry };
}

function projectTo(collection) {
  const projection = geoMercator().fitExtent(
    [
      [BOX.pad, BOX.pad],
      [BOX.w - BOX.pad, BOX.h - BOX.pad],
    ],
    collection,
  );
  return geoPath(projection).digits(1);
}

const round = (n) => Math.round(n * 10) / 10;

function write(name, data, budget) {
  const text = JSON.stringify(data);
  writeFileSync(join(out, name), text);
  const gz = gzipSync(text, { level: 9 }).length;
  const ok = gz <= budget;
  console.log(`${ok ? "ok  " : "OVER"} ${name.padEnd(20)} ${(text.length / 1024).toFixed(1).padStart(7)} KB raw  ${(gz / 1024).toFixed(1).padStart(6)} KB gzip`);
  return ok;
}

mkdirSync(out, { recursive: true });
const states = (await simplify(readFileSync(ADM1, "utf8"), 15)).features.map(rewind);
if (states.length !== 37) throw new Error(`expected 37 states, got ${states.length}`);

// The two-letter state code our area releases use is the ISO 3166-2 suffix (NG-KN -> KN).
const code = (f) => {
  const iso = String(f.properties.shapeISO ?? "");
  if (!/^NG-[A-Z]{2}$/.test(iso)) throw new Error(`state without an ISO code: ${f.properties.shapeName}`);
  return iso.slice(3);
};

const statePath = projectTo({ type: "FeatureCollection", features: states });
const ok = write(
  "ng-states.json",
  {
    version: VERSION,
    attribution: ATTRIBUTION,
    viewBox: `0 0 ${BOX.w} ${BOX.h}`,
    states: states
      .map((f) => ({ code: code(f), name: f.properties.shapeName, d: statePath(f), labelAt: statePath.centroid(f).map(round) }))
      .sort((a, b) => a.code.localeCompare(b.code)),
  },
  BUDGET.states,
);

if (!ok) {
  console.error("A file is over its size budget.");
  process.exit(1);
}
