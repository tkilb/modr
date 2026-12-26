# Wires of the belly bay loads, now and spaced out: from below and end on. Needs stock/scythe.pkl.
#   .venv/bin/python tools/load_mockup.py && magick out/mockup/load.svg out/mockup/load.png
import os, pickle
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "tools", "bay_mockup.py")).read()
exec(src[src.index("H = .63"):src.index("def inside(x, y, pts):")])
parts = pickle.load(open(os.path.join(ROOT, "stock", "scythe.pkl"), "rb"))
V = [np.array(p["v"]) for p in parts]; F = [p["f"] for p in parts]
ALL = np.vstack(V); MID = (ALL.max(0) + ALL.min(0))/2
def inside(P, poly):
    x, y = P[:, 0], P[:, 1]; n = np.zeros(len(P), bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if ay != by: n ^= ((ay > y) != (by > y)) & (x < ax + (bx-ax)*(y-ay)/(by-ay))
    return n
# (x, y, z) of each Scythe's middle
NOW = {"front": [(-.35, -.32, -.805), (.35, -.32, -.805), (0, -.465, -.625)], "rear": [(-.175, -4.25, -.665), (.175, -4.25, -.665)]}
NEW = {"front": [(-.42, -.32, -.82), (.42, -.32, -.82), (0, -.39, -.62)], "rear": [(-.31, -4.25, -.75), (.31, -4.25, -.75)]}
OUT = {"front": FRONT, "rear": REAR}
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1240"><rect width="100%" height="100%" fill="white"/>']
def line(a, b, c, w=1): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{w}"/>')
def label(x, y, t, s=26): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
for col, (title, load) in enumerate((("Now", NOW), ("Spaced out", NEW))):
    ox = col*900
    label(ox + 30, 40, title, 32); label(ox + 30, 75, "from below, nose left: front bay, rear bay", 21)
    plan = lambda x, y: (ox + 450 - (y + 2.35)*100, 260 + x*170)
    for tag in ("front", "rear"):
        poly = OUT[tag]
        for a, b in zip(poly, poly[1:] + poly[:1]): line(plan(*a), plan(*b), "#c2185b", 2.5)
        for at in load[tag]:
            out = 0
            for v, faces in zip(V, F):
                p = v - MID + at; out += int((~inside(p, poly)).sum())
                for f in faces:
                    for i, j in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): line(plan(*p[i][:2]), plan(*p[j][:2]), "#555", .25)
            print("STORE", title, tag, at, "points outside the doors:", out)
    for row, tag in enumerate(("front", "rear")):
        top = 520 + row*360
        label(ox + 30, top - 40, f"{tag} bay, seen from the front (box: room inside the doors)", 21)
        end = lambda x, z: (ox + 450 + x*330, top + (-.42 - z)*330)
        box = [(-.63, -.42), (.63, -.42), (.63, -1.10), (-.63, -1.10)]
        for a, b in zip(box, box[1:] + box[:1]): line(end(*a), end(*b), "#c2185b", 2.5)
        for at in load[tag]:
            for v, faces in zip(V, F):
                p = v - MID + at
                for f in faces:
                    for i, j in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): line(end(p[i][0], p[i][2]), end(p[j][0], p[j][2]), "#555", .25)
svg.append('<line x1="900" y1="10" x2="900" y2="1230" stroke="#000" stroke-width="2"/>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "load.svg"), "w").write("".join(svg) + "</svg>")
