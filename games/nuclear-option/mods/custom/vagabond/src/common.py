import bpy, bmesh, math, os, pickle, re
from mathutils import Vector
SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)              # repo root: stock/ and out/ live here
HIDE = re.compile(r"lod\d|_int\b|_int_|flame|glow|interior", re.I)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, rgb, metal=0.3, rough=0.4, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    return m

def mesh(name, v, f, m, sharp=38):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp)); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def load(key, skin, glass):
    parts = pickle.load(open(os.path.join(ROOT, "stock", key + ".pkl"), "rb"))  # our own export
    return [mesh(p["name"], p["v"], p["f"], glass if re.match(r"canopy(Glass)?(_[FR])?(_exterior)?$", p["name"]) else skin)
            for p in parts if not HIDE.search(p["name"])]

def studio(out, aim=(0, 0, 0), zoom=1.0):
    scene = bpy.context.scene
    w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.42, 0.47, 0.56, 1)
    for n, rot, p in [("key", (45, 20, 35), 3.0), ("rim", (-55, -35, 0), 2.0)]:
        l = bpy.data.lights.new(n, "SUN"); l.energy = p; l.angle = math.radians(8)
        o = bpy.data.objects.new(n, l); o.rotation_euler = [math.radians(a) for a in rot]; scene.collection.objects.link(o)
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); scene.collection.objects.link(co); scene.camera = co
    scene.render.engine = "CYCLES"; scene.cycles.samples = 48; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1400, 900
    def shot(name, pos=None, ortho=None, lens=75):
        co.location = Vector(pos or (0, -0.01, 40)) * zoom
        co.rotation_euler = (-co.location).to_track_quat("-Z", "Y").to_euler()
        cam.type = "ORTHO" if ortho else "PERSP"
        if ortho: cam.ortho_scale = ortho * zoom; co.rotation_euler = (0, 0, math.radians(-90))
        else: cam.lens = lens
        co.location += Vector(aim)
        scene.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True)
    return shot
