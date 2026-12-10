"use client";

import { photoCheck, photoCheckFields, readPhotoMetadata, unitPosition, type PhotoCheck } from "../../../../lib/geo";
import { cachedState } from "./reference";

/**
 * How far from the chosen unit, and on which day, the original photo says it was taken. Reads only the
 * start of the file, where cameras put the metadata. The position is used here and then dropped.
 */
export async function readPhotoCheck(file: Blob, stateCode: string | null, unit: string | null): Promise<PhotoCheck | null> {
  try {
    const meta = readPhotoMetadata(await file.slice(0, 256 * 1024).arrayBuffer());
    return photoCheck(meta, unit, unitPosition(await cachedState(stateCode), unit));
  } catch {
    return null;
  }
}

/** Where and when a sent report says it happened, to check a photo added to it later. */
export type CheckContext = { state_code: string | null; polling_unit_code: string | null; occurred_at: string | null };

/** The MED-01 place_check / time_check for a photo added after the report was sent. */
export async function photoChecksFor(file: Blob, context: CheckContext | undefined) {
  if (!context) return {};
  const check = await readPhotoCheck(file, context.state_code, context.polling_unit_code);
  return photoCheckFields(check ?? undefined, context.polling_unit_code, context.occurred_at);
}
