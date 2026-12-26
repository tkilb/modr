# Before and after wires of the wing root blend: one edge from the intake lip into the wing's leading edge, the intake
# shoulder flowing into the wing's top, a small fillet underneath. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/root_mockup.py
import bpy, math, os, ast
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "src", "front.py")).read()
INTAKE = ast.literal_eval(src[src.index("INTAKE = [")+9: src.index("def unstretched(")].strip())
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
M = {o.name: read(o) for o in bpy.context.scene.collection.all_objects if o.type == "MESH" and o.name in ("body", "cheek1", "wingR", "lip1", "canopy")}
wing = BVHTree.FromPolygons(*M["wingR"])
def lerp(x, pts):
    pts = sorted(pts)
    if x <= pts[0][0]: return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b: return p + (q-p)*(x-a)/(b-a)
    return pts[-1][1]
def station(y): return [lerp(y, [(k[0], k[i]) for k in INTAKE]) for i in range(1, 9)]
EDGE = [(4.1, 1.58), (2.6, 1.72), (1.2, 1.95), (-.2, 2.35), (-1.0, 3.30)]     # y, x: lip corner into the leading edge
def wz(x, y, top):
    h = wing.ray_cast(Vector((x, y, 3 if top else -3)), Vector((0, 0, -1 if top else 1)))[0]
    return h.z if h else None
def bez(a, b, c, d, n=14):
    return [a*(1-t)**3 + b*3*t*(1-t)**2 + c*3*t*t*(1-t) + d*t**3 for t in (i/n for i in range(n+1))]
def section_after(y):                                    # points (x, z) as Vectors: top from spine side out, then under
    xp, zp, xo, zo, xl, zl, xb, zb = station(y)
    top0, low = Vector((xp, zp)), Vector((xl, zl))
    x = max(lerp(y, EDGE), xo)
    wt = wz(min(2.45, x + .5), y, True)
    if wt is not None and y < .9:                        # on the wing: shoulder flows into its top, fillet under it
        xt, xu = 2.45, 2.0
        zt, zu = wz(xt, y, True), wz(xu, y, False)
        if zt is not None and zu is not None:
            return (bez(top0, top0 + Vector((.55, -.02)), Vector((xt - .55, zt + .03)), Vector((xt, zt))),
                    bez(low, low + Vector((.10, .30)), Vector((xu - .35, zu)), Vector((xu, zu))))
    edge = Vector((x, -.09))
    return (bez(top0, top0 + Vector((.35, 0)), edge + Vector((-.3, .16)), edge),
            bez(low, low + Vector((.12, .30)), edge + Vector((-.14, -.12)), edge))
def cut_y(name, y):
    vs, polys = M[name]
    for f in polys:
        pts = []
        for a, b in zip(f, f[1:] + f[:1]):
            p, q = vs[a], vs[b]
            if (p.y - y)*(q.y - y) < 0: pts.append(p.lerp(q, (y - p.y)/(q.y - p.y)))
        if len(pts) >= 2: yield pts[0], pts[1]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="2450"><rect width="100%" height="100%" fill="white"/>']
def line(a, b, c, w=2): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{w}"/>')
def label(x, y, t, s=24): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
CUTS = (2.6, 0.4, -1.2, -2.8)
for col, title in enumerate(("BEFORE", "AFTER")):
    x0 = col*900; label(x0+30, 45, title, 38)
    label(x0+30, 90, "from above, right side (nose right)")
    to = lambda p: (x0 + 450 + (p[1] - .5)*105, 130 + p[0]*105)
    for name, c in (("body", "#999"), ("cheek1", "#1c7ed6"), ("wingR", "#2b8a3e")):
        vs, polys = M[name]; e = {}
        for f in polys:
            n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
            if n.length > 1e-12: n.normalize()
            for a, b in zip(f, f[1:] + f[:1]):
                k = tuple(sorted((tuple(round(q, 3) for q in vs[a]), tuple(round(q, 3) for q in vs[b])))); e.setdefault(k, []).append(n)
        for (a, b), ns in e.items():
            if (len(ns) != 2 or (ns[0].z > 0) != (ns[1].z > 0) or ns[0].angle(ns[1], 0) > math.radians(25)) \
                    and -3.6 < a[1] < 4.6 and -3.6 < b[1] < 4.6 and max(a[0], b[0]) > -.02 and max(a[0], b[0]) < 3.8:
                line(to(a), to(b), c, 1.5)
    if col:
        for pts in ([(x, y) for y, x in EDGE],): 
            for a, b in zip(pts, pts[1:]): line(to(a), to(b), "#c2185b", 5)
        flow = [(2.45, y) for y in (.9, -.5, -2.0, -3.2)]
        for a, b in zip(flow, flow[1:]): line(to(a), to(b), "#d9480f", 4)
    for y in CUTS: line(to((0, y)), to((3.8, y)), "#bbb", 1)
    for row, y in enumerate(CUTS):
        top = 640 + row*450
        label(x0+30, top, f"slice {'ABCD'[row]} (seen from the front), {y:+.1f} m")
        t = lambda p: (x0 + 60 + p[0]*250, top + 130 - p[1]*250)
        for name, c in (("body", "#999"), ("cheek1", "#1c7ed6"), ("wingR", "#2b8a3e")):
            if col and name == "cheek1": continue
            for a, b in cut_y(name, y):
                if a.x > -.02 and a.x < 3.2: line(t((a.x, a.z)), t((b.x, b.z)), c, 2.4)
        if col:
            up, under = section_after(y)
            for pts, c in ((up, "#c2185b"), (under, "#d9480f")):
                for a, b in zip(pts, pts[1:]): line(t(a), t(b), c, 4)
        label(t((2.95, 0))[0], top + 60, "", 10)
    for row, y in enumerate(CUTS):
        p = to((3.8, y)); label(p[0]-8, p[1]+28, "ABCD"[row], 24)
svg.append('<line x1="900" y1="20" x2="900" y2="2430" stroke="#000" stroke-width="2"/>')
open(os.path.join(ROOT, "out", "mockup", "root.svg"), "w").write("".join(svg) + "</svg>")
