// Joins the recorded clips into one 1920x1080 video with scene titles. Needs ffmpeg on PATH.
// Desktop clips (1280x720) are scaled up; phone clips (390x844) are centred on a paper-coloured frame.
// Each clip is cut into stretches [from, to, speed, title?] (seconds in the clip); slow typing and waiting are
// played faster so the whole video fits three minutes. A stretch may carry its own title.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { CLIPS, OUT } from "./recorder.mjs";

const TITLES = [
  ["01a-citizen-phone", "Citizen: report without an account or a name", true, [[0, 4, 1], [4, 12.3, 3], [12.3, 45.5, 4], [45.5, 60.5, 2.2], [60.5, 70, 2.5]]],
  ["01b-check-rumour", "Citizen: ask in Hausa, hear the approved Kano answer", false, [[0, 9, 1.5], [9, 16.8, 1], [16.8, 28, 1.2, "A different place is not the same claim: not checked yet"]]],
  ["01c-phone-simulator", "Basic phone: USSD report, receipt code by SMS (simulated)", false, [[0, 40, 2.6]]],
  ["02-observer-phone", "Observer: works offline, sends itself on reconnect", true, [[0, 10, 3], [10, 42.3, 4], [42.3, 56, 1.8], [56, 68, 3.5]]],
  ["03-reviewer", "Reviewer: AI suggests, a person decides", false, [[0, 12, 2.2], [12, 27, 2.6], [27, 42.6, 2.6]]],
  ["04a-coordinator", "Coordinator: surges and check-ins", false, [[0, 8.4, 1.8], [8.4, 22.8, 3], [22.8, 28.8, 1.8]]],
  ["04b-second-coordinator", "A safety notice needs a second coordinator", false, [[0, 20.3, 2.2]]],
  ["04d-recycled-photo", "Rumour desk: a recycled photo is recognised", false, [[0, 16.3, 1.1]]],
  ["05a-result-sheet-phone", "Observer types the result sheet", true, [[0, 19, 4.5], [19, 34, 4], [34, 40.4, 1.8]]],
  ["05b-result-sheet-reviewer", "Flag for review. This is not a result.", false, [[0, 8.5, 1.4]]],
  ["05c-publish-and-results", "Public results: reviewed only, small numbers hidden", false, [[0, 30.5, 2.4]]],
  ["06-privacy-languages", "Five languages. Synthetic data only. Prototype.", true, [[0, 20.8, 4], [20.8, 30.7, 3]]],
];
// Bold font for the scene titles. The Windows default is found by running ffmpeg inside the Windows fonts folder.
// On Linux set EG_FONT to a bold TrueType file, for example /usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf.
const font = process.env.EG_FONT ?? "arialbd.ttf";
const fontDir = process.env.EG_FONT ? undefined : "C:/Windows/Fonts";
const tmp = join(OUT, "joined-parts");
mkdirSync(tmp, { recursive: true });
const parts = [];
for (const [name, sceneTitle, phone, stretches] of TITLES) {
  const input = join(CLIPS, `${name}.webm`);
  if (!existsSync(input)) { console.log("missing", name); continue; }
  for (const [index, [from, to, speed, title = sceneTitle]] of stretches.entries()) {
    const out = join(tmp, `${name}-${index}.mp4`);
    const text = title.replaceAll(":", " -").replaceAll("'", "");
    const draw = `drawbox=x=0:y=ih-110:w=iw:h=110:color=0x0f0e0c@0.82:t=fill,drawtext=fontfile=${font.replaceAll(":", "\\:")}:text='${text}':fontcolor=white:fontsize=44:x=60:y=h-78`;
    const cut = `[0:v]trim=start=${from}:end=${to},setpts=(PTS-STARTPTS)/${speed},fps=25`;
    const filter = phone
      ? `${cut},scale=-2:1000[p];color=c=0xf6f1e4:s=1920x1080:r=25[bg];[bg][p]overlay=(W-w)/2:20:shortest=1,${draw}`
      : `${cut},scale=1920:1080:flags=lanczos,${draw}`;
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", input, "-filter_complex", filter, "-r", "25", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "24", "-an", out], { cwd: fontDir });
    parts.push(out);
  }
  console.log("encoded", name);
}
writeFileSync(join(tmp, "list.txt"), parts.map((p) => `file '${p.replaceAll("\\", "/")}'`).join("\n"));
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", join(tmp, "list.txt"), "-c", "copy", join(OUT, "draft-demo.mp4")]);
console.log("wrote", join(OUT, "draft-demo.mp4"));
