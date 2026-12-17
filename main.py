#!/usr/bin/env python3
"""Pillow Duty.

A frantic alarm clock, squashed flat under the head of a blissfully
sleeping orange cat, rings itself hoarse to absolutely no effect.
Pure standard library: the picture is rasterised by hand at twice the
final size, box-downsampled, and written as a deterministic
1024x1024 PNG with no text anywhere in it.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2                      # supersampling factor
W = SIZE * SS
H = SIZE * SS

# Palette -----------------------------------------------------------------
WALL_TOP = (38, 62, 92)
WALL_BOT = (24, 42, 68)
HALO = (52, 84, 116)
FLOOR = (92, 58, 74)
RUG = (176, 84, 96)
RUG_IN = (205, 116, 118)
CREAM = (255, 243, 214)
INK = (43, 32, 40)
CLOCK_RED = (214, 64, 64)
CLOCK_DARK = (158, 40, 48)
GOLD = (245, 183, 49)
GOLD_DARK = (201, 138, 30)
CAT = (244, 141, 44)
CAT_DARK = (205, 102, 26)
CAT_LIGHT = (255, 196, 120)
BELLY = (255, 226, 178)
PINK = (244, 150, 160)
BLUSH = (250, 170, 150)
SWEAT = (126, 200, 240)
MOON = (255, 224, 130)
WHITE = (255, 255, 255)

canvas = bytearray(W * H * 3)


def put(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i:i + 3] = bytes(colour)


def span(y, x0, x1, colour):
    """Fill a horizontal run on row y (supersampled coordinates)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    row = bytes(colour) * (x1 - x0 + 1)
    i = (y * W + x0) * 3
    canvas[i:i + len(row)] = row


def s(v):
    return v * SS


def ellipse(cx, cy, rx, ry, colour, rot=0.0):
    cx, cy, rx, ry = s(cx), s(cy), s(rx), s(ry)
    reach = int(math.hypot(rx, ry)) + 2
    cosr, sinr = math.cos(rot), math.sin(rot)
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        dy = y - cy
        # Solve the rotated-ellipse equation for this row's x extent.
        a, b = cosr, dy * sinr
        c, d = -sinr, dy * cosr
        qa = (a / rx) ** 2 + (c / ry) ** 2
        qb = 2.0 * (a * b / rx ** 2 + c * d / ry ** 2)
        qc = (b / rx) ** 2 + (d / ry) ** 2 - 1.0
        disc = qb * qb - 4.0 * qa * qc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        x0 = int(math.ceil(cx + (-qb - root) / (2.0 * qa)))
        x1 = int(math.floor(cx + (-qb + root) / (2.0 * qa)))
        span(y, x0, x1, colour)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def polygon(points, colour):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, int(math.ceil(nodes[i])), int(math.floor(nodes[i + 1])),
                 colour)


def thick_line(x1, y1, x2, y2, width, colour):
    x1, y1, x2, y2, width = s(x1), s(y1), s(x2), s(y2), s(width)
    pad = int(width / 2) + 2
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(int(min(y1, y2)) - pad, int(max(y1, y2)) + pad + 1):
        for x in range(int(min(x1, x2)) - pad, int(max(x1, x2)) + pad + 1):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= (width / 2) ** 2:
                put(x, y, colour)


def arc(cx, cy, rx, ry, start, end, width, colour):
    """Elliptical arc; angles in degrees, 0 = east, growing clockwise."""
    cx, cy, rx, ry, width = s(cx), s(cy), s(rx), s(ry), s(width)
    reach = int(max(rx, ry) + width) + 2
    sweep = (end - start) % 360.0
    if sweep == 0:
        sweep = 360.0
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        for x in range(int(cx) - reach, int(cx) + reach + 1):
            nx = (x - cx) / rx
            ny = (y - cy) / ry
            dist = abs(math.hypot(nx, ny) - 1.0) * min(rx, ry)
            if dist > width / 2:
                continue
            ang = math.degrees(math.atan2(ny, nx)) % 360.0
            if (ang - start) % 360.0 <= sweep:
                put(x, y, colour)


def droplet(cx, cy, r, colour):
    circle(cx, cy + r * 0.35, r * 0.78, colour)
    polygon([(cx - r * 0.62, cy + r * 0.45), (cx + r * 0.62, cy + r * 0.45),
             (cx, cy - r * 1.25)], colour)
    circle(cx - r * 0.28, cy + r * 0.25, r * 0.2, WHITE)


