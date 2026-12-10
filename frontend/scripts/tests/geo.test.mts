import { test } from "node:test";
import assert from "node:assert/strict";
import { distanceKm, nearestState, nearestUnits, photoCheck, photoCheckFields, placeBand, readPhotoMetadata, unitPosition } from "../../lib/geo/index.ts";

// A 4×4 JPEG whose EXIF says 12.004 N, 8.594 E, taken 2026-12-12 23:10 (camera local time).
const PHOTO = "/9j/4AAQSkZJRgABAQAAAQABAAD/4QC6RXhpZgAATU0AKgAAAAgAAodpAAQAAAABAAAAJoglAAQAAAABAAAATAAAAAAAAZADAAIAAAAUAAAAOAAAAAAyMDI2OjEyOjEyIDIzOjEwOjAwAAAEAAEAAgAAAAJOAAAAAAIABQAAAAMAAACCAAMAAgAAAAJFAAAAAAQABQAAAAMAAACaAAAAAAAAAAwAAAABAAAAAAAAAAEAAABIAAAABQAAAAgAAAABAAAAIwAAAAEAAADAAAAABf/bAEMACAYGBwYFCAcHBwkJCAoMFA0MCwsMGRITDxQdGh8eHRocHCAkLicgIiwjHBwoNyksMDE0NDQfJzk9ODI8LjM0Mv/bAEMBCQkJDAsMGA0NGDIhHCEyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMv/AABEIAAQABAMBIgACEQEDEQH/xAAfAAABBQEBAQEBAQAAAAAAAAAAAQIDBAUGBwgJCgv/xAC1EAACAQMDAgQDBQUEBAAAAX0BAgMABBEFEiExQQYTUWEHInEUMoGRoQgjQrHBFVLR8CQzYnKCCQoWFxgZGiUmJygpKjQ1Njc4OTpDREVGR0hJSlNUVVZXWFlaY2RlZmdoaWpzdHV2d3h5eoOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4eLj5OXm5+jp6vHy8/T19vf4+fr/xAAfAQADAQEBAQEBAQEBAAAAAAAAAQIDBAUGBwgJCgv/xAC1EQACAQIEBAMEBwUEBAABAncAAQIDEQQFITEGEkFRB2FxEyIygQgUQpGhscEJIzNS8BVictEKFiQ04SXxFxgZGiYnKCkqNTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqCg4SFhoeIiYqSk5SVlpeYmZqio6Slpqeoqaqys7S1tre4ubrCw8TFxsfIycrS09TV1tfY2dri4+Tl5ufo6ery8/T19vf4+fr/2gAMAwEAAhEDEQA/AOKooor5o+PP/9k=";
const bytes = Uint8Array.from(Buffer.from(PHOTO, "base64"));

const state = {
  state_code: "KN", name: "Kano", version: "1",
  lgas: [{ lga_code: "KN-01", name: "LGA 1", wards: [
    { ward_code: "KN-01-01", name: "Ward 1", units: [["U1", "Unit 1"], ["U2", "Unit 2"]] as [string, string][], positions: [[12.0022, 8.592], [12.05, 8.65]] as [number, number][] },
    { ward_code: "KN-01-02", name: "Ward 2", units: [["U3", "Unit 3"]] as [string, string][] },
  ] }],
};

test("reads position and day from the photo's EXIF", () => {
  const meta = readPhotoMetadata(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
  assert.ok(meta.position);
  assert.ok(Math.abs(meta.position[0] - 12.004) < 1e-4);
  assert.ok(Math.abs(meta.position[1] - 8.594) < 1e-4);
  assert.equal(meta.taken_day, "2026-12-12");
});

test("anything that is not a JPEG with EXIF gives no answer and does not throw", () => {
  assert.deepEqual(readPhotoMetadata(new ArrayBuffer(0)), { position: null, taken_day: null });
  assert.deepEqual(readPhotoMetadata(new Uint8Array([0xff, 0xd8, 0xff, 0xe1, 0, 2]).buffer), { position: null, taken_day: null });
  assert.deepEqual(readPhotoMetadata(new TextEncoder().encode("not a photo").buffer), { position: null, taken_day: null });
});

test("bands and distances", () => {
  assert.ok(Math.abs(distanceKm([6.6018, 3.3515], [12.0022, 8.592]) - 830) < 15);
  assert.equal(placeBand(0.4), "at_unit");
  assert.equal(placeBand(3), "nearby");
  assert.equal(placeBand(40), "far");
});

test("nearest units and state come from the phone's own lists", () => {
  const near = nearestUnits(state, [12.003, 8.593]);
  assert.deepEqual(near.map((u) => u.code), ["U1", "U2"]);
  assert.ok(near[0].km < 0.3);
  assert.equal(nearestState([{ state_code: "LA", center: [6.6, 3.35] }, { state_code: "KN", center: [12, 8.6] }, { state_code: "XX" }], [11.9, 8.5])?.state_code, "KN");
  assert.deepEqual(unitPosition(state, "U2"), [12.05, 8.65]);
  assert.equal(unitPosition(state, "U3"), null);
});

test("only the answer leaves the phone, and only while it still fits the report", () => {
  const check = photoCheck({ position: [12.004, 8.594], taken_day: "2026-12-12" }, "U1", [12.0022, 8.592]);
  assert.deepEqual(check, { unit: "U1", place: "at_unit", taken_day: "2026-12-12" });
  assert.ok(!JSON.stringify(check).includes("12.004"));
  // 22:30 WAT on the 12th is 21:30 UTC: still the same day in Nigeria.
  assert.deepEqual(photoCheckFields(check, "U1", "2026-12-12T21:30:00Z"), { place_check: "at_unit", time_check: "same_day" });
  assert.deepEqual(photoCheckFields(check, "U9", "2026-12-13T09:00:00+01:00"), { time_check: "other_day" });
  assert.deepEqual(photoCheckFields(photoCheck({ position: null, taken_day: null }, "U1", [12, 8.6]), "U1", "2026-12-12T09:00:00+01:00"), { place_check: "no_location", time_check: "no_time" });
  assert.deepEqual(photoCheckFields(photoCheck({ position: [1, 1], taken_day: null }, "U3", null), "U3", null), {});
  assert.deepEqual(photoCheckFields(undefined, "U1", "2026-12-12T09:00:00+01:00"), {});
});
