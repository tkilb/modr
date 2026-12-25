# Rough mockup of a two-segment hood nozzle, on top of the v32 snapshot. Never saves the model.
#   blender -b docs/vagabond.blend --python-exit-code 1 --python tools/nozzle_mockup.py
import bpy, math, os, sys
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src")); sys.dont_write_bytecode = True
from common import studio
OUT = os.path.join(ROOT, "out", "mockup")           # build.sh only clears out/*.png
NX, HW, ZC, HH, YH = 0.57, 0.47, -0.12, 0.27, -4.7  # as in src/build.py
L1, TIP = 0.42, -5.56                               # first segment length, stowed tip
scene = bpy.context.scene
# the snapshot is stretched: take the shift from the centre wall, which ends at -5.45 before it
AFT = min((o.matrix_world @ v.co).y for o in [scene.collection.objects["wall_mid"]] for v in o.data.vertices) + 5.45
YH, TIP = YH + AFT, TIP + AFT
for o in list(scene.collection.objects):
    if o.name.startswith("flap"): bpy.data.objects.remove(o)

def paint(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.35
    return m
MATS = [paint("hood1", (0.22, 0.17, 0.13)), paint("hood2", (0.34, 0.27, 0.2))]   # two tones so the segments read

def segment(name, x, y0, length, w, h, h_end, inset, mat):
    """Open rectangular duct pivoting at (y0, ZC). The rounded top front covers the wedge that opens when it turns."""
    lobe = [(y0 - h*math.cos(a), ZC + h*math.sin(a)) for a in [math.radians(140 - 50*i/8) for i in range(9)]]
    top = lobe + [(y0 - length, ZC + h_end)]
    bot = [(y0, ZC - h), (y0 - length, ZC - h_end)]
    v, f = [], []
    def add(pts): v.extend(pts); f.append(tuple(range(len(v)-len(pts), len(v))))
    end = lambda i, n: w - (inset if i == n else 0)  # trapezoid tips on the last segment
    for line in (top, bot):
        n = len(line) - 1
        for i, ((ya, za), (yb, zb)) in enumerate(zip(line, line[1:])):
            a, b = end(i, n), end(i+1, n)
            add([(x-a, ya, za), (x+a, ya, za), (x+b, yb, zb), (x-b, yb, zb)])
    for s in (-1, 1):
        side = top[:-1] + [(y0 - length + (0.2 if inset else 0), ZC + h_end),
                           (y0 - length + (0.2 if inset else 0), ZC - h_end), bot[0]]
        add([(x + s*w, y, z) for y, z in side])
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); return o

hoods = []
for s in (1, -1):
    x = s*NX
    a = segment(f"hood{s}a", x, YH, L1, HW-.02, HH, HH-.05, 0, MATS[0])
    b = segment(f"hood{s}b", x, YH-L1, YH-L1-TIP, HW-.05, HH-.065, .11, .2, MATS[1])
    hoods.append((a, b))

def turn(y, deg):
    p = Vector((0, y, ZC)); return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-p)
def pose(angle):
    for a, b in hoods:
        a.matrix_world = turn(YH, angle/2)
        b.matrix_world = turn(YH, angle/2) @ turn(YH-L1, angle/2)
    bpy.context.view_layer.update()

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
others = [o for o in scene.collection.objects if o.type == "MESH" and not o.name.startswith(("hood", "liner", "nacelle", "fan_"))]
for angle in (0, 45, 95):
    pose(angle)
    hits = sorted({o.name for o in others for h in hoods[0] + hoods[1] if tree(h).overlap(tree(o))})
    print("CLIP", angle, hits)

studio(OUT); scene.cycles.samples = 32
co = scene.camera; cam = co.data
def shot(name, aim, offset, scale):
    cam.type = "ORTHO"; cam.ortho_scale = scale
    co.location = Vector(aim) + Vector(offset).normalized()*30
    co.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)

pose(95); scene.render.resolution_x, scene.render.resolution_y = 1500, 900
shot("context_95", (0, -4.3+AFT, -.2), (-1, -1.1, -.55), 7)
shown = [o for o in scene.collection.objects if o.type not in ("LIGHT", "CAMERA") and not o.name.startswith(("hood1", "nacelle1", "liner1"))]
for o in shown: o.hide_render = True                # side profile of one nozzle on its own
scene.render.resolution_x, scene.render.resolution_y = 600, 600
for angle in (0, 45, 95):
    pose(angle); shot(f"side_{angle}", (NX, -4.9+AFT, -.35), (1, 0, 0), 2.2)
