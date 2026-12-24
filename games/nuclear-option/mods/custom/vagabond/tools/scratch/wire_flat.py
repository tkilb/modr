import bpy, math, sys, re
from mathutils import Vector, Matrix
S = sys.argv[sys.argv.index("--")+1]
def T(y):   # proposed 17 m: tail comes forward 0.8 m
    if y >= 1.4: return y
    if y <= -6.5: return y + 0.8
    return y + 0.8*(1.4-y)/7.9
obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("missile", "fan_duct_bay", "fan_duct_throat", "liner"))]
def data(o):
    M = o.matrix_world
    vs = [M @ v.co for v in o.data.vertices]
    name = o.name
    if not re.match(r"(wing|bay_door|gear|wheel|liftFan)", name):
        for v in vs: v.y = T(v.y)
        if name.startswith("boom"):
            for v in vs: v.y = max(v.y, -9.1)
    if re.match(r"(gear|wheel)_[LR]", name):
        for v in vs: v.y += 0.5
    return vs, [list(p.vertices) for p in o.data.polygons]
D = {o.name: data(o) for o in obs if not re.match(r"(gear|wheel)", o.name)}
import pickle
GROUND = -1.97
V = {p["name"]: p for p in pickle.load(open("stock/vagrant.pkl", "rb")) if re.search(r"(gear|wheel)", p["name"], re.I) and not re.search(r"door|light|LOD", p["name"], re.I)}
def place(rx, wheel, y_at):
    w = V[wheel]["v"]; dy = y_at - (min(q[1] for q in w)+max(q[1] for q in w))/2; dz = GROUND - min(q[2] for q in w)
    for n, p in V.items():
        if re.search(rx, n): D[n] = ([Vector((x, y+dy, z+dz)) for x, y, z in p["v"]], p["f"])
place(r"_[LR](_|\d|$)", "VTOLTrainer1_wheel_L", -5.5); place(r"_F(_|$)", "VTOLTrainer1_wheel_F", 4.4)
for n, (vs, f) in D.items():                     # main gear 0.22 m further out per side
    if re.search(r"(gear|wheel)", n, re.I) and not re.search(r"_F(_|$)", n):
        for v in vs: v.x += math.copysign(0.22, v.x)
for d in (o for o in obs if o.name.startswith("bay_door")):
    low = min((d.matrix_world @ v.co).z for v in d.data.vertices)
    print("CLOSED", d.name, round(low, 2))
def pivot(n):
    vs = D[n][0]; top = max(v.z for v in vs); p = [v for v in vs if v.z > top-0.12]
    return sum(p, Vector())/len(p)
def stow(n, piv, deg):
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-piv)
    return [R @ v for v in D[n][0]], D[n][1]
def side_of(rx): return [n for n in D if re.search(r"(gear|wheel)", n, re.I) and re.search(rx, n)]
legs = {"main L": (side_of(r"_L(_|\d|$)"), "gear_L_sprung1", 90), "main R": (side_of(r"_R(_|\d|$)"), "VTOLTrainer1_gear_R_sprung", 90),
        "nose": (side_of(r"_F(_|$)"), "VTOLTrainer1_gear_F_sprung", -90)}
stowed = {}
from mathutils.bvhtree import BVHTree
sv, sf = [], []
for n, (vs, f) in D.items():
    if n.startswith(("body", "wing", "boom", "cheek", "nacelle")):
        sf += [[i+len(sv) for i in face] for face in f]; sv += vs
SKIN_TREE = BVHTree.FromPolygons(sv, sf)
for k, (names, top, deg) in legs.items():
    p = pivot(top); parts = [stow(n, p, deg) for n in names]; stowed[k] = parts
    if k.startswith("main"):
        side = k[-1]; leg = D[f"VTOLTrainer1_gear_{side}_unsprung"][0]
        c = Vector(((min(v.x for v in leg)+max(v.x for v in leg))/2, (min(v.y for v in leg)+max(v.y for v in leg))/2, 0))
        def fold(leg_deg, twist):                   # wheel and lower leg turn about the leg, then the leg folds forward
            tw = Matrix.Translation(c) @ Matrix.Rotation(math.radians(twist), 4, "Z") @ Matrix.Translation(-c)
            R = Matrix.Translation(p) @ Matrix.Rotation(math.radians(leg_deg), 4, "X") @ Matrix.Translation(-p)
            return [([R @ ((tw @ v) if re.search(r"wheel|unsprung", n) else v) for v in D[n][0]], D[n][1]) for n in names]
        def poke(ps):                                # how far the folded gear sticks out of the skin
            up = down = out = 0.0
            for vs, _ in ps:
                for v in vs:
                    hi = SKIN_TREE.ray_cast(Vector((v.x, v.y, 3)), Vector((0, 0, -1)))[0]
                    lo = SKIN_TREE.ray_cast(Vector((v.x, v.y, -3)), Vector((0, 0, 1)))[0]
                    if not hi: out += 1; continue
                    up = max(up, v.z - hi.z); down = max(down, lo.z - v.z)
            return up, down, out
        tried = []
        for leg_deg in range(86, 101, 2):
            for twist in (90, -90):
                ps = fold(leg_deg, twist); u, d_, o_ = poke(ps); tried.append((o_, max(u, d_), u, d_, leg_deg, twist, ps))
        o_, _, u, d_, leg_deg, twist, parts = min(tried, key=lambda t: (t[0], t[1]))
        stowed[k] = parts
        print("FIT", k, "fold", leg_deg, "twist", twist, "pokes above", round(u, 2), "below", round(d_, 2), "points outside planform", int(o_))
        print("UPRIGHT", k, "above/below/outside", [round(float(x), 2) for x in poke([stow(n, p, 90) for n in names])])
    a = [v for vs, _ in parts for v in vs]
    print("STOW", k, "pivot", [round(c, 2) for c in p], " ".join(f"{ax} {min(v[i] for v in a):+.2f}..{max(v[i] for v in a):+.2f}" for i, ax in enumerate("xyz")))
