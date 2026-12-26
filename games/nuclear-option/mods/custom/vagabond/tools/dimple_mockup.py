# Before and after wires of a centre valley on the belly tail, like the one between the engine humps on top.
# Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/dimple_mockup.py
import bpy, bmesh, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
objs = [o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"]
before = {o.name: read(o) for o in objs if o.name.startswith(("belly_aft", "vent_door", "hood", "keel", "lip_hinge", "boom", "wall_mid", "bay_door_rear"))}
HALF, DEPTH, Y0, Y1 = .30, .10, -6.32, -7.15             # half width, depth, where it starts, where it is full depth
def lift(p):
    t = max(0.0, min(1.0, (Y0 - p.y)/(Y0 - Y1))); t = t*t*(3 - 2*t)
    return Vector((p.x, p.y, p.z + DEPTH*t*max(0.0, 1 - abs(p.x)/HALF)))
bm = bmesh.new(); bm.from_mesh(bpy.context.scene.collection.objects["belly_aft"].data)
for x in (-HALF, 0, HALF):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
bm.verts.index_update(); raw = [v.co.copy() for v in bm.verts]; faces = [[v.index for v in f.verts] for f in bm.faces]
after = dict(before); after["belly_aft"] = ([lift(p) for p in raw], faces)
for n in before:
    if n.startswith("belly_aft_end"): after[n] = ([lift(p) if abs(p.x) < HALF and p.z < -.55 else p for p in before[n][0]], before[n][1])
def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(5) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="2000"><rect width="100%" height="100%" fill="white"/>']
def line(a, b, c, w=2): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{w}"/>')
def label(x, y, t, s=24): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{s}">{t}</text>')
def colour(n): return "#c2185b" if n == "belly_aft" else "#2b8a3e" if n.startswith(("hood", "keel")) else "#1c7ed6" if n.startswith("vent") else "#999"
eye = Vector((.28, -.55, -.80)).normalized(); right = Vector((0, 0, 1)).cross(eye).normalized(); up = eye.cross(right); mid = Vector((0, -7.5, -.8))
for col, (title, shape) in enumerate((("BEFORE", before), ("AFTER", after))):
    x0 = col*900; label(x0+30, 45, title, 38)
    label(x0+30, 90, "from below and behind")
    for n, (vs, polys) in shape.items():
        for a, b in lines(vs, polys, eye):
            if a.y < -5.6 or b.y < -5.6:
                p, q = [(x0 + 450 + 300*(v - mid).dot(right), 480 - 300*(v - mid).dot(up)) for v in (a, b)]
                line(p, q, colour(n), 2.4 if n == "belly_aft" else 1.2)
    label(x0+30, 930, "straight from below (nose up)")
    for n, (vs, polys) in shape.items():
        for a, b in lines(vs, polys, Vector((0, 0, -1))):
            if min(a.y, b.y) > -8.2 and min(a.y, b.y) < -5.9 and max(a.y, b.y) < -5.0 and min(a.z, b.z) < -.5:
                line(*[(x0 + 450 + 240*v.x, 970 - 240*(v.y + 6.0)) for v in (a, b)], colour(n), 2 if n == "belly_aft" else 1.2)
    for row, y in enumerate((-6.7, -7.6)):
        top = 1700 + row*200
        label(x0+30, top - 60, f"slice across the belly, {'near the bay' if row == 0 else 'near the nozzles'}")
        vs, polys = shape["belly_aft"]
        for f in polys:
            pts = []
            for a, b in zip(f, f[1:] + f[:1]):
                p, q = vs[a], vs[b]
                if (p.y - y)*(q.y - y) < 0: pts.append(p.lerp(q, (y - p.y)/(q.y - p.y)))
            if len(pts) >= 2 and max(abs(v.x) for v in pts[:2]) < .985:
                base = min(v.z for v in before["belly_aft"][0] if abs(v.y - y) < .15)
                line(*[(x0 + 450 + 400*v.x, top - 400*(v.z - base)) for v in pts[:2]], "#c2185b", 3.5)
svg.append('<line x1="900" y1="20" x2="900" y2="1980" stroke="#000" stroke-width="2"/>')
open(os.path.join(ROOT, "out", "mockup", "dimple.svg"), "w").write("".join(svg) + "</svg>")
