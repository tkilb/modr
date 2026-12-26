# Before and after wires of an F-35 style nose, traced from the owner's photo (2026-12-26). Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/nose_mockup.py
import bpy, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
O = bpy.context.scene.collection.objects
before = {n: read(O[n]) for n in ("body", "canopy", "canopyFrame")}
def curve(keys, y):                                      # monotone cubic through (y, value), flat past the ends
    keys = sorted(keys); y = max(keys[0][0], min(keys[-1][0], y))
    d = [(q[1]-p[1])/(q[0]-p[0]) for p, q in zip(keys, keys[1:])]
    m = [d[0]] + [0 if a*b <= 0 else 2*a*b/(a+b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = max(0, min(len(d)-1, sum(y >= k[0] for k in keys)-1)); (x0, y0), (x1, y1) = keys[i], keys[i+1]; h = x1-x0; t = (y-x0)/h
    return y0*(2*t**3-3*t*t+1) + h*m[i]*(t**3-2*t*t+t) + y1*(-2*t**3+3*t*t) + h*m[i+1]*(t**3-t*t)
# now: (y, half width, chine z, top z, bottom z)
NOW = [(4.0, 1.05, -.02, .60, -1.20), (5.0, .91, -.26, .36, -1.17), (6.1, .70, -.37, .09, -.91), (7.2, .36, -.38, -.16, -.60), (7.95, .01, -.36, -.35, -.37)]
# traced: the radome bulges above and below, the chine climbs toward the canopy; aft of the windscreen as now
NEW = [(4.0, 1.05, -.02, .60, -1.20), (5.0, .92, -.20, .36, -1.17), (5.6, .84, -.21, .22, -1.08), (6.35, .73, -.27, .05, -.91),
       (6.75, .64, -.29, -.05, -.84), (7.1, .52, -.33, -.11, -.76), (7.45, .37, -.37, -.18, -.66), (7.7, .23, -.40, -.25, -.57),
       (7.95, .01, -.42, -.41, -.43)]
def at(table, y): return [curve([(k[0], k[i]) for k in table], y) for i in range(1, 5)]
def move(p):
    if p.y <= 4.0: return p.copy()
    w, c, t, b = at(NOW, p.y); W, C, T, B = at(NEW, p.y)
    z = C + (p.z - c)*((T - C)/max(.005, t - c) if p.z >= c else (C - B)/max(.005, c - b))
    return Vector((p.x*W/max(.01, w), p.y, z))
after = dict(before); after["body"] = ([move(p) for p in before["body"][0]], before["body"][1])
def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(14) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1080"><rect width="100%" height="100%" fill="white"/>']
def draw(shape, d, to, visible):
    for n, (vs, polys) in shape.items():
        c = "#444" if n == "body" else "#d9a400"
        for a, b in lines(vs, polys, Vector(d)):
            if visible(a, b):
                p, q = to(a), to(b)
                svg.append(f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="{c}" stroke-width="1.6"/>')
def label(x, y, t, s=30): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
def outline(table, x0, z0, s):                           # the profile itself, bold: top, chine, bottom
    for i, col in ((3, "#c2185b"), (2, "#1c7ed6"), (4, "#c2185b")):
        pts = []
        for k in range(61):
            y = 4.0 + 3.95*k/60; pts.append(f"{x0 + (8.2-y)*s:.1f},{z0 - at(table, y)[i-1]*s:.1f}")
        svg.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="3.5"/>')
for col, (title, shape, table) in enumerate((("BEFORE", before, NOW), ("AFTER", after, NEW))):
    x0 = 30 + col*900
    label(x0, 45, title, 38); label(x0, 90, "side (nose left)", 24)
    draw(shape, (1, 0, 0), lambda p: (x0 + (8.2-p.y)*190, 250 - p.z*190), lambda a, b: min(a.y, b.y) > 4.0 and max(a.x, b.x) > -.02)
    outline(table, x0, 250, 190)
    label(x0, 560, "from above (nose left)", 24)
    draw(shape, (0, 0, 1), lambda p: (x0 + (8.2-p.y)*190, 830 - p.x*190), lambda a, b: min(a.y, b.y) > 4.0 and max(a.z, b.z) > -.35)
svg.append('<line x1="900" y1="20" x2="900" y2="1060" stroke="#000" stroke-width="2"/>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "nose.svg"), "w").write("".join(svg) + "</svg>")
