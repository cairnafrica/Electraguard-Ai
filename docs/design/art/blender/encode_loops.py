"""Turn a panel's rendered loop frames into the two small web videos the story panels play.

    python encode_loops.py <frames_dir> <still.webp> <out_base>

frames_dir holds the PNG frames written by `figure.py ... panelN anim` (drawn on twos, so
f0001, f0003, ...). Each frame is colour-matched to the page still (a per-channel gain and
offset fitted on the first frame), so the loop fades in over the still without a flash.
Writes <out_base>.webm (VP9) and <out_base>.mp4 (H.264), 12 pictures a second, looping.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

frames_dir, still_path, out_base = sys.argv[1], sys.argv[2], sys.argv[3]
frames = sorted(glob.glob(os.path.join(frames_dir, "f*.png")))
if len(frames) < 24:
    sys.exit(f"only {len(frames)} frames in {frames_dir}")

first = np.asarray(Image.open(frames[0]).convert("RGB"), dtype=np.float64)
h, w = first.shape[:2]
still = np.asarray(Image.open(still_path).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.float64)

# Least-squares gain and offset per channel, still ~= gain * frame + offset, fitted on flat areas
# only: line edges differ after resizing and anti-aliasing and would pull the fit off.
def edges(a):
    g = a.mean(2)
    e = np.zeros_like(g)
    e[1:-1, 1:-1] = np.abs(g[2:, 1:-1] - g[:-2, 1:-1]) + np.abs(g[1:-1, 2:] - g[1:-1, :-2])
    return e


flat = (edges(first) < 6) & (edges(still) < 6)
flat[:2, :] = flat[-2:, :] = flat[:, :2] = flat[:, -2:] = False
fit = []
for c in range(3):
    x, y = first[..., c][flat], still[..., c][flat]
    gain, offset = np.polyfit(x, y, 1)
    fit.append((gain, offset))
print("colour fit", [(round(g, 3), round(o, 1)) for g, o in fit])

tmp = tempfile.mkdtemp(prefix="loop-")
try:
    for i, path in enumerate(frames):
        im = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)
        for c, (g, o) in enumerate(fit):
            im[..., c] = im[..., c] * g + o
        Image.fromarray(np.clip(im, 0, 255).round().astype(np.uint8)).save(os.path.join(tmp, f"{i:04d}.png"))
    after = np.asarray(Image.open(os.path.join(tmp, "0000.png")), dtype=np.float64)
    print("flat-area difference to still: before %.2f, after %.2f" % (np.abs(first - still)[flat].mean(), np.abs(after - still)[flat].mean()))

    src = ["-y", "-hide_banner", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(tmp, "%04d.png")]
    subprocess.run(["ffmpeg", *src, "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1",
                    "-pix_fmt", "yuv420p", "-an", out_base + ".webm"], check=True)
    subprocess.run(["ffmpeg", *src, "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-an", out_base + ".mp4"], check=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

for ext in (".webm", ".mp4"):
    print(os.path.basename(out_base + ext), "%d KB" % (os.path.getsize(out_base + ext) // 1024))
