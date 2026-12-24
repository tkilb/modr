import bpy, pickle, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P = pickle.load(open("stock/scythe.pkl", "rb"))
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
def place(c, roll):
    c_, s_ = math.cos(roll), math.sin(roll)
    return BVHTree.FromPolygons([c + Vector((q.x*c_ - q.z*s_, q.y, q.x*s_ + q.z*c_)) for q in v], f)
L = size.y
for name, ya, yb in (("front", -2.65, 1.45), ("rear", -6.7, -2.75)):
    y = (ya+yb)/2
    spots = []
    for roll in (0, math.pi/4):
        for x in r(0.12, 0.54, 0.03):
            for z in r(-0.93, -0.51, 0.03):
                c = ok(Vector((x, y, z)), roll)
                if c is not None and c > 0.008: spots.append((c, x, z, roll))
    pair = None
    for a in spots:
        ta = place(Vector((a[1], y, a[2])), a[3])
        for b in spots:
            if b[1] > a[1] + 0.2 and (pair is None or min(a[0], b[0]) > pair[0]) and not ta.overlap(place(Vector((b[1], y, b[2])), b[3])): pair = (min(a[0], b[0]), a, b)
    if pair:
        print("PAIR", name, "two per half bay; clearance %.3f" % pair[0], ["x %.2f z %.2f roll %d" % (p[1], p[2], round(math.degrees(p[3]))) for p in pair[1:]], "y %.2f" % y)
    else: print("PAIR", name, "only one per half bay")
