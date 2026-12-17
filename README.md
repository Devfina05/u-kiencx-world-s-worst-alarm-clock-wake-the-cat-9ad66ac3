# Pillow Duty

Entry for **World's Worst Alarm Clock: Wake the Cat**
(`u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3`).

A hopeless alarm clock has been demoted to furniture. Squashed wider
than it is tall under the head of an impossibly sleepy orange cat, it
rings its one free bell, throws its skinny arms up, sweats, and
screams — while the cat, one paw pinning the snooze button and the
other draped over the clock's face, sleeps on in total bliss, sleep
bubbles drifting from its nose. No captions, no letters, no numerals:
the clock face carries tick marks only.

## How it works

`main.py` is pure Python standard library — no dependencies, no
network, no randomness. It rasterises the scene by hand at twice the
final size (ellipses solved per scanline, polygons, thick lines and
arcs), box-downsamples to 1024x1024 for clean edges, and encodes the
PNG directly with `zlib` and `struct`.

Run it with:

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or an explicit path
```

If `/output` is not writable it falls back to `./output/entry.png`.
Every run produces byte-identical output.
