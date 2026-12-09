import Link from "next/link";
import type { Locale, Translate } from "../../../lib/i18n";
import { createTranslator, loadMessages } from "../../../lib/i18n/core";
import { localeNames, localeTags, locales } from "../../../lib/i18n/config";
import { ArrowRightIcon } from "../../../ui/icons";
import { STOPS, SOURCES, figureSrc, peopleOf, type Setting } from "../_lib/pollingDay";
import { PeoplePicker } from "../_components/polling-day/PeoplePicker";
import { LangCard, type LangText } from "../_components/polling-day/LangCard";
import styles from "./pollingDay.module.css";

/** Split-flap clock: the digits are pictures for sighted readers; the time is read once as text. */
function Clock({ time, dark }: { time: string; dark?: boolean }) {
  return (
    <p className={styles.clock} data-dark={dark ? "" : undefined}>
      <span className={styles.sr}>{time}</span>
      {time.split("").map((d, i) => (
        <span key={i} className={d === ":" ? styles.colon : styles.flap} aria-hidden="true">
          {d}
        </span>
      ))}
    </p>
  );
}

/** A line drawing of the place, in the house ink-and-paper style. Decorative. */
function Scene({ setting }: { setting: Setting }) {
  return (
    <svg className={styles.scene} viewBox="0 0 700 120" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      {setting === "sahel" && (
        <>
          <circle cx="560" cy="44" r="26" className={styles.sun} />
          <path d="M20 120V70h130v50M40 70V60h90v10M200 120V80h100v40M230 100v20M250 80v-6M600 120V96q10-26 40-24 30-2 40 24v24" className={styles.ink} />
          <path d="M420 120l4-36m0 0q-24-14-44-6m44 6q26-18 46-8" className={styles.soft} />
        </>
      )}
      {setting === "plateau" && (
        <>
          <path d="M0 120Q120 60 260 90 380 40 520 80 620 60 700 90v30Z" className={styles.fill} />
          <ellipse cx="180" cy="96" rx="40" ry="20" className={styles.rock} />
          <ellipse cx="220" cy="104" rx="26" ry="14" className={styles.rock} />
          <path d="M560 120V80m0 12-12-8V72m12 16 14-10V66" className={styles.soft} />
        </>
      )}
      {setting === "valley" && (
        <>
          <path d="M0 108q350-12 700 0" className={styles.river} />
          <path d="M60 120q20-24 40 0M120 120q20-24 40 0M180 120q20-24 40 0M240 120q20-24 40 0" className={styles.rock} />
          <path d="M520 120V70m0 0q-40-30-50 0 30-20 50 0 40-40 60-6-40-14-60 6" className={styles.ink} />
        </>
      )}
      {setting === "town" && (
        <>
          <path d="M40 120V70l50-20 50 20v50M180 120V76l60-20 60 20v44M220 120V96h30v24M40 70h100M180 76h120" className={styles.ink} />
          <path d="M60 64h60M200 70h80" className={styles.dash} />
          <path d="M520 120l4-60m0 0q-34-10-44 6m44-6q-24-26-32-22m32 22q26-26 38-20m-38 20q36-8 46 8" className={styles.soft} />
        </>
      )}
      {setting === "creek" && (
        <>
          <path d="M0 100q60-6 120 0t120 0 120 0 120 0 120 0 120 0" className={styles.ink} />
          <path d="M0 112q60-6 120 0t120 0 120 0 120 0 120 0 120 0" className={styles.soft} />
          <path d="M60 100V70h160v30M80 70v30M120 70v30M160 70v30M200 70v30" className={styles.ink} />
          <path d="M300 96q40 12 100 0Z" className={styles.canoe} />
          <path d="M520 100V60q-20-6-30 10m30-10q20-10 36 6M600 100l4-60m0 0q-24-10-34 8m34-8q26-12 38 4" className={styles.soft} />
        </>
      )}
    </svg>
  );
}

/** The four steps a rumour takes; the fourth is the answer, on the sun. */
const STEPS = ["1", "2", "3", "4"];
const NOT_DRAWN = ["1", "2", "3", "4", "5"];

async function langTexts(): Promise<LangText[]> {
  return Promise.all(
    locales.map(async (code) => {
      const t = createTranslator(code, await loadMessages(code));
      return {
        code,
        tag: localeTags[code],
        name: localeNames[code],
        heading: t("p08.heading"),
        title: t("p02.how.panels.6.title"),
        body: t("p02.how.panels.6.body"),
        notice: t("results.notice"),
      };
    }),
  );
}

