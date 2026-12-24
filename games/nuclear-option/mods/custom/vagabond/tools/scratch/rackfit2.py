import bpy, pickle, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = pickle.load(open(sys.argv[sys.argv.index("--")+1], "rb"))
av, af = [], []
for o in bpy.data.objects:
    if o.type == "MESH" and not o.name.startswith(("missile", "gear", "wheel", "VTOL")):
        af += [[i+len(av) for i in p.vertices] for p in o.data.polygons]; av += [o.matrix_world @ q.co for q in o.data.vertices]
air = BVHTree.FromPolygons(av, af)
TABLE = [("2x AAM-29 Scythe", "AAM2_double_internal"), ("1x AGM-68", "AGM_heavy_internal"), ("2x AAM-36 Scimitar", "AAM4_double_internal_compact"), ("2x MMR-S3", "AAM1_double_internal"), ("2x GPO-500", "bomb_500_internalx2"), ("1x GPO-N", "nuclearBomb1_internal"), ("2x GPO-N", "nuclearBomb1_internalx2"),
         ("6x PAB-125", "bomb_125_internalx6"), ("3x PAB-250", "bomb_250_internalx3"), ("3x PAB-250LR", "bomb_250_glide_internalx3"),
         ("6x PAB-80LR", "bomb_glide1_six_internal"), ("2x AGM-68", "AGM_heavy_internalx2"), ("3x MMR-S3", "AAM1_internalx3"),
         ("4x IRM-S2", "AAM3_quad_internal"), ("3x AAM-29 Scythe", "AAM2_triple_internal"), ("3x AAM-36 Scimitar", "AAM4_triple_internal")]
r = lambda a, b, d: [a + d*i for i in range(int((b-a)/d + 1e-6)+1)] if b >= a else []
for label, key in TABLE:
    v, f = [], []
    for p in R[key]:
        f += [[i+len(v) for i in t] for t in p["f"]]; v += [Vector(q) for q in p["v"]]
    ylo, yhi = min(q.y for q in v), max(q.y for q in v); zlo, zhi = min(q.z for q in v), max(q.z for q in v)
    row = []
    for name, ya, yb in (("front", -2.65, 1.45), ("rear", -6.7, -2.75)):
        best = None
        for dy in r(ya - ylo + 0.02, yb - yhi - 0.02, 0.1):
            for top in r(-0.62, -0.42, 0.02):                      # height of the rack's highest point
                off = Vector((0, dy, top - zhi)); w = [q + off for q in v]
                if air.overlap(BVHTree.FromPolygons(w, f)): continue
                if not all(air.ray_cast(q, Vector((0, 0, 1)))[0] for q in w[::11]): continue
                c = min(air.find_nearest(q)[3] for q in w[::3])
                if best is None or c > best[0]: best = (c, dy, top - zhi)
        row.append(f"{name} " + (f"YES {best[0]*100:.0f} cm (y {best[1]:.2f} z {best[2]:.2f})" if best else "NO"))
    print(f"FIT {label:20s} {yhi-ylo:.2f} x {zhi-zlo:.2f} |", " | ".join(row))
