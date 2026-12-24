import bpy, math
from mathutils import Vector
sc = bpy.context.scene
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.47, 0.56, 1)
for rot, p in (((45, 20, 35), 3.0), ((-55, -35, 0), 2.0), ((140, 0, -30), 1.5)):
    l = bpy.data.lights.new("s", "SUN"); l.energy = p; o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
cam = bpy.data.cameras.new("c"); cam.lens = 60; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 600
aim = Vector((1.6, -5.4, -0.6))
for n, d in (("below_side", (8, 2, -2.5)), ("behind", (2, -9, 0.3)), ("above", (4, -3, 7)), ("front_low", (6, 6, -1.5))):
    co.location = aim + Vector(d).normalized()*8; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = bpy.path.abspath(f"//../../dummy") ; sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/close_{n}.png"; bpy.ops.render.render(write_still=True)
# how far the lowered gear shows above the skin
from mathutils.bvhtree import BVHTree
v, f = [], []
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("body", "wing", "boom", "nacelle", "cheek")):
        f += [[i+len(v) for i in p.vertices] for p in o.data.polygons]; v += [o.matrix_world @ q.co for q in o.data.vertices]
skin = BVHTree.FromPolygons(v, f)
for o in bpy.data.objects:
    if o.type == "MESH" and "sprung" in o.name and "_F" not in o.name:
        above = -9
        for q in o.data.vertices:
            p = o.matrix_world @ q.co; h = skin.ray_cast(Vector((p.x, p.y, 3)), Vector((0, 0, -1)))[0]
            if h: above = max(above, p.z - h.z)
        print("DOWN", o.name, "above upper skin %.2f" % above)
