import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { getT } from "../../lib/i18n/server";
import { getGuideList, getResults, homeResults } from "./_lib/data";
import { HomeView } from "./_views/HomeView";

/** P-02 public home. Server rendered; the results summary and the guide links stream into the same response. */
export default async function PublicHome({ searchParams }: { searchParams: Promise<{ access?: string }> }) {
  // The legacy workspace forms used "/?access=changed" before the home became public.
  if ((await searchParams).access === "changed") redirect("/access-changed");
  const { t, locale } = await getT();
  // Results and guides come from the API; they stream in after the rest of the page, so a slow API never delays the hero.
  const results = getResults(locale).then(homeResults);
  const guides = getGuideList(locale).then((list) => (list.ok ? list.data.documents : null));
  // Save-Data: the text motion is off in the first HTML, not only after the script runs.
  const still = (await headers()).get("save-data")?.toLowerCase() === "on";
  return <HomeView t={t} locale={locale} results={results} guides={guides} still={still} />;
}
