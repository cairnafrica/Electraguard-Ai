import Link from "next/link";
import type { Translate } from "../../../lib/i18n";
import { EyeIcon, LockIcon, ShieldCheckIcon, UsersIcon } from "../../../ui/icons";
import styles from "./trust.module.css";

const FACTS = [
  { key: "who", Icon: UsersIcon },
  { key: "never", Icon: LockIcon },
  { key: "keep", Icon: ShieldCheckIcon },
  { key: "public", Icon: EyeIcon },
] as const;

/** "Not INEC" trust card: who runs ElectraGuard and what it keeps, on one screen, linking to the full notice (P-06). */
export function TrustCard({ t, headingId = "trust-title" }: { t: Translate; headingId?: string }) {
  return (
    <section className={styles.card} aria-labelledby={headingId} data-testid="trust-card">
      <div className={styles.head}>
        <h2 id={headingId} className={styles.title}>{t("trust.title")}</h2>
        <p className={styles.lead}>{t("trust.lead")}</p>
        <Link className={styles.more} href="/privacy" data-testid="trust-more">{t("trust.more")}</Link>
      </div>
      <ul className={styles.facts}>
        {FACTS.map(({ key, Icon }) => (
          <li key={key} className={styles.fact}>
            <Icon size={22} className={styles.icon} aria-hidden="true" />
            <span>{t(`trust.${key}`)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
