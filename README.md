# One Image: The Fridge at 3 A.M. — Leg Day at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/khaliefk/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-daily1213/rank.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/khaliefk/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-daily1213/reward.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the make.fun bounty
[One Image: The Fridge at 3 A.M.](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).

The milk carton trains while the house sleeps. Inside the open fridge
door, under the one warm bulb, a huge carton in a red headband strains
to hold a barbell overhead, sweat flying, teeth gritted. The weights are
fridge weights: whole cheese wheels and red jar lids. A cheese wedge in
a coach's cap blows its whistle, a pickle cheers from inside its open
jar, sauce bottles watch from the door bins, five eggs in their carton
gasp from the shelf below, and the wall clock says exactly 3:00. One
subject, one joke, no words: it reads at thumbnail size.

`main.py` is a self-contained Python standard-library program: a small
scanline rasterizer (2x supersampled for anti-aliased edges) plus a
hand-rolled PNG encoder (`zlib` + `struct`). No third-party packages.
It writes one 1024x1024 PNG to `/output/entry.png` (falling back to
`./entry.png` when `/output` does not exist), or to a path given as the
first argument.

```sh
python3 main.py
```
