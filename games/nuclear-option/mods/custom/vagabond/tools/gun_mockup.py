# Wires of six places for a Revoker-style gun fairing on the right side. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gun_mockup.py
#   magick out/mockup/gun.svg out/mockup/gun.png
import bpy, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
M = [read(o) for o in bpy.context.scene.collection.all_objects if o.type == "MESH" and o.name in ("body", "body_deck", "cheek1", "wingR", "canopy", "glass", "frame", "boom1", "vfin1")]
skin = [BVHTree.FromPolygons(*m) for m in M]
def top(x, y):
    hits = [h for h in (t.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)))[0] for t in skin) if h]
    return max(h.z for h in hits) if hits else -.1
edges = []                                                # creases and outlines only
for vs, polys in M:
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(q, 3) for q in vs[a]), tuple(round(q, 3) for q in vs[b])))); e.setdefault(k, []).append(n)
    edges += [(Vector(a), Vector(b)) for (a, b), ns in e.items() if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(20)]
sections = []
def cut(vs, polys, i, at):
    for f in polys:
        pts = [vs[a].lerp(vs[b], (at - vs[a][i])/(vs[b][i] - vs[a][i])) for a, b in zip(f, f[1:] + f[:1]) if (vs[a][i] - at)*(vs[b][i] - at) < 0]
        if len(pts) >= 2: sections.append((pts[0], pts[1]))
for vs, polys in M:
    for k in range(-5, 10): cut(vs, polys, 1, k*.6 + .013)
    for at in (.35, .7, 1.05, 1.4, 2.0, 2.8): cut(vs, polys, 0, at)
LEN, HALF, HIGH = 2.1, .15, .09
def surface(x, xc, y):
    a, b = top(xc - .17, y), top(xc + .17, y)
    return max(top(x, y), a + (b - a)*(x - xc + .17)/.34)
def fairing(x0, y0, x1, y1):                             # from the tail end to the muzzle end: rings draped on the skin
    rings = []
    for i in range(25):
        t = i/24; x, y = x0 + (x1 - x0)*t, y0 + (y1 - y0)*t
        r = math.sqrt(max(0.0, 1 - (2*t - 1)**6))*(1 - .15*(1 - t))
        rings.append([Vector((x + HALF*r*math.cos(a), y, surface(x + HALF*r*math.cos(a), x, y) + HIGH*r*math.sin(a) + .004)) for a in (math.pi*j/8 for j in range(9))])
    return rings
SPOTS = [  # name, note, tail (x, y), muzzle (x, y)
    ("1  Shoulder, where the slot is now", "least change; beside the lift fan", (1.22, .1), (1.22, 2.2)),
    ("2  Forward shoulder", "closest to the Revoker; above the intake", (1.12, 1.9), (1.02, 4.0)),
    ("3  Spine edge", "tucked inboard of the shoulder line", (.78, -.3), (.78, 1.8)),
    ("4  Beside the canopy", "in the pilot's view; muzzle flash near the glass", (.92, 3.0), (.66, 5.1)),
    ("5  Wing root", "clear of the intake duct; over the wheel well", (1.75, -.6), (1.75, 1.5)),
    ("6  Aft shoulder", "quiet front end; muzzle blast near the intake top", (1.15, -2.3), (1.15, -.2))]
W, H = 900, 760
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*W}" height="{3*H+60}"><rect width="100%" height="100%" fill="white"/>']
def poly(pts, c, w=1.2, fill="none"): svg.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" stroke="{c}" stroke-width="{w}"/>')
def label(x, y, t, s=24): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
label(30, 40, "Gun fairing, right side. Upper: from above. Lower: from the right and above. Nose to the right.", 28)
az, el = math.radians(25), math.radians(32)
def above(p, ox, oy): return (ox + 450 + (p.y - .8)*85, oy + 110 + p.x*85)
def angled(p, ox, oy):
    x, y, z = p.x, p.y - .8, p.z
    u = y*math.cos(az) + x*math.sin(az); d = x*math.cos(az) - y*math.sin(az)
    return (ox + 450 + u*95, oy + 570 + d*95*math.sin(el) - z*95*math.cos(el))
