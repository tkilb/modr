import bpy, pickle, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P = pickle.load(open("stock/irm_s2.pkl", "rb"))
v, f = [], []
for p in P:
    f += [[i+len(v) for i in t] for t in p["f"]]; v += [Vector(q) for q in p["v"]]
lo = Vector(min(q[i] for q in v) for i in range(3)); hi = Vector(max(q[i] for q in v) for i in range(3))
v = [q - (lo+hi)/2 for q in v]; size = hi - lo
print("SCYTHE size x %.2f length %.2f z %.2f" % (size.x, size.y, size.z))
av, af = [], []
for o in bpy.data.objects:
    if o.type == "MESH" and not o.name.startswith(("missile", "gear", "wheel", "VTOL")):
        af += [[i+len(av) for i in p.vertices] for p in o.data.polygons]; av += [o.matrix_world @ q.co for q in o.data.vertices]
air = BVHTree.FromPolygons(av, af)
def ok(c, roll):
    c_, s_ = math.cos(roll), math.sin(roll)
    w = [c + Vector((q.x*c_ - q.z*s_, q.y, q.x*s_ + q.z*c_)) for q in v]
    if air.overlap(BVHTree.FromPolygons(w, f)): return None
    for q in w[::7]:                       # must be inside the bay, not just outside the jet
        if not air.ray_cast(q, Vector((0, 0, 1)))[0]: return None
    return min(air.find_nearest(q)[3] for q in w)
def best(label, xs, ys, zs):
    res = []
    for roll in (0, math.pi/4):
        for x in xs:
            for y in ys:
                for z in zs:
                    c = ok(Vector((x, y, z)), roll)
                    if c is not None: res.append((c, x, y, z, roll))
    if not res: print("FIT", label, "DOES NOT FIT"); return
    c, x, y, z, roll = max(res)
    print("FIT %s fits: clearance %.3f m at x %.2f y %.2f z %.2f roll %d" % (label, c, x, y, z, round(math.degrees(roll))))
r = lambda a, b, d: [a + d*i for i in range(int(round((b-a)/d))+1)]
L = size.y
for name, ya, yb in (("front", -2.65, 1.45), ("rear", -6.7, -2.75)):
    best(name, r(0.14, 0.50, 0.03), r(ya + L/2 + 0.02, yb - L/2 - 0.02, 0.06), r(-0.90, -0.52, 0.03))
ya, yb = [float(t) for t in __import__("os").environ.get("SIDE", "-2.4,1.3").split(",")]
if yb - ya >= L: best("side", r(1.32, 1.52, 0.02), r(ya + L/2 + 0.01, yb - L/2 - 0.01, 0.02), r(-0.62, -0.44, 0.02))
