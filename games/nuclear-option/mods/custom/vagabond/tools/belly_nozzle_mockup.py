# Animated line drawing of belly nozzles and KR-67 paddles over the rear half of the last build. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/belly_nozzle_mockup.py
# then: magick -delay 7 -loop 0 out/mockup/belly_frames/*.svg out/mockup/belly_nozzles.gif
import bpy, math, os, pickle
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "mockup", "belly_frames")
CUT, NX = -1.5, .57                      # draw aft of CUT; NX: duct centre line
Y0, Y1 = -6.70, -7.45                    # side door front and back
XA, XB, SPLAY = .82, 1.03, 25            # its lower and upper edges, and the jet's angle out from straight down           # belly door front, back, half width
K_NOZ, FIN_END = .7, -8.80               # KR-67 paddle scale; their tips finish level with the fins
scene = bpy.context.scene
def world(o): return [o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]
def tree(*names):
    v, f = [], []
    for n in names:
        a, b = world(scene.collection.all_objects[n]); f += [[i + len(v) for i in q] for q in b]; v += a
    return BVHTree.FromPolygons(v, f)
def hit(t, x, y, up=True):
    h = t.ray_cast(Vector((x, y, -5 if up else 5)), Vector((0, 0, 1 if up else -1)))[0]
    return h.z if h else None
skin = tree("belly_aft", "body")
duct = tree("liner1")
def belly(y, x=NX): return hit(skin, x, y)
def duct_z(y):                           # duct floor and roof
    lo = hit(duct, NX, y); hi = hit(duct, NX, y, False)
    if lo is None or hi is None or hi - lo < .1: lo, hi = hit(tree("nacelle1"), NX, y), hit(tree("nacelle1"), NX, y, False)
    return lo, hi
for y in (Y0, -7.2, Y1):
    lo, hi = duct_z(y); print(f"ROOM y {y} belly {belly(y):.2f} duct floor {lo:.2f} roof {hi:.2f} between {lo - belly(y):.2f}")

FLOOR0, FLOOR1 = duct_z(Y0)[0], duct_z(Y1)[0]
ROOF = min(duct_z(y)[1] for y in (Y0, -7.1))
def flap(t):                             # in the duct floor, hinged at its back edge; its front rises to the roof
    hinge = Vector((0, Y1, FLOOR1)); front = Vector((0, Y0, FLOOR0))
    L = (front - hinge).length; a0 = math.atan2(front.z - hinge.z, front.y - hinge.y)
    a1 = math.asin(max(-1, min(1, (ROOF - hinge.z)/L))); a = a0 + (a1 - a0)*t
    return hinge, hinge + Vector((0, L*math.cos(a), L*math.sin(a)))

def on_skin(s, x, y): return Vector((s*x, y, hit(skin, s*x, y)))
def leaf(s, xa, xb):                     # one door, pointed at both ends like the rear bay's
    mid = (xa + xb)/2; tooth = math.tan(math.radians(30))*(xb - xa)/2
    return [on_skin(s, x, y) for x, y in ((xa, Y0), (mid, Y0 + tooth), (xb, Y0), (xb, Y1), (mid, Y1 - tooth), (xa, Y1))]
XM = (XA + XB)/2
def outline(s): return leaf(s, XA, XM), leaf(s, XM, XB)
def doors(s, t):                         # two doors a side, split down the middle, hinged along their outer edges
    out = []
    for p, edge in zip(outline(s), ((0, 5), (2, 3))):
        a = p[edge[0]]; axis = (p[edge[1]] - a).normalized()
        opts = [[Matrix.Translation(a) @ Matrix.Rotation(math.radians(sg*95*t), 4, axis) @ Matrix.Translation(-a) @ q for q in p] for sg in (1, -1)]
        out.append(min(opts, key=lambda r: sum(q.z for q in r)))
    return out
def jet(s, length): return Vector((s*math.sin(math.radians(SPLAY)), 0, -math.cos(math.radians(SPLAY))))*length
def mouth(s): return sum(sum(outline(s), []), Vector())/12
def vanes(s, t):                         # swing from raked aft to the splay angle as the share rises
    out = []
    for k in range(4):
        y = Y0 - .1 - k*(Y0 - Y1 - .2)/3
        a = math.radians(55*(1 - t))
        d = Vector((0, -.045*math.sin(a), -.045*math.cos(a)))
        ends = [on_skin(s, x, y) - jet(s, .07) for x in (XA + .02, XB - .02)]
        out.append([ends[0] - d, ends[1] - d, ends[1] + d, ends[0] + d])
    return out