for n, (name, note, a, b) in enumerate(SPOTS):
    ox, oy = (n % 2)*W, 60 + (n//2)*H
    label(ox + 30, oy + 36, name, 30); label(ox + 30, oy + 66, note, 21)
    rings = fairing(*a, *b)
    for view in (above, angled):
        for p, q in edges:
            if max(p.x, q.x) > -.05 and min(p.x, q.x) < 3.6 and -3.4 < p.y < 5.6 and -3.4 < q.y < 5.6 and min(p.z, q.z) > -.45:
                poly([view(p, ox, oy), view(q, ox, oy)], "#9a9a9a", 1)
        for p, q in sections:
            if -.05 < min(p.x, q.x) and max(p.x, q.x) < 3.6 and -3.4 < p.y < 5.6 and min(p.z, q.z) > -.3:
                poly([view(p, ox, oy), view(q, ox, oy)], "#c4c4c4", .8)
        for ring in rings[::2]: poly([view(p, ox, oy) for p in ring], "#c2185b", 1.4)
        for j in (0, 2, 4, 6, 8): poly([view(r[j], ox, oy) for r in rings], "#c2185b", 2.2 if j in (0, 8) else 1.4)
        mouth = rings[-3]
        poly([view(p, ox, oy) for p in mouth + [mouth[0]]], "#111", 2, "#333")
    svg.append(f'<rect x="{ox}" y="{oy}" width="{W}" height="{H}" fill="none" stroke="#000" stroke-width="2"/>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "gun.svg"), "w").write("".join(svg) + "</svg>")
print("OBJECTS", len(M))

# The owner's choice, 2 (2026-12-26), made to shoot straight: axis level and parallel to the centreline
GX, GZ, R, TAIL, MUZZLE = 1.07, .26, .12, 1.3, 3.4
rings = []
for i in range(25):
    t = i/24; y = TAIL + (MUZZLE - TAIL)*t; r = math.sqrt(max(0.0, 1 - (2*t - 1)**6))*(1 - .15*(1 - t))
    pts = []
    for j in range(9):
        a = math.pi*j/8; x = GX + HALF*r*math.cos(a)
        pts.append(Vector((x, y, max(GZ + R*r*math.sin(a), surface(x, GX, y)) + .004)))
    rings.append(pts)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1120"><rect width="100%" height="100%" fill="white"/>']
label(30, 40, "2  Forward shoulder, shooting straight", 30)
label(30, 72, "from above, from the right and above, and cut along the barrel", 21)
def side(p, ox, oy): return (450 + (p.y - 2.4)*220, 960 - (p.z - .2)*400)
for view in (above, angled):
    for seg, c, w in [(s, "#c4c4c4", .8) for s in sections] + [(e, "#9a9a9a", 1) for e in edges]:
        p, q = seg
        if -.05 < min(p.x, q.x) and max(p.x, q.x) < 3.6 and -3.4 < p.y < 5.6 and -3.4 < q.y < 5.6 and min(p.z, q.z) > -.3:
            poly([view(p, 0, 40), view(q, 0, 40)], c, w)
    for ring in rings[::2]: poly([view(p, 0, 40) for p in ring], "#c2185b", 1.4)
    for j in (0, 2, 4, 6, 8): poly([view(r_[j], 0, 40) for r_ in rings], "#c2185b", 2)
    poly([view(p, 0, 40) for p in rings[-3] + [rings[-3][0]]], "#111", 2, "#333")
poly([side(Vector((GX, y/20, top(GX, y/20))), 0, 0) for y in range(12, 89)], "#555", 2)
poly([side(r_[4], 0, 0) for r_ in rings], "#c2185b", 2.5)
poly([side(Vector((GX, y, GZ)), 0, 0) for y in (TAIL - .1, MUZZLE + .7)], "#1c7ed6", 2)
label(620, 1090, "blue: line of fire, level", 20)
open(os.path.join(ROOT, "out", "mockup", "gun_straight.svg"), "w").write("".join(svg) + "</svg>")
