// Builds the staff reports map's outline files from Nigeria's official boundary data.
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
import { geoArea, geoCentroid, geoContains, geoMercator, geoPath } from "d3-geo";

const here = dirname(fileURLToPath(import.meta.url));
const frontend = join(here, "..", "..");
const repo = join(frontend, "..");
const raw = join(repo, "data", "maps", "raw");
const out = join(frontend, "public", "maps");
const ADM1 = join(raw, "geoBoundaries-NGA-ADM1_simplified.geojson");
const ADM2 = join(raw, "geoBoundaries-NGA-ADM2_simplified.geojson");
const VERSION = "geoBoundaries gbOpen NGA ADM1/ADM2, GRID3 2022 (2024 update)";
const ATTRIBUTION = "Boundaries: GRID3 via geoBoundaries (CC BY 4.0).";
const BOX = { w: 1000, h: 820, pad: 12 };
const BUDGET = { states: 25 * 1024, lgaFile: 12 * 1024 };

for (const file of [ADM1, ADM2]) {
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
const lgas = (await simplify(readFileSync(ADM2, "utf8"), 12)).features.map(rewind);
if (states.length !== 37) throw new Error(`expected 37 states, got ${states.length}`);
if (lgas.length !== 774) throw new Error(`expected 774 LGAs, got ${lgas.length}`);

// The two-letter state code our area releases use is the ISO 3166-2 suffix (NG-KN -> KN).
const code = (f) => {
  const iso = String(f.properties.shapeISO ?? "");
  if (!/^NG-[A-Z]{2}$/.test(iso)) throw new Error(`state without an ISO code: ${f.properties.shapeName}`);
  return iso.slice(3);
};

const crosswalkFile = join(repo, "data", "maps", "lga-crosswalk.json");
const crosswalk = existsSync(crosswalkFile) ? JSON.parse(readFileSync(crosswalkFile, "utf8")) : {};

const statePath = projectTo({ type: "FeatureCollection", features: states });
let ok = write(
  "ng-states.json",
  {
    version: VERSION,
    attribution: ATTRIBUTION,
    viewBox: `0 0 ${BOX.w} ${BOX.h}`,
    // area-release lga_code -> boundary id. Empty until an official area release is imported;
    // the map stays at state level for any state whose LGAs are not all listed here.
    lgaCrosswalk: crosswalk,
    states: states
      .map((f) => ({ code: code(f), name: f.properties.shapeName, d: statePath(f), labelAt: statePath.centroid(f).map(round) }))
      .sort((a, b) => a.code.localeCompare(b.code)),
  },
  BUDGET.states,
);

// Each LGA belongs to the state that contains its centre.
const byState = new Map(states.map((s) => [code(s), []]));
const unplaced = [];
for (const lga of lgas) {
  const centre = geoCentroid(lga);
  const home = states.find((s) => geoContains(s, centre));
  if (home) byState.get(code(home)).push(lga);
  else unplaced.push(lga.properties.shapeName);
}
if (unplaced.length) {
  // Coastal LGAs whose centre falls in water after simplifying: put them in the nearest state.
  for (const name of unplaced) {
    const lga = lgas.find((l) => l.properties.shapeName === name);
    const [x, y] = geoCentroid(lga);
    let best = null;
    for (const s of states) {
      const [sx, sy] = geoCentroid(s);
      const d = (sx - x) ** 2 + (sy - y) ** 2;
      if (!best || d < best.d) best = { s, d };
    }
    byState.get(code(best.s)).push(lga);
  }
  console.log(`placed ${unplaced.length} coastal LGA(s) by nearest state centre: ${unplaced.join(", ")}`);
}
let total = 0;
for (const [stateCode, list] of byState) {
  total += list.length;
  const path = projectTo({ type: "FeatureCollection", features: list });
  ok =
    write(
      `ng-lga-${stateCode}.json`,
      {
        state: stateCode,
        viewBox: `0 0 ${BOX.w} ${BOX.h}`,
        lgas: list.map((f) => ({ boundaryId: f.properties.shapeID, name: f.properties.shapeName, d: path(f) })).sort((a, b) => a.name.localeCompare(b.name)),
      },
      BUDGET.lgaFile,
    ) && ok;
}
console.log(`${total} LGAs in ${byState.size} state files`);
if (!ok) {
  console.error("A file is over its size budget.");
  process.exit(1);
}
