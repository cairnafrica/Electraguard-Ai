"use client";

import { useRef, useState } from "react";
import { useT } from "../../../lib/i18n/client";
import { Button } from "../../../ui/Button/Button";
import { PlayIcon } from "../../../ui/icons";
import styles from "./check.module.css";

/** Reads the approved answer aloud. The audio is a file made when the answer was approved, never played until asked. */
export function ListenControl({ src }: { src: string }) {
  const t = useT();
  const audio = useRef<HTMLAudioElement>(null);
  const [failed, setFailed] = useState(false);
  return (
    <div className={styles.listen} data-testid="check-listen">
      <Button
        variant="secondary"
        icon={<PlayIcon />}
        onClick={() => {
          setFailed(false);
          audio.current?.play().catch(() => setFailed(true));
        }}
      >
        {t("p08.listen.button")}
      </Button>
      <audio
        ref={audio}
        className={styles.player}
        src={src}
        controls
        preload="none"
        aria-label={t("p08.listen.label")}
        onError={() => setFailed(true)}
      />
      {failed ? <p className={styles.note} role="status">{t("p08.listen.failed")}</p> : null}
    </div>
  );
}
