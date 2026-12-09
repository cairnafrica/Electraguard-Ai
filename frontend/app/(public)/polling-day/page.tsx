import type { Metadata } from "next";
import { getT } from "../../../lib/i18n/server";
import { getNigT } from "../_lib/pollingDay";
import { PollingDayView } from "../_views/PollingDayView";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  const n = getNigT(locale);
  return { title: n("meta.title"), description: n("meta.description") };
}

/** One polling day, across Nigeria: the story page. Server rendered; two small client islands (the queues and the language card). */
export default async function PollingDayPage() {
  const { t, locale } = await getT();
  return <PollingDayView t={t} n={getNigT(locale)} locale={locale} />;
}
