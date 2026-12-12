# The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Shanumameyra/fridge-at-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Shanumameyra/fridge-at-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One image, one joke: at 3 a.m. sharp (check the clock), the milk carton
stands guard with a flashlight, interrogating the birthday cake — a slice
is missing, there is frosting on its face, crumbs on the plate and a fork
still covered in pink icing. The cheese wedge points in horror while the
jam, egg, pickle and carrot watch sleepily from the top shelf.

`main.py` is a pure-stdlib, offline, deterministic procedural illustrator:
a small scanline rasteriser (rounded rects, ellipses, polygons, thick
curves, alpha blending) renders the scene at 2x and box-downsamples it to a
1024x1024 PNG. No external APIs, no assets, no randomness — every run
produces byte-identical output.

## Run

```sh
python3 -P -s main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=./out python3 -P -s main.py
```

Output: `entry.png`, 1024x1024, well under the 1 MiB gate.
