import type { Locale } from "../../../lib/i18n/config";
import type { Messages, Translate } from "../../../lib/i18n/core";
import en from "../../../messages-extra/home/en.json";
import pcm from "../../../messages-extra/home/pcm.json";
import ha from "../../../messages-extra/home/ha.json";
import yo from "../../../messages-extra/home/yo.json";
import ig from "../../../messages-extra/home/ig.json";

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

/** Server-only translator for home-page text-motion keys in messages-extra/home/*.json. */
export function getHomeT(locale: Locale): Translate {
  const own = ALL[locale] ?? ALL.en;
  return (key: string) => lookup(own, key) ?? lookup(ALL.en, key) ?? key;
}
