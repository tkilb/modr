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
D = {o.name: data(o) for o in obs}
def pivot(n):
    vs = D[n][0]; top = max(v.z for v in vs); p = [v for v in vs if v.z > top-0.12]
    return sum(p, Vector())/len(p)
def stow(n, piv, deg):
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-piv)
    return [R @ v for v in D[n][0]], D[n][1]
def group(rx): return [n for n in D if re.match(rx, n) and not re.search("Door|door|Light", n)]
legs = {"main L": (group(r"(gear|wheel)_L"), "gear_L_sprung", 90), "main R": (group(r"(gear|wheel)_R"), "gear_R_sprung", 90),
        "nose": (group(r"(gear_F|wheel_F)"), "gear_F", 90), "nose aft": (group(r"(gear_F|wheel_F)"), "gear_F", -90)}
stowed = {}
for k, (names, top, deg) in legs.items():
    p = pivot(top); parts = [stow(n, p, deg) for n in names]; stowed[k] = parts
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
        if re.match(r"(gear|wheel)", n): draw(vs, f, view, "#1a7f37", 1.2)
        elif n.startswith("bay_door"): draw(vs, f, view, "#d9480f", 1.4)
        elif n.startswith(("fan_", "liftFan")): draw(vs, f, view, "#7048e8", 1.0)
        else: draw(vs, f, view, "#777", 0.8)
    for k in ("main L", "main R", "nose"):
        for vs, f in stowed[k]: draw(vs, f, view, "#c2185b", 1.2)
def text(x, y, t, col="#000"): out.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="24" fill="{col}">{t}</text>')
text(30, 40, "TOP (nose right), proposed 17 m"); text(30, 960, "SIDE")
for i, (t, c) in enumerate((("gear down", "#1a7f37"), ("gear folded", "#c2185b"), ("weapon bay doors", "#d9480f"), ("lift fan", "#7048e8"))): text(520+i*240, 40, t, c)
open(S + "/wire.svg", "w").write("".join(out) + "</svg>")
