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

from collections import Counter
obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("missile", "gear", "wheel", "VTOL"))]
trees = {o.name: BVHTree.FromPolygons([o.matrix_world @ q.co for q in o.data.vertices], [list(p.vertices) for p in o.data.polygons]) for o in obs}
for x in (1.36, 1.40, 1.44, 1.48):
    for z in (-0.56, -0.53, -0.50):
        m = BVHTree.FromPolygons([Vector((x, -0.65, z)) + q for q in v], f)
        print("HIT", x, z, [n for n, t in trees.items() if t.overlap(m)])
for n in ("bay_door_side_up1", "bay_door_side_low1", "cheek1", "fan_duct_bay_side_up1", "wingR"):
    o = bpy.data.objects[n]; q = [o.matrix_world @ p.co for p in o.data.vertices if -1.0 < (o.matrix_world @ p.co).y < -0.3]
    if q: print("EXT", n, ["%.2f..%.2f" % (min(p[i] for p in q), max(p[i] for p in q)) for i in (0, 2)])
    else:
        a = [o.matrix_world @ p.co for p in o.data.vertices]; print("EXTALL", n, ["%.2f..%.2f" % (min(p[i] for p in a), max(p[i] for p in a)) for i in (0, 1, 2)])
