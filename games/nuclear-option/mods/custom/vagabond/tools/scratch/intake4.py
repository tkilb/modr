import bpy, math
from mathutils import Vector
sc = bpy.context.scene
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.47, 0.56, 1)
for rot, p in (((45, 20, 35), 3.0), ((-55, -35, 0), 2.0), ((140, 0, -30), 1.5)):
    l = bpy.data.lights.new("s", "SUN"); l.energy = p; o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
cam = bpy.data.cameras.new("c"); cam.lens = 60; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 600
aim = Vector((-1.2, 3.0, -0.15))
for n, d in (("intake_side", (-9, 3.5, 3)), ("intake_front", (-4, 9, 1.8)), ("intake_head_on", (0, 1, 0.03)), ("intake_above", (-1.5, 3, 9))):
    co.location = aim + Vector(d).normalized()*8; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = bpy.path.abspath(f"//../../dummy") ; sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/{n}.png"; bpy.ops.render.render(write_still=True)
