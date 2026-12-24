import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
trees = {o.name: BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
         for o in bpy.data.objects if o.type == "MESH"}
aim = Vector((0, 4.5, -.6)); pos = aim + Vector((-6, 6, -3)).normalized()*10
rot = (aim - pos).to_track_quat("-Z", "Y").to_matrix()
f = 900*60/36
for px, py in ((318, 185), (345, 205), (545, 232), (575, 245), (600, 262), (480, 255)):
    d = (rot @ Vector(((px-450)/f, -(py-300)/f, -1))).normalized()
    hits = []
    for n, t in trees.items():
        h = t.ray_cast(pos, d)
        if h[0]: hits.append((h[3], n, h[0], h[1]))
    hits.sort(key=lambda h: h[0])
    d0 = hits[0][0] if hits else 0
    print("PX", px, py, [(n, round(dist-d0, 3), tuple(round(c, 2) for c in p), tuple(round(c, 2) for c in nrm)) for dist, n, p, nrm in hits[:3]])
