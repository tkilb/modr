import bpy, math, pickle, re
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
m = bpy.data.materials.new("m"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.35, 0.38, 0.4, 1); b.inputs["Roughness"].default_value = 0.55
for p in pickle.load(open("stock/vagrant.pkl", "rb")):
    if re.search(r"lod|_int\b|_int_|flame|glow|interior|canopy|pilot|seat", p["name"], re.I): continue
    me = bpy.data.meshes.new(p["name"]); me.from_pydata(p["v"], [], p["f"]); me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new(p["name"], me))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.47, 0.56, 1)
for rot, pw in (((45, 20, 35), 3.0), ((-55, -35, 0), 2.0), ((60, 0, -60), 1.5)):
    l = bpy.data.lights.new("s", "SUN"); l.energy = pw; o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 600
aim = Vector((-0.8, 2.2, 0.1))
for n, d, ortho in (("three_quarter", (-6, 6, 2.5), 0), ("side", (-1, 0, 0), 5), ("front", (0, 1, 0), 5), ("top", (0, -0.001, 1), 5)):
    cam.type = "ORTHO" if ortho else "PERSP"; cam.lens = 60
    if ortho: cam.ortho_scale = ortho
    co.location = aim + Vector(d).normalized()*9; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/vag_{n}.png"; bpy.ops.render.render(write_still=True)
