"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { sceneMotionFor } from "../living-scene/LivingScene";
import styles from "./story-panels.module.css";

/** Full motion only (not reduced motion, Save Data or a low-power phone); false on the server. */
function canMove() {
  return sceneMotionFor(window) === "full";
}

function subscribeMotion(onChange: () => void) {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  reduce.addEventListener("change", onChange);
  return () => reduce.removeEventListener("change", onChange);
}

/**
 * One story panel: the still picture (rendered on the server, and all that people get with reduced
 * motion, Save Data or a low-power phone), with the panel's looping animation laid over it when the
 * page may move. The loop downloads only when the panel comes near the screen, plays only while it is
 * on screen and the tab is visible, and fades in over the still once it is playing, so nothing jumps.
 */
export function PanelMedia({ n }: { n: number }) {
  const base = `/art/story/panel-${n}`;
  const box = useRef<HTMLPictureElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const moving = useSyncExternalStore(subscribeMotion, canMove, () => false);
  const [near, setNear] = useState(false);
  const [playing, setPlaying] = useState(false);

  // Start loading a little before the panel scrolls into view.
  useEffect(() => {
    const el = box.current;
    if (!moving || !el) return;
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setNear(true);
        io.disconnect();
      }
    }, { rootMargin: "300px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, [moving]);

  // Play while on screen and the tab is visible; pause otherwise.
  useEffect(() => {
    const el = box.current;
    const v = video.current;
    if (!moving || !near || !el || !v) return;
    let visible = false;
    const sync = () => {
      if (visible && document.visibilityState === "visible") void v.play().catch(() => undefined);
      else v.pause();
    };
    const io = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      sync();
    }, { threshold: 0.25 });
    io.observe(el);
    document.addEventListener("visibilitychange", sync);
    return () => {
      io.disconnect();
      document.removeEventListener("visibilitychange", sync);
      v.pause();
    };
  }, [moving, near]);

  return (
    <picture ref={box} className={styles.picture}>
      <source type="image/avif" srcSet={`${base}-720.avif 720w, ${base}-1200.avif 1200w`} sizes="(min-width: 900px) 50vw, 100vw" />
      <source type="image/webp" srcSet={`${base}-720.webp 720w, ${base}-1200.webp 1200w`} sizes="(min-width: 900px) 50vw, 100vw" />
      <img className={styles.img} src={`${base}-1200.webp`} width={1200} height={750} alt="" loading="lazy" decoding="async" />
      {moving && near ? (
        <video
          ref={video}
          className={styles.video}
          data-playing={playing ? "" : undefined}
          muted
          loop
          playsInline
          preload="auto"
          aria-hidden="true"
          tabIndex={-1}
          disablePictureInPicture
          onPlaying={() => setPlaying(true)}
          data-testid={`story-video-${n}`}
        >
          <source src={`${base}.webm`} type='video/webm; codecs="vp9"' />
          <source src={`${base}.mp4`} type="video/mp4" />
        </video>
      ) : null}
    </picture>
  );
}
