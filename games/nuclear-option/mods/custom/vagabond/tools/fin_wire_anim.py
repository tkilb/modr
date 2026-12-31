# Wire animation (GIF) of the V fins moving, two ways: A all-moving fins on a low plinth, B fixed fin with a hinged flap.
# The fins here are stand-ins measured off the built model (never saved). Positive PITCH is nose up, positive YAW nose right.
#   TMPD=/some/tmp blender -b copy_of_vagabond.blend --python-exit-code 1 --python tools/fin_wire_anim.py
import math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
TMPD = os.environ["TMPD"]
OUTF = os.path.join(HERE, "..", "out", "mockup", "tail", "wire_anim_fins.gif")
PITCH, YAW = 20, 10                                         # proposed travel, degrees
C, SN = math.cos(math.radians(41)), math.sin(math.radians(41))
def at(s, u, y, h=0): return Vector((s*(1.38 + u*C - h*SN), y, .12 + u*SN + h*C))

# ---- the built fin's outline: (u, front y, rear y, half thickness) at each station
def outline():
    o = OBJ["vfin1"]; rows = {}
    for v in o.data.vertices:
        p = o.matrix_world @ v.co; u, h = (p.x - 1.38)*C + (p.z - .12)*SN, -(p.x - 1.38)*SN + (p.z - .12)*C
        rows.setdefault(round(u, 2), []).append((p.y, h))
    return [(u, max(y for y, _ in r), min(y for y, _ in r), max(abs(h) for _, h in r)) for u, r in sorted(rows.items()) if len(r) > 8]
FIN = outline()
def look(u):                                                # front, rear, half thickness at any u
    a, b = next(((a, b) for a, b in zip(FIN, FIN[1:]) if u <= b[0]), (FIN[-2], FIN[-1]))
    t = max(0, min(1, (u - a[0])/(b[0] - a[0]))); return tuple(a[i] + (b[i] - a[i])*t for i in (1, 2, 3))
TIP = FIN[-1][0]
def straight_rear(rows):                                    # the trailing edge is one line up to u 2.65; the rows wobble
    a, b = min(rows, key=lambda r: abs(r[0])), min(rows, key=lambda r: abs(r[0] - 2.65))
    return [(u, f, a[2] + (b[2] - a[2])*(u - a[0])/(b[0] - a[0]) if 0 <= u <= b[0] else r, h) for u, f, r, h in rows]
FIN = straight_rear(FIN)
def lead(u):                                                # the leading edge's straight line, carried down to the root
    u0, u1 = .9, 2.4; f0, f1 = look(u0)[0], look(u1)[0]; return look(u)[0] if u >= u0 else f0 + (f1 - f0)*(u - u0)/(u1 - u0)

def slab(s, rows, col, wide):                               # rows of (u, front y, rear y, half thickness): a closed tapered plate
    rings = [[at(s, u, f, h), at(s, u, r, h*.25), at(s, u, r, -h*.25), at(s, u, f, -h)] for u, f, r, h in rows]
    return loft(rings, col, wide, sharp=25)
def stations(a, b, extra=()): return sorted({a, b, *[u for u in extra if a < u < b], *[a + (b - a)*i/10 for i in range(11)]})

# ---- A: all-moving. Root straight at u -.11, lower front corner cut at 45 degrees from y -6.30, turns about its span at y -6.6
A_ROOT, A_PIV = -.11, -6.6
def a_front(u): return min(look(u)[0], -6.30 + (u - A_ROOT))
def a_fin(s): return slab(s, [(u, a_front(u), look(u)[1], look(u)[2]) for u in stations(A_ROOT, TIP, (.32, 2.65, 2.78, 2.92))], "#2456d6", 2.0)
def a_plinth(s): return slab(s, [(u, -6.0, -8.55, .10) for u in (-.34, -.116)], "#555555", 1.6)

