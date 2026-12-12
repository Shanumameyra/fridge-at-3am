# NOTES — One Image: The Fridge at 3 A.M.

- Bounty: One Image: The Fridge at 3 A.M. ($2, top 3 paid: $1 / $0.60 / $0.40)
- Slug: `u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d`
- Deadline: 13 Des 2026 13:40 WIB (2026-12-13T06:40:00Z); opened 2026-12-11T06:42:12Z
- Account: @rapid-pika-70, wallet 8QhbYm7kNGpZ2FsrtVL1unDtK2KE7pcKcfXRfnZKu4jr
- Gate (brief kit): program `main.py` writes ONE PNG to `/output/entry.png`,
  ≤1 MiB, ≤1024x1024. Judge: instant readability, concrete fridge-night story
  told by the food, no text-heavy poster, joke lands at thumbnail size.

## Image

Inside a glowing fridge in a dark kitchen, clock on the back wall at 3:00
sharp and a crescent-moon sticky note. The milk carton stands guard with a
flashlight, interrogating the birthday cake: a slice is missing (jagged crumb
notch), frosting is smeared on its guilty face, crumbs trail across the plate
and a fork still covered in pink icing lies in front of it. The cheese wedge
points at the culprit in horror; jam, egg, pickle and carrot watch sleepily
from the top shelf; greens sleep in the crisper drawer. Cold vapor wisps and
frost sparkles throughout. No text in the image.

Pure-stdlib Python scanline rasteriser (rounded rects, ellipses, polygons,
thick curves, alpha), rendered at 2x and box-downsampled. Offline,
deterministic, no external APIs/assets. Entrypoint written in 3 write
messages + several edits. Output dir: `MAKEFUN_OUTPUT_DIR` env or `/output`,
with OSError fallback beside the file, then cwd.

## Verification

- Run twice (`MAKEFUN_OUTPUT_DIR=./out python3 -P -s main.py`): identical.
- entry.png sha256: `e8baafc033275bd5dd3be9f06ede94cd9653a32d333538e9c8bd7246e0384149`
- Size: 43,614 bytes; dimensions 1024x1024. Reproduces 100% locally.
- Runtime ~2 s per run (limit 60 s).
- Image visually inspected (3 iterations: removed vignette banding, moved
  pickle jar off the clock, made flashlight + beam clearly visible).

## Repo / check

- Repo: https://github.com/Shanumameyra/fridge-at-3am (public, homepage =
  bounty page, topic `makefun`, 3 live make.fun badges in README,
  LICENSE SPDX MIT, `.makefun/owner.json` with the wallet above).
- Code commit: `c190b05df3a82abc9c45793455b2c6512a4debdf`
  (this NOTES.md is committed on top; final HEAD is in the builder report).
- Local check (from kit root, `node cli/makefun.mjs check --kit . --repo <entry>`):
  5 passed, 1 failed, 14 skipped, 5 checked at submission.
  Only failure: `transcripts_present` (expected — finisher bundles).
  Pass: competition_open, snapshot, license_osi, entrypoint, repo_readme.
- NOT submitted (builder only, per task).
