import type { Locale } from "../../../lib/i18n/config";
import type { Messages, Translate } from "../../../lib/i18n/core";
import en from "../../../messages-extra/nigeria/en.json";
import pcm from "../../../messages-extra/nigeria/pcm.json";
import ha from "../../../messages-extra/nigeria/ha.json";
import yo from "../../../messages-extra/nigeria/yo.json";
import ig from "../../../messages-extra/nigeria/ig.json";

const ALL: Record<Locale, Messages> = {
  en: en as Messages,
  pcm: pcm as Messages,
  ha: ha as Messages,
  yo: yo as Messages,
  ig: ig as Messages,
};

function lookup(messages: Messages, key: string): string | undefined {
  let node: string | Messages | undefined = messages;
  for (const part of key.split(".")) {
    if (!node || typeof node === "string") return undefined;
    // nosemgrep: javascript.lang.security.audit.prototype-pollution.prototype-pollution-loop -- read-only lookup, nothing is assigned
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

/** Server-only translator for the polling-day story (messages-extra/nigeria/*.json, keys under "nig."). */
export function getNigT(locale: Locale): Translate {
  const own = ALL[locale] ?? ALL.en;
  return (key: string) => lookup(own, `nig.${key}`) ?? lookup(ALL.en, `nig.${key}`) ?? key;
}

export type Setting = "sahel" | "plateau" | "valley" | "town" | "creek";
export type Stop = { id: string; time: string; setting: Setting; people: string[] };

/**
 * The day, north to south. Each person is a Blender figure rendered by
 * docs/design/art/blender/nigeria_cast.py and served from /art/nigeria/<key>.webp;
 * the part of the key before the dash is the people (table.groups.<people>).
 */
export const STOPS: Stop[] = [
  { id: "kano", time: "07:30", setting: "sahel", people: ["hausa-m", "hausa-f", "fulani-f", "fulani-m", "kanuri-f", "kanuri-m"] },
  { id: "jos", time: "08:10", setting: "plateau", people: ["berom-m", "berom-f", "berom-y"] },
  { id: "benue", time: "08:45", setting: "valley", people: ["tiv-m", "tiv-f", "idoma-y", "idoma-f", "igala-m", "nupe-m", "nupe-f"] },
  { id: "ibadan", time: "09:20", setting: "town", people: ["yoruba-f", "yoruba-m", "yoruba-w", "yoruba-h"] },
  { id: "owerri", time: "10:00", setting: "town", people: ["igbo-f", "igbo-m", "igbo-y", "igbo-e"] },
  { id: "benin", time: "11:00", setting: "town", people: ["edo-m", "edo-f", "urhobo-f", "urhobo-m"] },
  { id: "calabar", time: "12:00", setting: "town", people: ["efik-f", "efik-m", "ibibio-f", "ibibio-m"] },
  { id: "rivers-islands", time: "13:00", setting: "creek", people: ["kalabari-f", "kalabari-m", "ibani-f", "ibani-m", "obolo-f", "obolo-m"] },
  { id: "rivers-city", time: "14:00", setting: "creek", people: ["ijaw-m", "ijaw-f", "ikwerre-m", "ikwerre-f", "ogoni-m", "ogoni-f"] },
];

/** How much the sources say about each people's everyday dress (see the table on the page). */
export const SOURCES: Record<string, "strong" | "good" | "moderate" | "thin"> = {
  hausa: "good", fulani: "moderate", kanuri: "thin", berom: "thin", tiv: "moderate", idoma: "moderate", igala: "moderate",
  nupe: "thin", yoruba: "strong", igbo: "strong", edo: "good", urhobo: "thin", efik: "good", ibibio: "thin",
  kalabari: "thin", ibani: "thin", obolo: "thin", ijaw: "thin", ikwerre: "thin", ogoni: "thin",
};

export const figureSrc = (key: string) => `/art/nigeria/${key}.webp`;
export const peopleOf = (key: string) => key.split("-")[0];