# Scene -------------------------------------------------------------------
def background():
    for y in range(H):
        t = y / H
        colour = tuple(round(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                       for i in range(3))
        span(y, 0, W - 1, colour)
    circle(520, 470, 430, HALO)
    # Floor and rug.
    polygon([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], FLOOR)
    ellipse(512, 905, 470, 105, RUG)
    ellipse(512, 905, 385, 78, RUG_IN)
    # Crescent moon, top right.
    circle(888, 128, 58, MOON)
    circle(920, 112, 50, (33, 55, 83))
    # Stars: a fixed scatter, no randomness anywhere in the picture.
    for x, y, r in [(90, 90, 5), (210, 150, 4), (140, 300, 4), (760, 90, 5),
                    (660, 170, 4), (950, 300, 4), (70, 470, 4), (960, 470, 5),
                    (330, 80, 4), (540, 110, 4)]:
        polygon([(x, y - r * 2), (x + r * 0.55, y - r * 0.55),
                 (x + r * 2, y), (x + r * 0.55, y + r * 0.55),
                 (x, y + r * 2), (x - r * 0.55, y + r * 0.55),
                 (x - r * 2, y), (x - r * 0.55, y - r * 0.55)], MOON)


def clock():
    """The world's worst alarm clock, squashed into pillow duty."""
    cx, cy = 330, 735
    # Splayed legs and feet, kicking uselessly.
    thick_line(245, 830, 200, 900, 20, CLOCK_DARK)
    thick_line(425, 830, 490, 895, 20, CLOCK_DARK)
    ellipse(190, 908, 42, 16, INK)
    ellipse(503, 903, 42, 16, INK)
    # Skinny arms thrown up in panic.
    thick_line(150, 725, 84, 625, 16, CLOCK_DARK)
    circle(80, 617, 20, GOLD)
    for dx, dy in [(-26, -22), (0, -34), (26, -22)]:
        thick_line(80, 617, 80 + dx, 617 + dy, 9, GOLD)
    # Bells: one ringing, one bent under the cat's paw.
    ellipse(185, 578, 72, 44, GOLD, rot=-0.55)
    arc(185, 578, 72, 44, 150, 330, 10, GOLD_DARK)
    ellipse(482, 592, 66, 34, GOLD, rot=0.75)
    thick_line(222, 605, 268, 650, 14, CLOCK_DARK)
    thick_line(452, 618, 412, 658, 14, CLOCK_DARK)
    circle(330, 578, 17, GOLD_DARK)          # hammer
    thick_line(330, 578, 330, 632, 10, CLOCK_DARK)
    # Ringing motion arcs around the free bell.
    arc(185, 578, 105, 78, 150, 300, 9, MOON)
    arc(185, 578, 138, 106, 165, 285, 9, MOON)
    # Squashed body: wider than it is tall, because cat.
    ellipse(cx, cy, 218, 158, CLOCK_RED)
    ellipse(cx, cy + 6, 190, 132, CREAM)
    # Tick marks only -- no numerals, no text.
    for k in range(12):
        a = math.radians(k * 30)
        thick_line(cx + 162 * math.sin(a), cy + 6 - 108 * math.cos(a),
                   cx + 176 * math.sin(a), cy + 6 - 120 * math.cos(a),
                   8 if k % 3 else 12, INK)
    # Hands pointing up at the culprit.
    thick_line(cx, cy + 6, cx - 58, cy - 78, 15, INK)
    thick_line(cx, cy + 6, cx + 92, cy - 88, 11, CLOCK_RED)
    circle(cx, cy + 6, 15, INK)
    # Wide panicked eyes, pupils rolled up toward the cat.
    for ex in (cx - 78, cx + 78):
        ellipse(ex, cy - 38, 34, 40, WHITE)
        arc(ex, cy - 38, 34, 40, 0, 360, 6, INK)
        circle(ex, cy - 58, 13, INK)
        circle(ex - 4, cy - 63, 4, WHITE)
    thick_line(cx - 112, cy - 92, cx - 48, cy - 76, 11, INK)   # brows
    thick_line(cx + 112, cy - 92, cx + 48, cy - 76, 11, INK)
    # Screaming mouth.
    ellipse(cx, cy + 78, 46, 36, (94, 30, 38))
    ellipse(cx, cy + 96, 30, 17, PINK)
    # Sweat flying off.
    droplet(108, 690, 20, SWEAT)
    droplet(138, 790, 16, SWEAT)


def clock_foreground():
    """One skinny arm reaching round the cat, waving for help."""
    thick_line(515, 790, 628, 712, 16, CLOCK_DARK)
    circle(640, 704, 20, GOLD)
    for dx, dy in [(-8, -34), (18, -28), (32, -10)]:
        thick_line(640, 704, 640 + dx, 704 + dy, 9, GOLD)
    droplet(585, 640, 17, SWEAT)


def cat():
    """One impossibly sleepy orange cat, entirely unbothered."""
    # Tail curling round the far side.
    arc(880, 675, 125, 160, -80, 150, 62, CAT)
    for a0 in (-45, 5, 55, 105):
        arc(880, 675, 125, 160, a0, a0 + 16, 64, CAT_DARK)
    circle(928, 522, 34, CAT_LIGHT)
    # Great sprawling body.
    ellipse(700, 615, 330, 228, CAT)
    ellipse(728, 678, 228, 146, BELLY)
    for x, y, rx, ry, rot in [(600, 448, 52, 15, 0.5), (718, 420, 58, 16, 0.25),
                               (832, 455, 52, 15, -0.1), (902, 538, 46, 14, -0.6)]:
        ellipse(x, y, rx, ry, CAT_DARK, rot=rot)
    # Back paw kicked out in total relaxation.
    ellipse(905, 825, 95, 52, CAT, rot=-0.35)
    ellipse(962, 800, 40, 34, CAT_LIGHT, rot=-0.35)
    for dx in (-16, 2, 20):
        thick_line(945 + dx, 778, 950 + dx, 800, 6, CAT_DARK)
    # Ears, then the head planted squarely on the clock.
    polygon([(332, 356), (378, 222), (455, 316)], CAT)
    polygon([(348, 336), (380, 260), (428, 316)], PINK)
    polygon([(586, 326), (622, 200), (668, 340)], CAT)
    polygon([(604, 316), (624, 246), (648, 326)], PINK)
    ellipse(500, 445, 198, 162, CAT)
    ellipse(500, 518, 124, 84, CAT_LIGHT)
    for x, y, rot in [(433, 308, 0.35), (500, 294, 0.0), (567, 308, -0.35)]:
        ellipse(x, y, 15, 42, CAT_DARK, rot=rot)
    # Blissfully shut eyes.
    arc(416, 432, 46, 34, 15, 165, 13, INK)
    arc(586, 432, 46, 34, 15, 165, 13, INK)
    # Nose and a tiny contented mouth.
    polygon([(478, 486), (524, 486), (501, 510)], PINK)
    arc(478, 510, 24, 18, 20, 160, 8, INK)
    arc(524, 510, 24, 18, 20, 160, 8, INK)
    ellipse(370, 499, 34, 20, BLUSH)
    ellipse(634, 499, 34, 20, BLUSH)
    # Whiskers, limp with sleep.
    for x1, y1, x2, y2 in [(378, 494, 262, 476), (380, 516, 270, 522),
                            (386, 538, 288, 566), (624, 494, 738, 474),
                            (622, 516, 732, 522), (616, 538, 714, 568)]:
        thick_line(x1, y1, x2, y2, 6, WHITE)
    # Front paw draped over the clock, pinning the snooze button down.
    ellipse(552, 588, 102, 46, CAT, rot=0.55)
    ellipse(522, 624, 56, 40, CAT_LIGHT, rot=0.55)
    for dx in (-24, 0, 24):
        thick_line(498 + dx, 602, 508 + dx, 630, 6, CAT_DARK)
    # Other paw resting on the clock's rim, nowhere near waking up.
    ellipse(292, 598, 44, 74, CAT, rot=0.15)
    ellipse(284, 660, 42, 34, CAT_LIGHT)
    for dx in (-17, 0, 17):
        thick_line(284 + dx, 638, 284 + dx, 660, 6, CAT_DARK)
    # Sleep bubbles drifting up from the nose.  No letters, just bubbles.
    for x, y, r in [(548, 428, 13), (594, 378, 19), (654, 316, 27),
                    (732, 242, 37)]:
        arc(x, y, r, r, 0, 360, 6, SWEAT)
        circle(x - r * 0.35, y - r * 0.35, max(3, r * 0.16), WHITE)


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        top = (2 * y) * W * 3
        bot = (2 * y + 1) * W * 3
        dst = y * SIZE * 3
        for x in range(SIZE):
            a = top + 6 * x
            b = bot + 6 * x
            o = dst + 3 * x
            for c in range(3):
                out[o + c] = (canvas[a + c] + canvas[a + 3 + c] +
                              canvas[b + c] + canvas[b + 3 + c] + 2) // 4
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    background()
    clock()
    cat()
    clock_foreground()
    data = png_bytes(downsample())
    target = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
