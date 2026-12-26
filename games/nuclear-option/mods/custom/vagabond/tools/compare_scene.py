# The Vagabond beside the game's Ifrit, Vortex and Revoker, true scale, noses level, for comparing shapes.
#   ./build.sh first, then: blender -b --factory-startup --python-exit-code 1 --python tools/compare_scene.py
# Writes out/compare.blend. It holds Shockfront's models: keep it out of git.
import bpy, os, pickle, re
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = re.compile(r"_lod\d|flame|glow|light|interior|pilot|EjectionSeat", re.I)   # doubles, effects and insides
GAP = 2.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
grey = bpy.data.materials.new("game grey"); grey.diffuse_color = (.3, .32, .35, 1)

def group(name, objs):
    col = bpy.data.collections.new(name); scene.collection.children.link(col)
    for o in objs: col.objects.link(o)
    return name, objs

def stock(name, key):
    objs = []
    for p in pickle.load(open(os.path.join(ROOT, "stock", key + ".pkl"), "rb")):
        if SKIP.search(p["name"]): continue
        me = bpy.data.meshes.new(f"{name} {p['name']}"); me.from_pydata(p["v"], [], p["f"]); me.materials.append(grey)
        objs.append(bpy.data.objects.new(me.name, me))
    return group(name, objs)

def vagabond():
    with bpy.data.libraries.load(os.path.join(ROOT, "out", "vagabond.blend")) as (src, dst):
        dst.objects = src.objects
    return group("Vagabond", [o for o in dst.objects if o and o.type in ("MESH", "CURVE")])

planes = [stock("Ifrit", "multirole1"), stock("Revoker", "fighter1"), vagabond(), stock("Vortex", "smallfighter1")]
bpy.context.view_layer.update()
left = 0.0
for name, objs in planes:
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    move = Vector((left - lo.x, -hi.y, -lo.z))               # side by side, noses at y 0, lowest point on the floor
    for o in objs:
        if o.parent not in objs: o.location += move
    label = bpy.data.curves.new(name, "FONT"); label.body = name; label.size = 1.2; label.align_x = "CENTER"
    text = bpy.data.objects.new(name + " label", label); text.location = (left + (hi.x - lo.x)/2, 1.5, 0); scene.collection.objects.link(text)
    print("PLANE", name, len(objs), "objects, size", [round(v, 2) for v in hi - lo])
    left += hi.x - lo.x + GAP
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "out", "compare.blend"))