# ---- B: fixed fin running into the body, flap on the back edge below the tip
B_ROOT, B_TOP, B_FRAC, GAP = -.42, 2.35, .32, .025
def hinge_y(u): return look(u)[1] + B_FRAC*(look(u)[0] - look(u)[1])
def b_hinge_line(u, u0):                                    # straight from the flap's root to its top
    y0, y1 = hinge_y(u0), hinge_y(B_TOP); return y0 + (y1 - y0)*(u - u0)/(B_TOP - u0)
def b_flap(s, u0): return slab(s, [(u, b_hinge_line(u, u0) - GAP, look(u)[1], look(u)[2]*.8) for u in stations(u0, B_TOP)], "#e8730c", 2.2)
def b_fixed(s, u0):
    low = [(u, lead(u), look(max(u, -.19))[1] if u >= u0 else -8.0, max(.05, look(max(u, -.19))[2])) for u in (B_ROOT, u0 - GAP)]
    main = [(u, lead(u), b_hinge_line(u, u0) + GAP, look(u)[2]) for u in stations(u0, B_TOP)]
    top = [(u, look(u)[0], look(u)[1], look(u)[2]) for u in stations(B_TOP + GAP, TIP, (2.65, 2.78, 2.92))]
    return [slab(s, low, "#111111", 1.8), slab(s, main, "#111111", 1.8), slab(s, top, "#111111", 1.8)]

def turn(p, s, pivot, axis, pitch, yaw): return p.at(about(pivot, axis, -s*pitch + yaw))
def span_axis(s): return Vector((s*C, 0, SN))
def a_moved(s, pitch, yaw): return turn(a_fin(s), s, at(s, 0, A_PIV), span_axis(s), pitch, yaw)
def b_moved(s, pitch, yaw, u0):
    p0, p1 = at(s, u0, hinge_y(u0)), at(s, B_TOP, hinge_y(B_TOP))
    return turn(b_flap(s, u0), s, p0, (p1 - p0).normalized(), pitch, yaw)

# ---- what must be cleared, and what is drawn behind the fins
NAMES = [n for n in ("body", "body_deck", "hood1", "hood-1", "keel1", "keel-1") if n in OBJ]
CTX = [part(n, "#a3a9b3", 1.0) for n in NAMES]
BODY = tree(CTX)
def clear_to(make):                                         # largest angle, both ways and both fins, that touches nothing
    for deg in range(0, 46, 5):
        if any(tree([make(s, sg*deg)]).overlap(BODY) for s in (1, -1) for sg in (1, -1)): return deg - 5
    return 45
A_CLEAR = clear_to(lambda s, d: a_moved(s, 0, d))
for B_U0 in [x/100 for x in range(-15, 80, 5)]:             # lowest flap root that clears the travel
    if clear_to(lambda s, d: b_moved(s, 0, d, B_U0)) >= PITCH + YAW: break
B_CLEAR = clear_to(lambda s, d: b_moved(s, 0, d, B_U0))
print("FIN clear to: A %d deg, B %d deg with the flap starting at u %.2f" % (A_CLEAR, B_CLEAR, B_U0))

# ---- timeline at 15 frames a second: nose up, nose down, yaw left, yaw right, each there and back with a short hold
def ease(t): return t*t*(3 - 2*t)
SEQ = []
for name, p, y in (("NOSE UP", PITCH, 0), ("NOSE DOWN", -PITCH, 0), ("YAW LEFT", 0, -YAW), ("YAW RIGHT", 0, YAW)):
    ks = [ease(i/10) for i in range(11)] + [1]*8 + [ease(1 - i/10) for i in range(1, 11)] + [0]*4
    SEQ += [(name, round(p*k, 2), round(y*k, 2)) for k in ks]

# ---- views: from behind, three-quarter from behind and above, and the right side
W, H = 1800, 1180
def fit(eye, up, box, pts, pad=20):
    ev = Vector(eye).normalized(); r = Vector(up).cross(ev).normalized(); u = ev.cross(r)
    a, b = [p.dot(r) for p in pts], [p.dot(u) for p in pts]
    k = min((box[2] - box[0] - 2*pad)/(max(a) - min(a)), (box[3] - box[1] - 2*pad)/(max(b) - min(b)))
    return View(None, eye, up, r*(min(a) + max(a))/2 + u*(min(b) + max(b))/2, ((box[0] + box[2])/2, (box[1] + box[3])/2), k, box)
