/**
 * Places on the phone only. Nothing in this module sends or stores a position:
 * callers use a position once (to suggest polling units, or to compare a photo
 * with the chosen unit) and keep only the answer.
 */
import type { StateAreasResponse } from "../api/types";

export type Point = readonly [number, number];
export type PlaceCheck = "at_unit" | "nearby" | "far" | "no_location";
export type TimeCheck = "same_day" | "other_day" | "no_time";

/** What the phone learned from a photo before removing its metadata. Never a position. */
export type PhotoCheck = {
  /** The polling unit the place answer was worked out for. */
  unit: string | null;
  /** null when that unit has no known position. */
  place: PlaceCheck | null;
  /** Day the camera says the photo was taken, YYYY-MM-DD in West Africa Time; null when it does not say. */
  taken_day: string | null;
};

export const AT_UNIT_KM = 1;
export const NEARBY_KM = 5;
/** Further than this from every unit we know, suggestions would only mislead. */
export const SUGGEST_LIMIT_KM = 25;

export function distanceKm(a: Point, b: Point): number {
  const rad = Math.PI / 180;
  const dLat = (b[0] - a[0]) * rad;
  const dLng = (b[1] - a[1]) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLng / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function placeBand(km: number): Exclude<PlaceCheck, "no_location"> {
  return km <= AT_UNIT_KM ? "at_unit" : km <= NEARBY_KM ? "nearby" : "far";
}

export type NearbyUnit = {
  state_code: string;
  lga_code: string;
  ward_code: string;
  code: string;
  name: string;
  ward_name: string;
  lga_name: string;
  km: number;
};

/** The units of one state with a position, nearest first. */
export function nearestUnits(state: StateAreasResponse, point: Point, limit = 3): NearbyUnit[] {
  const found: NearbyUnit[] = [];
  for (const lga of state.lgas) {
    for (const ward of lga.wards) {
      const positions = ward.positions;
      if (!positions) continue;
      ward.units.forEach(([code, name], i) => {
        const at = positions[i];
        if (!at) return;
        found.push({
          state_code: state.state_code, lga_code: lga.lga_code, ward_code: ward.ward_code,
          code, name, ward_name: ward.name, lga_name: lga.name, km: distanceKm(point, at),
        });
      });
    }
  }
  return found.sort((a, b) => a.km - b.km).slice(0, limit);
}

/** The state whose centre is nearest, from the index (no state lists needed). */
export function nearestState<T extends { state_code: string; center?: [number, number] }>(states: T[], point: Point): T | null {
  let best: T | null = null;
  let bestKm = Infinity;
  for (const state of states) {
    if (!state.center) continue;
    const km = distanceKm(point, state.center);
    if (km < bestKm) {
      best = state;
      bestKm = km;
    }
  }
  return best;
}

export function unitPosition(state: StateAreasResponse | undefined, code: string | null): Point | null {
  if (!state || !code) return null;
  for (const lga of state.lgas) {
    for (const ward of lga.wards) {
      const i = ward.units.findIndex(([unit]) => unit === code);
      if (i >= 0) return ward.positions?.[i] ?? null;
    }
  }
  return null;
}

/* ---------- Photo metadata (EXIF), read on the phone ---------- */

export type PhotoMetadata = { position: Point | null; taken_day: string | null };

/** Position and day from a JPEG's EXIF block. Never throws; anything unreadable is null. */
export function readPhotoMetadata(buffer: ArrayBuffer): PhotoMetadata {
  const none: PhotoMetadata = { position: null, taken_day: null };
  try {
    const view = new DataView(buffer);
    if (view.byteLength < 4 || view.getUint16(0) !== 0xffd8) return none;
    let offset = 2;
    while (offset + 4 <= view.byteLength) {
      const marker = view.getUint16(offset);
      const size = view.getUint16(offset + 2);
      if ((marker & 0xff00) !== 0xff00 || marker === 0xffda) return none;
      // APP1 "Exif\0\0"
      if (marker === 0xffe1 && view.getUint32(offset + 4) === 0x45786966) return readTiff(view, offset + 10);
      offset += 2 + size;
    }
  } catch {
    /* a broken header just means no answer */
  }
  return none;
}

function readTiff(view: DataView, start: number): PhotoMetadata {
  const little = view.getUint16(start) === 0x4949;
  const u16 = (at: number) => view.getUint16(start + at, little);
  const u32 = (at: number) => view.getUint32(start + at, little);
  type Entry = { type: number; count: number; valueAt: number };
  const ifd = (at: number): Map<number, Entry> => {
    const entries = new Map<number, Entry>();
    const count = u16(at);
    for (let i = 0; i < count; i++) {
      const e = at + 2 + i * 12;
      const type = u16(e + 2);
      const n = u32(e + 4);
      const bytes = n * ({ 1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8 } as Record<number, number>)[type];
      entries.set(u16(e), { type, count: n, valueAt: bytes <= 4 ? e + 8 : u32(e + 8) });
    }
    return entries;
  };
  const ascii = (entry?: Entry) => {
    if (!entry || entry.type !== 2) return null;
    let text = "";
    for (let i = 0; i < entry.count; i++) {
      const c = view.getUint8(start + entry.valueAt + i);
      if (c === 0) break;
      text += String.fromCharCode(c);
    }
    return text;
  };
  const rationals = (entry?: Entry) => {
    if (!entry || entry.type !== 5 || entry.count < 3) return null;
    const out: number[] = [];
    for (let i = 0; i < 3; i++) {
      const den = u32(entry.valueAt + i * 8 + 4);
      out.push(den ? u32(entry.valueAt + i * 8) / den : NaN);
    }
    return out.some(Number.isNaN) ? null : out[0] + out[1] / 60 + out[2] / 3600;
  };

  const root = ifd(u32(4));
  let position: Point | null = null;
  const gpsAt = root.get(0x8825);
  if (gpsAt) {
    const gps = ifd(u32(gpsAt.valueAt));
    const lat = rationals(gps.get(2));
    const lng = rationals(gps.get(4));
    if (lat !== null && lng !== null && (lat !== 0 || lng !== 0) && lat <= 90 && lng <= 180) {
      position = [ascii(gps.get(1)) === "S" ? -lat : lat, ascii(gps.get(3)) === "W" ? -lng : lng];
    }
  }
  const exifAt = root.get(0x8769);
  const stamp = (exifAt ? ascii(ifd(u32(exifAt.valueAt)).get(0x9003)) : null) ?? ascii(root.get(0x0132));
  // Cameras write local time without a zone; in Nigeria that is West Africa Time, so the date part is the day.
  const match = stamp?.match(/^(\d{4}):(\d{2}):(\d{2}) /);
  return { position, taken_day: match ? `${match[1]}-${match[2]}-${match[3]}` : null };
}

/** The answer kept for a photo: a band for the chosen unit and the day it was taken. */
export function photoCheck(meta: PhotoMetadata, unit: string | null, unitAt: Point | null): PhotoCheck {
  const place: PlaceCheck | null = !unitAt ? null : meta.position ? placeBand(distanceKm(meta.position, unitAt)) : "no_location";
  return { unit, place, taken_day: meta.taken_day };
}

/** What MED-01 carries for a photo, given the report as it is being sent. */
export function photoCheckFields(check: PhotoCheck | undefined, unit: string | null, occurredAt: string | null | undefined): { place_check?: PlaceCheck; time_check?: TimeCheck } {
  if (!check) return {};
  const fields: { place_check?: PlaceCheck; time_check?: TimeCheck } = {};
  if (check.place && unit && check.unit === unit) fields.place_check = check.place;
  const day = watDay(occurredAt);
  if (day) fields.time_check = !check.taken_day ? "no_time" : check.taken_day === day ? "same_day" : "other_day";
  return fields;
}

function watDay(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return null;
  return new Date(at.getTime() + 3600_000).toISOString().slice(0, 10);
}
