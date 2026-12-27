# One labelled sheet per aircraft into out/mockup/gear_survey_<name>.png: nose and left main leg, side and front,
# wheel close-ups and the stowed pose. Needs tools/gear_survey_pose.py first.
#   blender -b --factory-startup --python-exit-code 1 --python tools/gear_survey_render.py [-- Fighter1 ...]
import bpy, os, sys, pickle, json, subprocess, re
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = ROOT + "/out/gear_survey"
data = pickle.load(open(D + "/posed.pkl", "rb")); M = json.load(open(D + "/measures.json"))
want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else list(data)
scene = bpy.context.scene
for o in list(scene.objects): bpy.data.objects.remove(o)
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = "STUDIO", "TEXTURE", True, True
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("w"); scene.world.color = (0.55, 0.6, 0.66)
scene.render.resolution_x = scene.render.resolution_y = 560
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; scene.collection.objects.link(cam); scene.camera = cam

mats = {}
def mat(tex):
    if tex not in mats:
        m = bpy.data.materials.new(tex or "plain"); m.use_nodes = True; m.diffuse_color = (0.5, 0.5, 0.52, 1)
        if tex:
            n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f"{D}/tex/{tex}"); m.node_tree.nodes.active = n
        mats[tex] = m
    return mats[tex]

def build(part, field):
    v = [(x, z, y) for x, y, z in part[field]]                 # Unity Y up -> Blender Z up
    faces, tex = [], []
    for s in part["subs"]:
        for a, b, c in s["f"]:
            faces.append((a, c, b)); tex.append(s["tex"])
    me = bpy.data.meshes.new("m"); me.from_pydata(v, [], faces)
    used = list(dict.fromkeys(tex))
    for t in used: me.materials.append(mat(t))
    uv = me.uv_layers.new() if part["uv"] else None
    for p, f, t in zip(me.polygons, faces, tex):
        p.material_index = used.index(t)
        if uv:
            for li, vi in zip(p.loop_indices, f): uv.data[li].uv = part["uv"][vi]
    o = bpy.data.objects.new("o", me); scene.collection.objects.link(o); return o

def bounds(objs):
    pts = [Vector(c) for o in objs for c in [v.co for v in o.data.vertices]]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo+hi)/2, hi-lo

VIEWS = {"side": (Vector((-1, 0, 0)), 1, 2), "front": (Vector((0, 1, 0)), 0, 2), "top": (Vector((0, 0, 1)), 0, 1),
         "quarter": (Vector((-.8, .55, .25)).normalized(), 1, 2)}
def shot(objs, view, path, scale=None, mirror_wheel=False):
    for o in scene.collection.objects:
        if o.type == "MESH": o.hide_render = o not in objs
    c, size = bounds(objs); d, i, j = VIEWS[view]
    cam.data.ortho_scale = scale or 1.12*max(size[i], size[j], .3)
    cam.location = c + d*30
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = path; bpy.ops.render.render(write_still=True)

def label(path, text):
    subprocess.run(["magick", path, "-gravity", "north", "-background", "#ffffff", "-splice", "0x28", "-pointsize", "19",
                    "-fill", "black", "-annotate", "+0+4", text, path], check=True)

os.makedirs(ROOT + "/out/mockup", exist_ok=True)
for key in want:
    a = data[key]; name = a["label"]; tiles = []; tmp = f"{D}/tmp_{key}"; os.makedirs(tmp, exist_ok=True)
    built = {}
    for leg, g in a["legs"].items():
        for f in ("v", "up"):
            built[leg, f] = [(build(p, f), p) for p in g["parts"]]
    # one scale for both legs of one aircraft
    big = max(max(bounds([o for o, _ in built[leg, "v"]])[1][1:]) for leg in a["legs"])
    def tile(objs, view, text, scale=None):
        p = f"{tmp}/{len(tiles)}.png"; shot(objs, view, p, scale); label(p, text); tiles.append(p)
    for leg in ("nose", "main"):
        if leg not in a["legs"]:
            continue
        objs = [o for o, _ in built[leg, "v"]]
        tile(objs, "side", f"{name}: {leg} gear, SIDE (forward = left)", 1.12*big)
        tile(objs, "front", f"{name}: {leg} gear, FRONT", 1.12*big)
    for leg in a["legs"]:
        wh = [o for o, p in built[leg, "v"] if p["wheel"]][:1]
        objs = wh or [o for o, _ in built[leg, "v"]]
        tile(objs, "side", f"{name}: {leg} wheel face (outer side)")
        tile([o for o, _ in built[leg, "v"]], "quarter", f"{name}: {leg} gear, 3/4 view")
    for leg in a["legs"]:
        objs = [o for o, p in built[leg, "up"] if not p["link"]]
        m = M[name][leg]["stowed_box_width_height_length"]
        tile(objs, "side", f"{name}: {leg} STOWED side ({m[2]} x {m[1]} m)")
        tile(objs, "top", f"{name}: {leg} STOWED plan ({m[0]} x {m[2]} m)")
    out = f"{ROOT}/out/mockup/gear_survey_{key}.png"
    subprocess.run(["magick", "montage", "-label", "", *tiles, "-tile", "4x", "-geometry", "+3+3", out], check=True)
    for o in list(scene.collection.objects):
        if o.type == "MESH": bpy.data.objects.remove(o)
    print("wrote", out)