PTS = [at(s, u, y) for s in (1, -1) for u, f, r, _ in FIN for y in (f, r)] + [Vector((0, -5.6, -.7))]
BOXES = lambda top: ((10, top, 600, top + 480), (610, top, 1200, top + 480), (1210, top, 1790, top + 480))
def views(top):
    a, b, c = BOXES(top)
    return (fit((0, -1, 0), (0, 0, 1), a, PTS), fit((.55, -.70, .45), (0, 0, 1), b, PTS),
            fit((1, 0, 0), (0, 0, 1), c, [at(1, u, y) for u, f, r, _ in FIN for y in (f, r)] + [Vector((0, -5.3, -.5))], 55))
ROWS = (("A", 100), ("B", 640))
VIEWS = {k: views(top) for k, top in ROWS}
FIXED = {"A": [a_plinth(s) for s in (1, -1)], "B": [p for s in (1, -1) for p in b_fixed(s, B_U0)]}
def moving(k, pitch, yaw): return [a_moved(s, pitch, yaw) if k == "A" else b_moved(s, pitch, yaw, B_U0) for s in (1, -1)]

def still(k, view):                                         # body, fixed parts and the dashed neutral outline: drawn once
    S = Sheet(W, H, "", ""); S.b = []; view.s = S
    solid = CTX + FIXED[k]
    for p in CTX + FIXED[k]: view.draw([p], solid)
    for p in moving(k, 0, 0): view.draw([style(p, "#b8b8b8", 1.0)], solid, dash="6,6")
    return "".join(S.b)
STILL = {k: [still(k, v) for v in VIEWS[k]] for k, _ in ROWS}
CACHE = {}
def live(k, pitch, yaw):
    if (k, pitch, yaw) not in CACHE:
        S = Sheet(W, H, "", ""); S.b = []; mv = moving(k, pitch, yaw)
        for view in VIEWS[k]:
            view.s = S
            for p in mv: view.draw([p], CTX + FIXED[k] + mv)
        CACHE[k, pitch, yaw] = "".join(S.b)
    return CACHE[k, pitch, yaw]

TITLES = {"A": f"A  All-moving fin: the whole blue fin turns (mock clears the body to {A_CLEAR} deg)",
          "B": f"B  Fixed fin (black) running into the body, flap on the back edge (orange) turns (clears to {B_CLEAR} deg)"}
os.makedirs(TMPD, exist_ok=True); os.makedirs(os.path.dirname(OUTF), exist_ok=True)
for i, (name, pitch, yaw) in enumerate(SEQ):
    S = Sheet(W, H, "", "")
    S.text(24, 40, f"V fin movement, wire mock on v91  |  {name}  |  pitch {pitch:+.0f}  yaw {yaw:+.0f} deg  |  travel shown: pitch ±{PITCH}, yaw ±{YAW}", size=28, bold=True)
    for x, t in ((24, "FROM BEHIND"), (624, "THREE-QUARTER, behind and above"), (1224, "RIGHT SIDE")): S.text(x, 75, t, "#555", 19, True)
    for k, top in ROWS:
        S.text(24, top + 18, TITLES[k], size=23, bold=True); S.b += STILL[k]; S.b.append(live(k, pitch, yaw))
    S.b.append("</svg>")
    f = os.path.join(TMPD, f"f{i:03d}")
    open(f + ".svg", "w").write("".join(S.b))
    subprocess.run(["rsvg-convert", f + ".svg", "-o", f + ".png"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "15", "-i", os.path.join(TMPD, "f%03d.png"),
                "-vf", "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none", "-loop", "0", OUTF], check=True)
print("ANIM", OUTF, len(SEQ), "frames")
