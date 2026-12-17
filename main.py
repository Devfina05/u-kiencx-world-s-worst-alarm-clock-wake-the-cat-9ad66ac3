#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Caption-free 1024x1024 PNG, pure stdlib. A frantic little alarm clock
is trapped as a pillow under an impossibly sleepy orange cat: bells
rattling, arms flailing, sweat flying — the cat does not stir.
Rendered at 2x and box-downsampled; PNG written via zlib/struct.
"""
import math, os, struct, zlib
from pathlib import Path

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)
def mix(a, b, t): return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))

def span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= H: return
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    if x1 < x0: return
    base = y * W * 3
    if alpha >= 0.999:
        buf[base + x0*3: base + (x1+1)*3] = bytes(color) * (x1 - x0 + 1)
    else:
        ia = 1 - alpha
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = clamp(buf[i]*ia + color[0]*alpha)
            buf[i+1] = clamp(buf[i+1]*ia + color[1]*alpha)
            buf[i+2] = clamp(buf[i+2]*ia + color[2]*alpha)

def ellipse(cx, cy, rx, ry, color, alpha=1.0, angle=0.0, grad=None):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    ca, sa = math.cos(angle), math.sin(angle)
    ext = math.sqrt((rx*sa)**2 + (ry*ca)**2)
    A = (ca/rx)**2 + (sa/ry)**2
    for yy in range(int(cy-ext), int(cy+ext)+1):
        dy = yy - cy
        B = 2*dy*(ca*sa/rx**2 - sa*ca/ry**2)
        C = (dy*sa/rx)**2 + (dy*ca/ry)**2 - 1
        disc = B*B - 4*A*C
        if disc < 0: continue
        sq = math.sqrt(disc)
        col = color
        if grad:
            col = mix(grad[0], grad[1], (yy-(cy-ext))/(2*ext))
        span(yy, cx+(-B-sq)/(2*A), cx+(-B+sq)/(2*A), col, alpha)

def polygon(points, color, alpha=1.0):
    pts = [(x*S, y*S) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys))+1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(yy, xs[i], xs[i+1], color, alpha)

def line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) * 2))
    for i in range(steps+1):
        t = i/steps
        ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, width/2, width/2, color, alpha)

def arc(cx, cy, r, a0, a1, width, color, alpha=1.0):
    steps = max(8, int(abs(a1-a0)*r))
    for i in range(steps+1):
        a = a0 + (a1-a0)*i/steps
        ellipse(cx+r*math.cos(a), cy+r*math.sin(a), width/2, width/2, color, alpha)

def rect(x, y, w, h, color, alpha=1.0):
    for yy in range(int(y*S), int((y+h)*S)):
        span(yy, x*S, (x+w)*S-1, color, alpha)

# --- palette ---
NAVY=(24,32,72); NAVY2=(52,64,120); FLOOR=(70,52,96); RUG=(146,64,92); RUG2=(178,88,110)
ORANGE=(245,140,40); ORANGE_D=(214,102,24); CREAM=(255,232,200); PINK=(250,170,170)
RED=(220,52,64); RED_D=(168,32,48); GOLD=(250,196,64); FACE=(255,248,232); INK=(38,34,52)
TEAL=(64,190,200); WHITE=(255,255,255)

# background: night wall + floor
for yy in range(H):
    t = yy/H
    col = mix(NAVY, NAVY2, t) if t < 0.72 else mix(FLOOR, (48,36,70), (t-0.72)/0.28)
    span(yy, 0, W-1, col)
# window with moon (top right)
rect(700, 70, 250, 300, (16,22,54))
rect(700, 70, 250, 14, (90,70,110)); rect(700, 356, 250, 14, (90,70,110))
rect(700, 70, 14, 300, (90,70,110)); rect(936, 70, 14, 300, (90,70,110))
rect(818, 70, 12, 300, (90,70,110)); rect(700, 212, 250, 12, (90,70,110))
ellipse(885, 145, 42, 42, (250,240,200))
ellipse(868, 132, 38, 38, (16,22,54))
for sx, sy in [(745,120),(780,300),(760,180),(900,300),(740,330)]:
    ellipse(sx, sy, 4, 4, WHITE, 0.85)
# rug
ellipse(520, 850, 470, 150, RUG)
ellipse(520, 850, 400, 118, RUG2)
ellipse(520, 850, 320, 88, RUG)

# motion arcs around where bells will be (behind clock)
for r in (78, 104):
    arc(142, 508, r, math.radians(140), math.radians(235), 9, GOLD, 0.8)
    arc(378, 508, r, math.radians(-55), math.radians(40), 9, GOLD, 0.8)

# --- alarm clock (left, trapped under cat's head) ---
CX, CY, CR = 262, 648, 148
# legs kicking
line(CX-70, CY+128, CX-130, CY+196, 26, RED_D)
line(CX+60, CY+134, CX+128, CY+186, 26, RED_D)
ellipse(CX-142, CY+202, 34, 18, INK, angle=-0.4)
ellipse(CX+140, CY+192, 34, 18, INK, angle=0.4)
# bells
ellipse(CX-118, CY-132, 62, 44, GOLD, angle=-0.6, grad=((255,220,110),(230,160,40)))
ellipse(CX+118, CY-132, 62, 44, GOLD, angle=0.6, grad=((255,220,110),(230,160,40)))
line(CX-78, CY-104, CX-44, CY-70, 16, INK)
line(CX+78, CY-104, CX+44, CY-70, 16, INK)
# hammer between bells, mid-rattle
line(CX, CY-128, CX+34, CY-182, 14, INK)
ellipse(CX+40, CY-190, 22, 22, RED)
# body + face
ellipse(CX, CY, CR, CR, RED, grad=((238,84,96),(188,38,58)))
ellipse(CX, CY, CR-26, CR-26, FACE)
# tick marks (no numerals)
for k in range(12):
    a = k*math.pi/6
    r1, r2 = CR-46, CR-34
    line(CX+r1*math.cos(a), CY+r1*math.sin(a), CX+r2*math.cos(a), CY+r2*math.sin(a), 7, INK)
# hands pointing up, trembling double-image
line(CX, CY, CX+6, CY-88, 13, INK, 0.35)
line(CX, CY, CX-8, CY-86, 13, INK)
line(CX, CY, CX+62, CY+18, 11, INK)
ellipse(CX, CY, 14, 14, RED)
# strained face: squeezed eyes + wavy mouth, below centre
arc(CX-46, CY+38, 20, math.radians(200), math.radians(340), 8, INK)
arc(CX+46, CY+38, 20, math.radians(200), math.radians(340), 8, INK)
arc(CX, CY+96, 34, math.radians(205), math.radians(335), 9, INK)
ellipse(CX-82, CY+62, 20, 13, PINK, 0.8)
ellipse(CX+82, CY+62, 20, 13, PINK, 0.8)
# flailing arms
line(CX-CR+8, CY+10, CX-CR-66, CY-72, 24, RED_D)
line(CX+CR-8, CY+30, CX+CR+70, CY-40, 24, RED_D)
for fx, fy in [(CX-CR-74, CY-80), (CX+CR+78, CY-48)]:
    ellipse(fx, fy, 26, 26, FACE)
    for dx, dy in [(-24,-18),(0,-30),(24,-18)]:
        line(fx, fy, fx+dx, fy+dy, 11, FACE)
# sweat drops flying
for dx, dy, s in [(-190,-60,16),(-198,20,13),(195,-110,15),(220,-20,12),(-160,-150,12)]:
    ellipse(CX+dx, CY+dy, s*0.62, s, TEAL)
    polygon([(CX+dx-s*0.62, CY+dy),(CX+dx+s*0.62, CY+dy),(CX+dx, CY+dy-s*1.7)], TEAL)

# --- orange cat, curled asleep, head resting on the clock ---
# tail curled around front
arc(665, 745, 238, math.radians(10), math.radians(170), 58, ORANGE)
for a_deg in (28, 58, 88, 118, 148):
    a = math.radians(a_deg)
    line(665+212*math.cos(a), 745+212*math.sin(a), 665+264*math.cos(a), 745+264*math.sin(a), 20, ORANGE_D)
ellipse(898, 800, 40, 34, CREAM)
# body: big curled loaf
ellipse(680, 705, 295, 200, ORANGE, grad=((252,168,76),(232,116,32)))
ellipse(680, 745, 235, 148, mix(ORANGE, CREAM, 0.35), alpha=0.55)
# back stripes
for dx, dy, ang in [(-150,-120,0.5),(-60,-158,0.25),(40,-168,0.0),(140,-148,-0.3),(220,-105,-0.55)]:
    ellipse(680+dx, 705+dy, 17, 52, ORANGE_D, angle=ang)
# hind paw tucked out
ellipse(885, 855, 78, 40, ORANGE, angle=-0.25)
for i in range(3):
    line(923+i*22, 837, 927+i*22, 867, 7, ORANGE_D)
# head resting left, cheek squashed on clock top-right
HX, HY = 548, 560
polygon([(HX-118,HY-58),(HX-96,HY-168),(HX-18,HY-104)], ORANGE)   # ear L
polygon([(HX+30,HY-108),(HX+112,HY-166),(HX+124,HY-50)], ORANGE)  # ear R
polygon([(HX-100,HY-76),(HX-90,HY-138),(HX-40,HY-98)], PINK)
polygon([(HX+52,HY-98),(HX+100,HY-136),(HX+106,HY-72)], PINK)
ellipse(HX, HY, 152, 128, ORANGE, grad=((252,172,82),(238,124,36)))
ellipse(HX-8, HY+58, 92, 62, CREAM)  # muzzle/chin
# forehead stripes
for dx in (-46, 0, 46):
    ellipse(HX+dx, HY-96, 12, 34, ORANGE_D)
# blissfully closed eyes (curved down)
arc(HX-62, HY-18, 30, math.radians(15), math.radians(165), 10, INK)
arc(HX+62, HY-18, 30, math.radians(15), math.radians(165), 10, INK)
# nose + tiny contented mouth, tongue tip
polygon([(HX-16,HY+30),(HX+16,HY+30),(HX,HY+50)], (232,96,120))
arc(HX-18, HY+44, 18, math.radians(20), math.radians(150), 7, INK)
arc(HX+18, HY+44, 18, math.radians(30), math.radians(160), 7, INK)
ellipse(HX, HY+76, 17, 22, PINK)
# whiskers, drooping
for sgn in (-1, 1):
    for dy, droop in [(18,26),(40,44),(62,64)]:
        line(HX+sgn*70, HY+dy, HX+sgn*168, HY+dy+droop, 6, WHITE, 0.9)
ellipse(HX-104, HY+34, 26, 16, PINK, 0.75)
ellipse(HX+104, HY+34, 26, 16, PINK, 0.75)
# front paw draped over the clock, pinning it
line(575, 712, 438, 700, 70, ORANGE)
ellipse(424, 698, 54, 40, ORANGE, angle=0.15)
for i in range(3):
    line(396+i*26, 678, 392+i*26, 710, 7, ORANGE_D)
# sleep bubbles rising (no letters)
for bx, by, br in [(628,392,17),(682,322,24),(748,238,33)]:
    ellipse(bx, by, br, br, WHITE, 0.28)
    arc(bx, by, br, math.radians(120), math.radians(300), 6, WHITE, 0.8)

# downsample 2x -> 1024
out = bytearray(1024*1024*3)
for y in range(1024):
    for x in range(1024):
        i = (y*1024+x)*3
        for c in range(3):
            out[i+c] = (buf[(2*y*W+2*x)*3+c] + buf[(2*y*W+2*x+1)*3+c]
                        + buf[((2*y+1)*W+2*x)*3+c] + buf[((2*y+1)*W+2*x+1)*3+c]) // 4

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)

raw = b"".join(b"\x00" + bytes(out[y*1024*3:(y+1)*1024*3]) for y in range(1024))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
assert len(png) <= 1048576, len(png)
dest = Path(os.environ.get("OUTPUT_PATH", "/output/entry.png"))
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_bytes(png)
print(f"wrote {len(png)} bytes to {dest}")
