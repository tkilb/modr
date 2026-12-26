# Before and after wires: F-35 style intake (bump, raked mouth, one blended side), prouder canopy, side bays on the
# new face. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/intake_mockup.py
import bpy, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
objs = [o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"]
before = {o.name: read(o) for o in objs if o.name.startswith(("body", "cheek", "lip", "canopy", "bay_door_side")) and not o.name.startswith("lip_hinge")}
body = BVHTree.FromPolygons(*before["body"])
def spline(keys, steps=8):
    k = [keys[0]] + keys + [keys[-1]]; out = []
    for i in range(1, len(k)-2):
        for s in range(steps):
            t = s/steps
            out.append(tuple(.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3) for a, b, c, d in zip(*k[i-1:i+3])))
    return out + [keys[-1]]
# (y, inner top x z, outer chine x z, lower corner x z, inner bottom x z)
D = [(3.7, 1.00, .16, 1.58, -.06, 1.34, -.74, .92, -.86), (2.6, 1.05, .30, 1.68, -.08, 1.45, -.84, .92, -.98),
     (1.0, 1.05, .32, 1.70, -.10, 1.47, -.88, .92, -1.05), (-1.5, 1.05, .26, 1.66, -.12, 1.42, -.86, .90, -1.02),
     (-3.0, 1.00, .12, 1.42, -.14, 1.20, -.68, .85, -.90), (-3.9, .95, .05, 1.23, -.15, 1.10, -.55, .80, -.75)]
RAKE = (-.15, .40, -.30, -.45)                           # the mouth: chine corner leads, lower lip sweeps back
rings = []
for i, k in enumerate(spline(D)):
    f = max(0.0, 1 - i/8)
    rings.append([Vector((k[1+2*j], k[0] + RAKE[j]*f, k[2+2*j])) for j in range(4)])
def mirror(a, b, c): return [(a, b, c), (Vector((-a.x, a.y, a.z)), Vector((-b.x, b.y, b.z)), c)]
new = []                                                 # (a, b, colour)
for n, r in enumerate(rings):
    if n % 4 == 0 or n == len(rings)-1:
        for j in range(3): new += mirror(r[j], r[j+1], "#1c7ed6")
for r, q in zip(rings, rings[1:]):
    for j in range(4): new += mirror(r[j], q[j], "#1c7ed6")
new += mirror(rings[0][3], rings[0][0], "#1c7ed6")
lipin = [p + Vector(((-.07, .07)[j in (0, 3)], -.04, (-.07, .07)[j > 1])) for j, p in enumerate(rings[0])]
for j in range(4): new += mirror(lipin[j], lipin[(j+1) % 4], "#d9480f")
def side_x(y, z):
    h = body.ray_cast(Vector((4, y, z)), Vector((-1, 0, 0)))[0]
    return h.x if h else 1.0
def bump(y, z):                                          # the diverterless bump just ahead of the mouth
    r = math.hypot((y - 4.15)/1.05, (z + .34)/.50)
    return Vector((side_x(y, z) + (.22*.5*(1 + math.cos(math.pi*r)) if r < 1 else 0), y, z))
for r in (.25, .5, .75, 1.0):
    pts = [bump(4.15 + 1.05*r*math.cos(a/24*2*math.pi), -.34 + .50*r*math.sin(a/24*2*math.pi)) for a in range(25)]
    for a, b in zip(pts, pts[1:]): new += mirror(a, b, "#c2185b")
def face(y, t):                                          # a point on the intake's side face, t from chine to lower corner
    r = next(((p, q) for p, q in zip(rings, rings[1:]) if q[1].y <= y <= p[1].y), (rings[-2], rings[-1]))
    u = (r[0][1].y - y)/max(1e-6, r[0][1].y - r[1][1].y)
    a, b = r[0][1].lerp(r[1][1], u), r[0][2].lerp(r[1][2], u)
    return a.lerp(b, t) + Vector((.012, 0, 0))
for lo, hi in ((.14, .50), (.52, .88)):                  # side bay doors, pointed ends
    mid = (lo+hi)/2
    loop = [face(.9, lo)] + [face(.9 - i*.3, lo) for i in range(1, 9)] + [face(-1.9, lo), face(-2.05, mid), face(-1.9, hi)] \
         + [face(-1.9 + i*.3, hi) for i in range(1, 9)] + [face(.9, hi), face(1.05, mid), face(.9, lo)]
    for a, b in zip(loop, loop[1:]): new += mirror(a, b, "#c92a2a")
def canopy_move(p):                                      # prouder, with a steeper windscreen
    y = 5.0 + (p.y - 5.0)*.86 if p.y > 5.0 else p.y
    return Vector((p.x, y, p.z + .10*max(0.0, min(1.0, (p.z + .05)/.5))))
def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(22) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
def colour(n): return "#d9a400" if n.startswith("canopy") else "#c92a2a" if n.startswith("bay") else "#d9480f" if n.startswith("lip") else "#1c7ed6" if n.startswith("cheek") else "#777"
W = 2000
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="2150"><rect width="100%" height="100%" fill="white"/>']
def put(a, b, c, to): p, q = to(a), to(b); svg.append(f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="{c}" stroke-width="1.7"/>')
def label(x, y, t, s=24): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
def view(eye, right_hint=(0, 0, 1)):
    d = Vector(eye).normalized(); r = Vector(right_hint).cross(d).normalized(); return d, r, d.cross(r)
quarter = view((.75, .62, .28)); front = view((0, 1, 0))
VIEWS = (("side (nose right)", 250, lambda p, x0: (x0 + 500 + (p.y - 1.8)*80, 250 - p.z*80), Vector((1, 0, 0)), lambda a, b: max(a.x, b.x) > -.02),
         ("from above (nose right)", 700, lambda p, x0: (x0 + 500 + (p.y - 1.8)*80, 700 + p.x*80), Vector((0, 0, 1)), lambda a, b: True),
         ("front quarter", 1270, lambda p, x0: (x0 + 500 + 120*(p - Vector((0, 2.6, -.1))).dot(quarter[1]), 1270 - 120*(p - Vector((0, 2.6, -.1))).dot(quarter[2])), quarter[0], lambda a, b: True),
         ("head on", 1860, lambda p, x0: (x0 + 500 + 230*(p - Vector((0, 0, 0))).dot(front[1]), 1860 - 230*p.z), front[0], lambda a, b: max(a.y, b.y) > 1.0))
for col, title in enumerate(("BEFORE", "AFTER")):
    x0 = col*1000; label(x0 + 30, 45, title, 38)
    for name, cy, to, d, vis in VIEWS:
        label(x0 + 30, {250: 90, 700: 470, 1270: 940, 1860: 1590}[cy], name)
        t = lambda p: to(p, x0)
        for n, (vs, polys) in before.items():
            if col and n.startswith(("cheek", "lip", "bay_door_side")): continue
            if col and n.startswith("canopy"): vs = [canopy_move(p) for p in vs]
            for a, b in lines(vs, polys, d):
                if min(a.y, b.y) > -4.0 and vis(a, b): put(a, b, colour(n), t)
        if col:
            for a, b, c in new:
                if vis(a, b): put(a, b, c, t)
svg.append('<line x1="1000" y1="20" x2="1000" y2="2130" stroke="#000" stroke-width="2"/>')
open(os.path.join(ROOT, "out", "mockup", "intake.svg"), "w").write("".join(svg) + "</svg>")
