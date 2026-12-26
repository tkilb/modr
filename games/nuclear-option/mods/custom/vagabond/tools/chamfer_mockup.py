# Before and after wires of chamfering the belly's lower corners, side by side. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/chamfer_mockup.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "tail_mockup.py")).read().split("# the side doors, shut")[0])
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
START, K_UP = .70, .86                      # the chamfer starts just outside the bay doors, rising K_UP per metre out
def tree(shape, names):
    v, f = [], []
    for n in names:
        vs, polys = shape[n]; f += [[i + len(v) for i in q] for q in polys]; v += vs
    return BVHTree.FromPolygons(v, f)
skin = tree(new, ("body", "belly_aft"))
def keel(y):
    h = skin.ray_cast(Vector((START - .03, y, -5)), Vector((0, 0, 1)))[0]
    return h.z if h and h.z < -.4 else None
def chamfer(vs, polys):
    bm = bmesh.new(); bv = [bm.verts.new(p) for p in vs]
    for q in polys:
        try: bm.faces.new([bv[i] for i in q])
        except ValueError: pass
    for x in (-START, START):               # an edge where the chamfer begins, so it is straight
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    for v in bm.verts:
        x, y, z = v.co
        if z < -.12 and abs(x) > START and -7.5 < y < 1.5:
            k = keel(y)
            if k is not None: v.co.z = min(-.12, max(z, k + (abs(x) - START)*K_UP))
    bm.verts.index_update()
    out = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return out
after = {n: chamfer(*v) if n.startswith(("body", "belly_aft", "nacelle")) else v for n, v in new.items()}

def with_doors(shape, xa, xb):
    shape = dict(shape); t_ = tree(shape, ("body", "belly_aft"))
    def on(s, x, y):
        h = t_.ray_cast(Vector((s*x, y, -5)), Vector((0, 0, 1)))[0]
        return h if h else Vector((s*x, y, -.7))
    for s_ in (1, -1):
        for k, (a, b) in enumerate(((xa, (xa+xb)/2), ((xa+xb)/2, xb))):
            m = (a + b)/2; t = math.tan(math.radians(30))*(b - a)/2
            pts = [on(s_, x, y) for x, y in ((a, -6.62), (m, -6.62 + t), (b, -6.62), (b, -7.22), (m, -7.22 - t), (a, -7.22))]
            shape[f"sidedoor{s_}{k}"] = (pts, [list(range(6))])
    return shape
shapes = (("BEFORE", with_doors(new, .80, 1.04)), ("AFTER", with_doors(after, .76, 1.02)))

def colour(n):
    return ("#2b8a3e" if n.startswith("nozzle_") else "#0c8599" if n.startswith("sidedoor") else "#1c4ed8" if n.startswith("bay_door")
            else "#d9480f" if n.startswith("wall_mid") else "#666")
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1750"><rect width="100%" height="100%" fill="white"/>']
def text(x, y, t, size=30): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}">{t}</text>')
def seg(a, b, c, w): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{w}"/>')
NOGEAR = lambda n: not (n.startswith(("well", "canopy")) or "gear" in n.lower() or "wheel" in n.lower())
def section(shape, y, cx, cy):                        # the body cut across at station y
    for n, (vs, polys) in shape.items():
        if not (n.startswith(("body", "bay_door", "cheek", "belly_aft"))): continue
        for q in polys:
            hits = []
            for a, b in zip(q, q[1:] + q[:1]):
                p, r = vs[a], vs[b]
                if (p.y - y)*(r.y - y) < 0: hits.append(p.lerp(r, (y - p.y)/(r.y - p.y)))
            if len(hits) == 2: seg(*[(cx + h.x*270, cy - h.z*270) for h in hits], colour(n), 3 if n.startswith("bay_door") else 2)
for col, (title, shape) in enumerate(shapes):
    cx = 450 + col*900
    text(cx - 60, 50, title, 40)
    text(cx - 400, 110, "CUT through the rear bay", 24); section(shape, -4.5, cx, 240)
    text(cx - 400, 600, "FROM BEHIND", 24)
    eye = Vector((0, -1, 0))
    for n, (vs, polys) in shape.items():
        if not NOGEAR(n): continue
        for a, b in lines(vs, polys, eye):
            if max(abs(a.x), abs(b.x)) <= 2.1: seg(*[(cx + p.x*200, 760 - p.z*200) for p in (a, b)], colour(n), 1 if colour(n) == "#666" else 2.2)
    text(cx - 400, 1090, "REAR HALF from below", 24)
    eye = Vector((.6, -.5, -.62)).normalized(); right = Vector((0, 0, 1)).cross(eye).normalized(); up = eye.cross(right)
    px = lambda p: (cx + 120*(p - Vector((0, -5.6, -.6))).dot(right), 1430 - 120*(p - Vector((0, -5.6, -.6))).dot(up))
    for n, (vs, polys) in shape.items():
        if not NOGEAR(n) or n.startswith("wing"): continue
        for a, b in lines(vs, polys, eye):
            if max(a.y, b.y) < -2 and max(abs(a.x), abs(b.x)) < 2: seg(px(a), px(b), colour(n), 1 if colour(n) == "#666" else 2.2)
seg((900, 20), (900, 1730), "#000", 2)
open(os.path.join(ROOT, "out", "mockup", "chamfer.svg"), "w").write("".join(svg) + "</svg>")