parts = {q["name"]: q for q in pickle.load(open(os.path.join(ROOT, "stock", "multirole1.pkl"), "rb"))}
src = parts["nozzle_upper_R"]["v"] + parts["nozzle_lower_R"]["v"]
MX = (min(v[0] for v in src) + max(v[0] for v in src))/2; MY = max(v[1] for v in src)
MZ = (min(v[2] for v in src) + max(v[2] for v in src))/2
HINGE_Y = FIN_END + (MY - min(v[1] for v in src))*K_NOZ
EXIT_Z = sum(duct_z(HINGE_Y)[:2])/2
def paddles(s, t):                       # (points, polygons) of the two KR-67 paddles, closing as the share rises
    out = []
    for name, sg in (("nozzle_upper_R", 1), ("nozzle_lower_R", -1)):
        q = parts[name]
        pts = [Vector((s*(NX + (v[0] - MX)*K_NOZ), HINGE_Y + (v[1] - MY)*K_NOZ, EXIT_Z + (v[2] - MZ)*K_NOZ)) for v in q["v"]]
        hinge = Vector((0, HINGE_Y, EXIT_Z + sg*.17))
        M = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(sg*11.5*t), 4, "X") @ Matrix.Translation(-hinge)
        out.append(([M @ p for p in pts], q["f"]))
    return out
def feature(vs, faces, d):
    e = {}
    for f in faces:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            key = tuple(sorted((tuple(round(c, 4) for c in vs[a]), tuple(round(c, 4) for c in vs[b]))))
            e.setdefault(key, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(20) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)

def edges(o):
    vs, polys = world(o); e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]): e.setdefault((min(a, b), max(a, b)), []).append(n)
    return vs, e
SKIP = ("fan_", "liner", "missile", "store", "liftFan", "hood", "keel", "tvane")
meshes = [(o.name,) + edges(o) for o in scene.collection.all_objects if o.type == "MESH" and not o.name.startswith(SKIP + ("vfin",))]
def clip(a, b):
    if a.y > CUT and b.y > CUT: return None
    if a.y > CUT: a = a.lerp(b, (a.y - CUT)/(a.y - b.y))
    if b.y > CUT: b = b.lerp(a, (b.y - CUT)/(b.y - a.y))
    return a, b

# view from below, behind and to the side
view = Vector((.55, -.5, -.67)).normalized()          # towards the eye
right = Vector((0, 0, 1)).cross(view).normalized(); up = view.cross(right)
def iso(p): return (800 + 120*(p - Vector((0, -5.3, -.6))).dot(right), 1010 - 120*(p - Vector((0, -5.3, -.6))).dot(up))
base = []
for name, vs, e in meshes:
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(view) > 0) != (ns[1].dot(view) > 0):
            c = clip(vs[a], vs[b])
            if c and not name.startswith(("vfin", "boom", "wing")) and min(c[0].y, c[1].y) < HINGE_Y - .02 and max(abs(c[0].x), abs(c[1].x)) < 1.0:
                c = None
            if c: base.append((iso(c[0]), iso(c[1])))
def line(a, b, col, w=1.0, dash=""):
    return f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash}" stroke-linecap="round"/>'
def poly(pts, col, w=2.2, fill="none"):
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polygon points="{d}" fill="{fill}" fill-opacity=".35" stroke="{col}" stroke-width="{w}"/>'
def text(x, y, s, col="#000", size=26): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="{col}">{s}</text>'
def arrow(a, b, col="#e8590c", w=6):
    ax, ay, bx, by = *a, *b; L = math.hypot(bx-ax, by-ay)
    if L < 8: return ""
    ux, uy = (bx-ax)/L, (by-ay)/L
    return line(a, (bx - ux*12, by - uy*12), col, w) + poly([(bx, by), (bx - ux*18 - uy*9, by - uy*18 + ux*9), (bx - ux*18 + uy*9, by - uy*18 - ux*9)], col, 1, col)

