"use client";

/*
 * Text used only on staff screens lives in messages-extra/staff/{locale}.json, not in the shared
 * messages/*.json. The shared English file is bundled into every page (observer, citizen, public),
 * so staff-only strings there would grow pages that never show them. English here is bundled only
 * with the staff code that imports this module; the other languages load on demand.
 */

import { useEffect, useMemo, useState } from "react";
import en from "../../../../messages-extra/staff/en.json";
import { useLocale } from "../../../../lib/i18n/client";
import { localeTags, type Locale } from "../../../../lib/i18n/config";
import { formatMessage, type MessageVars } from "../../../../lib/i18n/format";
import type { Messages, Translate } from "../../../../lib/i18n/core";

const english = en as Messages;
const loaded = new Map<Locale, Messages>([["en", english]]);

function load(locale: Locale): Promise<Messages> {
  switch (locale) {
    case "pcm":
      return import("../../../../messages-extra/staff/pcm.json").then((m) => (m.default ?? m) as Messages);
    case "ha":
      return import("../../../../messages-extra/staff/ha.json").then((m) => (m.default ?? m) as Messages);
    case "yo":
      return import("../../../../messages-extra/staff/yo.json").then((m) => (m.default ?? m) as Messages);
    case "ig":
      return import("../../../../messages-extra/staff/ig.json").then((m) => (m.default ?? m) as Messages);
    default:
      return Promise.resolve(english);
  }
}

function lookup(messages: Messages, key: string): string | undefined {
  let node: string | Messages | undefined = messages;
  for (const part of key.split(".")) {
    if (!node || typeof node === "string") return undefined;
    // nosemgrep: javascript.lang.security.audit.prototype-pollution.prototype-pollution-loop -- read-only lookup, nothing is assigned
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

/** t(key, vars) for staff-only text, in the current language, English while a file loads. */
export function useStaffT(): Translate {
  const { locale } = useLocale();
  const [, setVersion] = useState(0);
  const messages = loaded.get(locale);
  useEffect(() => {
    if (loaded.has(locale)) return;
    let live = true;
    load(locale).then(
      (data) => {
        loaded.set(locale, data);
        if (live) setVersion((n) => n + 1);
      },
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, [locale]);
  return useMemo(() => {
    const own = messages ?? english;
    const tag = localeTags[messages ? locale : "en"];
    return (key: string, vars?: MessageVars) => {
      const text = lookup(own, key);
      if (text !== undefined) return formatMessage(text, vars, tag);
      const fallback = lookup(english, key);
      return fallback !== undefined ? formatMessage(fallback, vars, localeTags.en) : key;
    };
  }, [messages, locale]);
}
