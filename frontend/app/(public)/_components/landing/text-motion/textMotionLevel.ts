import { sceneMotionFor } from "../../living-scene/LivingScene";

export type TextMotionLevel = "full" | "ambient" | "still";

/** The scene's own switch, plus the reduced-data setting: reduced motion, Save Data and reduced data all mean still. */
export function textMotionLevel(win: Window): TextMotionLevel {
  const level = sceneMotionFor(win);
  if (level === "still") return "still";
  if (win.matchMedia("(prefers-reduced-data: reduce)").matches) return "still";
  return level;
}