export async function PollingDayView({ n, locale }: { t: Translate; n: Translate; locale: Locale }) {
  const langs = await langTexts();
  const first = STOPS.map((stop) => stop.people[0]);
  const groups = Object.keys(SOURCES);
  return (
    <div className={styles.page}>
      <header className={styles.hero} id="top">
        <p className={styles.eyebrow}>{n("eyebrow")}</p>
        <h1 className={styles.title}>{n("title")}</h1>
        <p className={styles.lead}>{n("lead")}</p>
        <div className={styles.line} aria-hidden="true">
          {first.map((key, i) => (
            <img key={key} src={figureSrc(key)} alt="" width={100} height={216} decoding="async" loading={i < 5 ? "eager" : "lazy"} />
          ))}
        </div>
        <p className={styles.small}>{n("queueNote")}</p>
        <nav aria-label={n("nav")} className={styles.stops}>
          <ol role="list">
            {STOPS.map((stop) => (
              <li key={stop.id}>
                <a href={`#${stop.id}`}>
                  <span className={styles.stopTime}>{stop.time}</span> {n(`chapters.${stop.id}.short`)}
                </a>
              </li>
            ))}
          </ol>
        </nav>
      </header>

      {STOPS.map((stop) => (
        <section key={stop.id} id={stop.id} className={styles.stop} aria-labelledby={`${stop.id}-h`}>
          <div className={styles.text}>
            <Clock time={stop.time} />
            <h2 id={`${stop.id}-h`} className={styles.place}>
              {n(`chapters.${stop.id}.place`)}
            </h2>
            <p className={styles.peoples}>{n(`chapters.${stop.id}.peoples`)}</p>
            <p className={styles.story}>{n(`chapters.${stop.id}.story`)}</p>
          </div>
          <div className={styles.art}>
            <Scene setting={stop.setting} />
            <PeoplePicker
              hint={n("pick")}
              people={stop.people.map((key) => ({
                key,
                src: figureSrc(key),
                who: n(`table.groups.${peopleOf(key)}.name`),
                wear: n(`people.${key}`),
              }))}
            />
            <p className={styles.small}>{n(`chapters.${stop.id}.note`)}</p>
          </div>
        </section>
      ))}

      <section className={styles.rumour} aria-labelledby="rumour-h">
        <Clock time="15:00" dark />
        <h2 id="rumour-h" className={styles.rumourTitle}>
          {n("rumour.title")}
        </h2>
        <p className={styles.rumourLead}>{n("rumour.lead")}</p>
        <ol className={styles.steps} role="list">
          {STEPS.map((step) => (
            <li key={step} className={styles.step} data-answer={step === "4" ? "" : undefined}>
              <p className={styles.stepLabel}>
                {step} · {n(`rumour.steps.${step}.label`)}
              </p>
              <h3 className={styles.stepTitle}>{n(`rumour.steps.${step}.title`)}</h3>
              <p className={styles.stepBody}>{n(`rumour.steps.${step}.body`)}</p>
            </li>
          ))}
        </ol>
        <Link href="/ask" className={styles.cta}>
          {n("rumour.cta")} <ArrowRightIcon size={18} />
        </Link>
      </section>

      <section className={styles.block} aria-labelledby="langs-h">
        <h2 id="langs-h" className={styles.blockTitle}>
          {n("langs.title")}
        </h2>
        <p className={styles.lead}>{n("langs.lead")}</p>
        <LangCard langs={langs} label={n("langs.group")} initial={locale} />
      </section>

      <section className={styles.block} aria-labelledby="people-h">
        <h2 id="people-h" className={styles.blockTitle}>
          {n("table.title")}
        </h2>
        <p className={styles.lead}>{n("table.lead")}</p>
        <div className={styles.tableWrap} role="region" aria-labelledby="people-h" tabIndex={0}>
          <table className={styles.table}>
            <caption className={styles.sr}>{n("table.caption")}</caption>
            <thead>
              <tr>
                <th scope="col">{n("table.cols.people")}</th>
                <th scope="col">{n("table.cols.where")}</th>
                <th scope="col">{n("table.cols.wear")}</th>
                <th scope="col">{n("table.cols.sources")}</th>
              </tr>
            </thead>
            <tbody>
              {groups.map((g) => (
                <tr key={g}>
                  <th scope="row">{n(`table.groups.${g}.name`)}</th>
                  <td>{n(`table.groups.${g}.where`)}</td>
                  <td>{n(`table.groups.${g}.wear`)}</td>
                  <td data-thin={SOURCES[g] === "thin" ? "" : undefined}>{n(`table.src.${SOURCES[g]}`)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className={styles.notDrawn} aria-labelledby="not-drawn-h">
        <div>
          <h2 id="not-drawn-h" className={styles.blockTitle}>
            {n("notDrawn.title")}
          </h2>
          <p className={styles.lead}>{n("notDrawn.lead")}</p>
        </div>
        <ul>
          {NOT_DRAWN.map((item) => (
            <li key={item}>{n(`notDrawn.items.${item}`)}</li>
          ))}
        </ul>
      </section>

      <p className={styles.small}>
        {n("footer.independent")} {n("footer.figures")}
      </p>
    </div>
  );
}
