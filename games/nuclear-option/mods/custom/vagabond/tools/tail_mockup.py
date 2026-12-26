# Wires of every agreed change: paddle tips and centre wedge flush with the fin ends, side door pairs. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/tail_mockup.py
import bpy, math, os, pickle
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
END, K, NX = -8.80, .7, .57
RECESS, RISE, OLD_EXIT, SPINE = .5, -6.6, -8.61, -6.9    # paddles stop RECESS short of END; SPINE: centre's front
objs = {o.name: ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
        for o in bpy.context.scene.collection.all_objects if o.type == "MESH" and not o.name.startswith(("fan_", "liner", "missile", "store", "liftFan"))}
parts = {q["name"]: q for q in pickle.load(open(os.path.join(ROOT, "stock", "multirole1.pkl"), "rb"))}
src = parts["nozzle_upper_R"]["v"] + parts["nozzle_lower_R"]["v"]
mid = [(min(v[i] for v in src) + max(v[i] for v in src))/2 for i in range(3)]
front, back = max(v[1] for v in src), min(v[1] for v in src)
hinge = END + RECESS + (front - back)*K
lob = [p for n, (vs, _) in objs.items() if n.startswith(("hood", "keel")) for p in vs]
ez = (min(p.z for p in lob) + max(p.z for p in lob))/2
new = {n: v for n, v in objs.items() if not n.startswith(("hood", "keel", "tvane"))}
for n in list(new):
    vs, f = new[n]
    if n.startswith("wall_mid"):           # a long slim spine, as on the Ifrit, ending level with the fins
        lo, hi = min(p.y for p in vs), max(p.y for p in vs)
        new[n] = ([Vector((p.x*.8, END + (p.y - lo)*(SPINE - END)/(hi - lo), p.z)) for p in vs], f)
    elif n.startswith(("body", "nacelle", "belly_aft")):     # squeeze everything behind the bay into the shorter tail
        new[n] = ([Vector((p.x, p.y if p.y > RISE else RISE + (max(p.y, OLD_EXIT) - RISE)*(hinge - RISE)/(OLD_EXIT - RISE), p.z)) for p in vs], f)
for s in (1, -1):
    for n in ("nozzle_upper_R", "nozzle_lower_R"):
        q = parts[n]
        new[f"{n}{s}"] = ([Vector((s*(NX + (v[0] - mid[0])*K), hinge + (v[1] - front)*K, ez + (v[2] - mid[2])*K)) for v in q["v"]], q["f"])
print(f"HINGE {hinge:.2f} exits move {hinge - max(min(p.y for p in lob), -8.61):.2f}")
def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(25) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
# the side doors, shut: two a side, pointed at both ends
from mathutils.bvhtree import BVHTree
v, f = [], []
for n in ("body", "belly_aft"):
    vs, polys = new[n]; f += [[i + len(v) for i in q] for q in polys]; v += vs
skin = BVHTree.FromPolygons(v, f)
def on(s, x, y):
    h = skin.ray_cast(Vector((s*x, y, -5)), Vector((0, 0, 1)))[0]
    return h if h else Vector((s*x, y, -.7))
Y0, Y1, XA, XB = -6.62, -7.22, .80, 1.04
for s_ in (1, -1):
    for k, (xa, xb) in enumerate(((XA, (XA+XB)/2), ((XA+XB)/2, XB))):
        m = (xa + xb)/2; t = math.tan(math.radians(30))*(xb - xa)/2
        pts = [on(s_, x, y) for x, y in ((xa, Y0), (m, Y0 + t), (xb, Y0), (xb, Y1), (m, Y1 - t), (xa, Y1))]
        new[f"sidedoor{s_}{k}"] = (pts, [list(range(6))])
nv, nf = new["nacelle1"]
duct = BVHTree.FromPolygons(nv, nf)
for y in (Y0, -6.9, Y1):
    h = duct.ray_cast(Vector((NX, y, -5)), Vector((0, 0, 1)))[0]
    print("ROOM y", y, "belly", round(on(1, NX, y).z, 2), "duct floor", round(h.z, 2) if h else None, "door skin", round(on(1, XA, y).z, 2), round(on(1, XB, y).z, 2))
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1900" height="2560"><rect width="100%" height="100%" fill="white"/>']
def colour(n):
    return ("#2b8a3e" if n.startswith("nozzle_") else "#0c8599" if n.startswith("sidedoor") else "#1c4ed8" if n.startswith("bay_door")
            else "#d9480f" if n.startswith("wall_mid") else "#999")
def view(title, ty, d, px):
    svg.append(f'<text x="30" y="{ty}" font-family="sans-serif" font-size="30">{title}</text>')
    for n, (vs, polys) in new.items():
        c = colour(n)
        for a, b in lines(vs, polys, d):
            (x1, y1), (x2, y2) = px(a), px(b)
            svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{.8 if c == "#999" else 2}"/>')
along = lambda p: 1900 - 60 - (8.2 - p.y)*100
view("SIDE (nose right)", 50, Vector((1, 0, 0)), lambda p: (along(p), 300 - p.z*100))
view("BOTTOM", 560, Vector((0, 0, -1)), lambda p: (along(p), 1000 - p.x*65))
view("TOP", 1500, Vector((0, 0, 1)), lambda p: (along(p), 1800 + p.x*65))
view("REAR", 2250, Vector((0, -1, 0)), lambda p: (950 + p.x*100, 2320 - p.z*100))
def arrow(a, b):
    (ax, ay), (bx, by) = a, b; L = math.hypot(bx-ax, by-ay); ux, uy = (bx-ax)/L, (by-ay)/L
    svg.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#e8590c" stroke-width="6"/>')
    svg.append(f'<polygon points="{bx+ux*14},{by+uy*14} {bx-uy*10},{by+ux*10} {bx+uy*10},{by-ux*10}" fill="#e8590c"/>')
side = lambda y, z: (1900 - 60 - (8.2 - y)*100, 300 - z*100)
rear = lambda x, z: (950 + x*100, 2320 - z*100)
for y, z in ((2.25, -1.2), (-6.92, -.95)):                 # hover thrust: lift fan and the two rear side jets
    arrow(side(y, z), side(y, z - .85))
arrow(rear(0, -1.2), rear(0, -1.9))
for sd in (1, -1): arrow(rear(sd*.93, -.85), rear(sd*1.35, -1.75))
for t, c, x in (("KR-67 paddles", "#2b8a3e", 450), ("side doors", "#0c8599", 700), ("bay doors", "#1c4ed8", 900), ("centre spine", "#d9480f", 1080), ("hover thrust", "#e8590c", 1320)):
    svg.append(f'<text x="{x}" y="50" font-family="sans-serif" font-size="26" fill="{c}">{t}</text>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "ifrit.svg"), "w").write("".join(svg) + "</svg>")