def side(p): return (800 + 210*(p.y + 6.6), 290 - 210*(p.z + .5))     # nose right
def frame(t):
    pct = round(t*100)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1960"><rect width="100%" height="100%" fill="white"/>']
    s.append(text(30, 40, "CUTAWAY through the right duct (nose right)"))
    ys = [-3.6 - i*.1 for i in range(int((-3.6 - HINGE_Y)/.1) + 1)] + [HINGE_Y]
    for a, b in zip(ys, ys[1:]):
        za, zb = belly(a), belly(b)
        if za is not None and zb is not None and abs(za - zb) < .12 and max(za, zb) < -.6 and True:
            s.append(line(side(Vector((0, a, za))), side(Vector((0, b, zb))), "#333", 2))
        for k in (0, 1):
            p, q = duct_z(a)[k], duct_z(b)[k]
            if p is not None and q is not None and a < -5.0 and True:
                s.append(line(side(Vector((0, a, p))), side(Vector((0, b, q))), "#888", 1.5))
        top = hit(skin, NX, a, False), hit(skin, NX, b, False)
        if None not in top and abs(top[0] - top[1]) < .12: s.append(line(side(Vector((0, a, top[0]))), side(Vector((0, b, top[1]))), "#333", 2))
    bay = [(-6.52, -1.16), (-3.6, -1.17), (-3.6, -.42), (-6.34, -.42)]
    s.append(poly([side(Vector((0, y, z))) for y, z in bay], "#1c4ed8", 2))
    s.append(text(1150, side(Vector((0, 0, -.8)))[1], "rear bay", "#1c4ed8"))
    h, f = flap(t); s.append(line(side(h), side(f), "#c2185b", 7))
    s += [poly([side(p) for p in d], "#0c8599", 2.5, "#0c8599") for d in doors(1, t)]
    if t > 0:
        for v in vanes(1, t): s.append(line(side(v[0]), side(v[3]), "#7048e8", 4))
    for vs, faces in paddles(1, t):
        s += [line(side(a), side(b), "#2b8a3e", 2.5) for a, b in feature(vs, faces, Vector((1, 0, 0)))]
    mid = duct_z(-7.0); zc = (mid[0] + mid[1])/2
    s.append(arrow(side(Vector((0, -5.2, zc))), side(Vector((0, -6.55, zc)))))
    tip = Vector((0, FIN_END - .05, EXIT_Z))
    s.append(arrow(side(tip), side(tip - Vector((0, 1.3*(1-t), 0)))))
    for y in (-6.9, -7.25):
        a = on_skin(1, (XA + XB)/2, y); s.append(arrow(side(a), side(a + jet(1, .9*t))))
    s.append(text(30, 130, f"{pct}%", "#e8590c", 80))
    s.append(f'<rect x="30" y="160" width="300" height="22" fill="none" stroke="#000" stroke-width="2"/>')
    s.append(f'<rect x="30" y="160" width="{3*pct}" height="22" fill="#e8590c"/>')
    s.append(text(30, 215, f"out the back {100-pct}%", "#000", 22)); s.append(text(30, 245, f"out the sides {pct}%", "#000", 22))
    s.append(text(30, 275, f"doors {round(95*t)} deg of 95", "#0c8599", 22))
    for i, (col, label) in enumerate((("#2b8a3e", "KR-67 paddles"), ("#c2185b", "duct flap"), ("#0c8599", "side doors"), ("#7048e8", "vanes"), ("#e8590c", "exhaust"))):
        s.append(text(700 + i*180, 40, label, col, 22))
    s.append(line((0, 560), (1600, 560), "#bbb", 2))
    s.append(text(30, 605, "REAR HALF from below"))
    s += [line(a, b, "#999", .8) for a, b in base]
    for sd in (1, -1):
        for vs, faces in paddles(sd, t):
            s += [line(iso(a), iso(b), "#2b8a3e", 2) for a, b in feature(vs, faces, view)]
        for d in doors(sd, t): s.append(poly([iso(p) for p in d], "#0c8599", 2.5, "#0c8599"))
        s += [poly([iso(p) for p in d], "#0c8599", 1.5) for d in outline(sd)]
        if t > .2:
            for v in vanes(sd, t): s.append(poly([iso(p) for p in v], "#7048e8", 1.5))
        c = mouth(sd); s.append(arrow(iso(c), iso(c + jet(sd, 1.4*t))))
        back = Vector((sd*NX, FIN_END - .05, EXIT_Z))
        s.append(arrow(iso(back), iso(back - Vector((0, 1.1*(1-t), 0)))))
    s.append(line((0, 1420), (1600, 1420), "#bbb", 2)); s.append(text(30, 1465, "FROM BEHIND: the tripod"))
    s += [line(a, b, "#999", .8) for a, b in rear_base]
    s.append(line(back_view(Vector((-4, 0, -1.97))), back_view(Vector((4, 0, -1.97))), "#000", 2, "10 8"))
    fan = Vector((0, 0, -1.2)); s.append(arrow(back_view(fan), back_view(fan - Vector((0, 0, .75*t))), "#7048e8", 9))
    for sd in (1, -1):
        s += [poly([back_view(p) for p in d], "#0c8599", 2.5, "#0c8599") for d in doors(sd, t)]
        for p, q in ((XA, -.62), (XB, -.34)):          # the short side branch off the duct
            s.append(line(back_view(Vector((sd*(NX + .2), 0, q))), back_view(on_skin(sd, p, -7.0)), "#c2185b", 2, "6 5"))
        c = mouth(sd); s.append(arrow(back_view(c), back_view(c + jet(sd, 1.1*t)), "#e8590c", 9))
    s.append(text(720, 1930, "lift fan (front)", "#7048e8", 22)); s.append(text(1180, 1930, "rear side jets, 25 deg out", "#e8590c", 22))
    return "".join(s) + "</svg>"
def back_view(p): return (800 + 210*p.x, 1640 - 150*(p.z + .2))
rear_base = []
for name, vs, e in meshes:
    for (a, b), ns in e.items():
        d = Vector((0, -1, 0))
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0):
            if vs[a].y < CUT and vs[b].y < CUT and max(abs(vs[a].x), abs(vs[b].x)) < 3.6 and max(vs[a].z, vs[b].z) < .9:
                rear_base.append((back_view(vs[a]), back_view(vs[b])))
os.makedirs(OUT, exist_ok=True)
def ramp(a, b, n): return [a + (b - a)*i/n for i in range(1, n)]
seq = [0]*10 + ramp(0, .45, 9) + [.45]*20 + ramp(.45, 1, 11) + [1]*14 + ramp(1, 0, 18)
for n, t in enumerate(seq):
    open(os.path.join(OUT, f"{n:03}.svg"), "w").write(frame(t))
print("FRAMES", len(seq), "hinge", round(HINGE_Y, 2), "at45", seq.index(.45))
