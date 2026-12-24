import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def tree(pref):
    v, f = [], []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(pref):
            f += [[i+len(v) for i in p.vertices] for p in o.data.polygons]; v += [o.matrix_world @ q.co for q in o.data.vertices]
    return BVHTree.FromPolygons(v, f)
# the saved file is from before the bay and fan openings were cut, so the skin is whole
skins = [tree(p) for p in ("body", "cheek1")]
def inside(t, p):
    n, o = 0, p.copy()
    while True:
        h = t.ray_cast(o, Vector((0.0013, 0.0007, 1)).normalized())[0]
        if not h: return n % 2 == 1
        n += 1; o = h + Vector((0, 0, 1e-4))
D = 0.04
for y in (3.5, 3.0, 2.3, 1.6, 1.2, 0.5, -0.5, -1.5, -2.3, -3.5, -5.0):
    area = 0
    for i in range(45):
        for j in range(60):
            x, z = D*(i+.5), -1.3 + D*(j+.5)
            if 1.53 < y < 2.98 and x < 0.66: continue                 # lift fan
            if -6.85 < y < 1.45 and x < 0.63 and z < -0.42: continue  # belly bays
            if -2.4 < y < 1.3 and x > 1.24 and -0.70 < z < -0.34: continue   # side bay
            if any(inside(t, Vector((x, y, z))) for t in skins): area += D*D
    print("AREA y %+.1f  free per side %.2f m2" % (y, area))