def lines(vs, faces, view):
    d = Vector((0, 0, 1)) if view == "top" else Vector((1, 0, 0))
    edges = {}
    for f in faces:
        n = (vs[f[1]]-vs[f[0]]).cross(vs[f[2]]-vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:]+f[:1]): edges.setdefault((min(a, b), max(a, b)), []).append(n)
    for (a, b), ns in edges.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield vs[a], vs[b]
K, W = 80, 1600
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="1500"><rect width="100%" height="100%" fill="white"/>']
def px(v, view): return (W-60 - (8.2-v.y)*K, (520 - v.x*K) if view == "top" else (1230 - v.z*K))
def draw(vs, faces, view, col, w, dash=""):
    for a, b in lines(vs, faces, view):
        (x1, y1), (x2, y2) = px(a, view), px(b, view)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}" {dash}/>')
for view in ("top", "side"):
    for n, (vs, f) in D.items():
        if re.search(r"(gear|wheel)", n, re.I): draw(vs, f, view, "#1a7f37", 1.2)
        elif n.startswith("bay_door"): draw(vs, f, view, "#d9480f", 1.4)
        elif n.startswith(("fan_", "liftFan")): draw(vs, f, view, "#7048e8", 1.0)
        else: draw(vs, f, view, "#777", 0.8)
    out.append(f'<line x1="0" x2="{W}" y1="{1230-GROUND*K}" y2="{1230-GROUND*K}" stroke="#000" stroke-dasharray="10 8"/>') if view == "side" else None
    for k in legs:
        for vs, f in stowed[k]: draw(vs, f, view, "#c2185b", 1.2)
def text(x, y, t, col="#000"): out.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="24" fill="{col}">{t}</text>')
text(30, 40, "TOP (nose right), 17 m, wheels turn flat"); text(30, 960, "SIDE")
for i, (t, c) in enumerate((("gear down", "#1a7f37"), ("gear folded", "#c2185b"), ("weapon bay doors", "#d9480f"), ("lift fan", "#7048e8"))): text(520+i*240, 40, t, c)
open(S + "/wire.svg", "w").write("".join(out) + "</svg>")

for d in (o for o in obs if o.name.startswith("bay_door")):
    pts = [v.co for v in d.data.vertices]; side = 1 if sum(p.x for p in pts) > 0 else -1
    if "side" in d.name: continue
    hz = [p.z for p in pts if abs(abs(p.x)-0.63) < 0.03]; h = Vector((side*0.63, 0, sum(hz)/len(hz)))
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-92*side), 4, "Y") @ Matrix.Translation(-h)
    print("OPEN", d.name, "lowest", round(min((R @ p).z for p in pts), 2), "ground", GROUND)

names = legs["main L"][0]
for n, (vs, _) in zip(names, stowed["main L"]):
    u = d_ = -9
    for v in vs:
        hi = SKIN_TREE.ray_cast(Vector((v.x, v.y, 3)), Vector((0, 0, -1)))[0]; lo = SKIN_TREE.ray_cast(Vector((v.x, v.y, -3)), Vector((0, 0, 1)))[0]
        if hi: u = max(u, v.z-hi.z); d_ = max(d_, lo.z-v.z)
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    print("PART", n, "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f above %.2f below %.2f" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), u, d_))

p = pivot("gear_L_sprung1"); names = legs["main L"][0]
leg = D["VTOLTrainer1_gear_L_unsprung"][0]
c = Vector(((min(v.x for v in leg)+max(v.x for v in leg))/2, (min(v.y for v in leg)+max(v.y for v in leg))/2, 0))
res = []
for dz in (0, -0.05, -0.1, -0.15, -0.2, -0.25, -0.3):
    for a in range(84, 103, 1):
        tw = Matrix.Translation(c) @ Matrix.Rotation(math.pi/2, 4, "Z") @ Matrix.Translation(-c)
        R = Matrix.Translation((0, 0, dz)) @ Matrix.Translation(p) @ Matrix.Rotation(math.radians(a), 4, "X") @ Matrix.Translation(-p)
        u = d_ = 0.0; outside = 0
        for n in names:
            for v0 in D[n][0]:
                v = R @ ((tw @ v0) if re.search(r"wheel|unsprung", n) else v0)
                hi = SKIN_TREE.ray_cast(Vector((v.x, v.y, 3)), Vector((0, 0, -1)))[0]; lo = SKIN_TREE.ray_cast(Vector((v.x, v.y, -3)), Vector((0, 0, 1)))[0]
                if not hi: outside += 1; continue
                u = max(u, v.z-hi.z); d_ = max(d_, lo.z-v.z)
        res.append((outside, max(u, d_), u+d_, dz, a, u, d_))
for dz in (0, -0.1, -0.2, -0.3):
    o, m, _, _, a, u, d_ = min(r for r in res if r[3] == dz)
    print("BEST drop", -dz, "fold", a, "above %.2f below %.2f outside %d" % (u, d_, o))
o, m, _, dz, a, u, d_ = min(res); print("BEST overall drop", -dz, "fold", a, "above %.2f below %.2f" % (u, d_))
