# Vagabond: one-piece F-35-style body around the Vortex engines, Ifrit-style wings and V fins.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
exec(open(os.path.join(SRC, "blender_tools.py")).read())
reset(); scene = bpy.context.scene
make_materials()
for m in (SKIN, TRIM, METAL):
    for l in list(m.node_tree.links):
        if l.to_socket.name == "Roughness": m.node_tree.links.remove(l)
INSIDE = mat("inside", (0.02, 0.022, 0.027), 0.4, 0.65)

# only the moving engine parts, lift fan and landing gear come from the Vortex
MOVING = ["nozzle_retractPanel", "nozzle_vane_upper", "nozzle_vane_lower", "swivelDuct1", "swivelDuct2", "swivelDuct3", "afterburner_nozzle"]
KEEP = re.compile(r"^(nozzle|swivelDuct|afterburner_nozzle|liftFan_blades|gear_[FLR]|wheel_[FLR])")
core = {}
for p in pickle.load(open(os.path.join(ROOT, "stock", "smallfighter1.pkl"), "rb")):
    if KEEP.match(p["name"]) and not HIDE.search(p["name"]): core[p["name"]] = mesh(p["name"], p["v"], p["f"], METAL)
frames = pickle.load(open(os.path.join(ROOT, "stock", "vortex_pose.pkl"), "rb"))
def motion(n, h): return Matrix([list(r) for r in frames[round(h*20)][n]])

exec(open(os.path.join(SRC, "front.py")).read())     # section(), canopy, cheek intakes, nose light
F = [(7.95, .01, .01, .01, -.36), (7.2, .36, .22, .20, -.38), (6.1, .70, .46, .44, -.37), (5.0, .91, .68, .72, -.32),
     (4.0, 1.04, .86, .90, -.26), (3.0, 1.14, .99, .99, -.21), (1.5, 1.28, 1.00, 1.04, -.19), (0.0, 1.34, .88, 1.00, -.16),
     (-1.8, 1.30, .78, .88, -.13), (-3.4, 1.12, .68, .72, -.12), (-4.6, .86, .60, .62, -.12)]
body = grid("body", [section(*k) for k in spline(F)], SKIN, caps=(True, False))
chine_strip([k for k in spline(F) if 4.45 < k[0] < 7.45])

# tail booms beside the nozzle, carrying the fins
B = [(-1.6, .85, .10, .18), (-2.8, 1.00, .30, .34), (-4.4, 1.03, .31, .32), (-5.6, 1.02, .24, .22), (-6.2, 1.00, .10, .07)]
for s in (1, -1):
    grid(f"boom{s}", [[(s*(x + hw*math.cos(2*math.pi*i/32)), y, -.10 + hh*math.sin(2*math.pi*i/32)) for i in range(32)]
                      for y, x, hw, hh in spline(B)], SKIN)
# V fins (Ifrit angle and outline)
K = [(-0.35, -3.0, -6.05, 1.3), (2.85, -4.85, -6.2, .3), (3.1, -5.35, -6.12, .1)]
V = [tuple(a + (b-a)*i/12 for a, b in zip(p, q)) for p, q in zip(K, K[1:]) for i in range(12)] + [K[-1]]
cant = math.radians(41)
for s in (1, -1):
    surface(f"vfin{s}", V, .13, SKIN, lambda u, y, h: (s*(1.2 + u*math.cos(cant) - h*math.sin(cant)), y, 0.12 + u*math.sin(cant) + h*math.cos(cant)))
core_wings = True
exec(open(os.path.join(SRC, "wing.py")).read())

# openings cut from the body skin
def cut(planes, inside, keep_as=None):
    bm = bmesh.new(); bm.from_mesh(body.data)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=co, plane_no=no)
    bm.faces.ensure_lookup_table()
    sel = [f for f in bm.faces if inside(f.calc_center_median())]
    part = None
    if keep_as:
        v = [tuple(q.co) for f in sel for q in f.verts]; faces, i = [], 0
        for f in sel: faces.append(tuple(range(i, i+len(f.verts)))); i += len(f.verts)
        part = mesh(keep_as, v, faces, SKIN)
    bmesh.ops.delete(bm, geom=sel, context="FACES_ONLY"); bm.to_mesh(body.data); bm.free(); return part
def about(p, axis, deg):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(p))

Y0, Y1, W = 1.53, 2.98, 0.66                                  # lift fan bay
planes = [((W, 0, 0), (1, 0, 0)), ((-W, 0, 0), (1, 0, 0)), ((0, 0, 0), (1, 0, 0)), ((0, Y0, 0), (0, 1, 0)), ((0, Y1, 0), (0, 1, 0))]
bay = lambda c: Y0 < c.y < Y1 and abs(c.x) < W
top_door = cut(planes, lambda c: bay(c) and c.z > 0, "fan_door_top")
door_L = cut(planes, lambda c: bay(c) and c.z < -0.3 and c.x < 0, "fan_door_L")
door_R = cut(planes, lambda c: bay(c) and c.z < -0.3 and c.x > 0, "fan_door_R")
def edge(o, axis, value):
    pts = [v.co for v in o.data.vertices if abs(v.co[axis]-value) < 0.01]; return sum(pts, Vector()) / len(pts)
hinge_top, hinge_L, hinge_R = edge(top_door, 1, Y0), edge(door_L, 0, -W), edge(door_R, 0, W)
hinge_top.z = max(v.co.z for v in top_door.data.vertices if abs(v.co.y-Y0) < 0.01) + 0.012
for d in (top_door, door_L, door_R):                          # panel gap
    for i in (0, 1):
        lo = min(v.co[i] for v in d.data.vertices); hi = max(v.co[i] for v in d.data.vertices)
        for v in d.data.vertices: v.co[i] = (lo+hi)/2 + (v.co[i]-(lo+hi)/2)*(1 - 0.04/(hi-lo))
def wall(z, n=64): return [(0.63*math.cos(2*math.pi*i/n), (Y0+Y1)/2 + 0.70*math.sin(2*math.pi*i/n), z) for i in range(n)]
grid("fan_duct", [wall(-0.72), wall(0.55)], INSIDE, caps=(False, False))

swept = [motion(n, k/20) @ v.co for k in range(21) for n in MOVING if n != "nozzle_vane_upper" for v in core[n].data.vertices]
low = [p for p in swept if p.z < -0.3]
half = max(abs(p.x) for p in low) + 0.03; ya = min(p.y for p in low) - 0.05; yb = max(p.y for p in low) + 0.05
cut([((half, 0, 0), (1, 0, 0)), ((-half, 0, 0), (1, 0, 0)), ((0, ya, 0), (0, 1, 0)), ((0, yb, 0), (0, 1, 0))],
    lambda c: ya < c.y < yb and abs(c.x) < half and c.z < -0.1)

# panel lines
bpy.context.view_layer.update()
trees = [tree(body)] + [tree(o) for o in wings]
for line in [[(0.03, -0.3), (0.32, -0.55), (0.62, -0.3), (0.91, -0.55)], [(0.03, -2.3), (0.3, -2.05), (0.55, -2.3), (0.82, -2.05)],
             [(0.7, 1.3), (0.9, -1.4), (0.75, -3.0)], [(2.0, -3.0), (3.6, -2.85), (6.0, -2.3)], [(3.6, -2.85), (3.6, -3.7)]]:
    decal([(squeeze(x), y) for x, y in line], LINE)

def pose(h):
    for n in MOVING: core[n].matrix_world = motion(n, h)
    top_door.matrix_world = about(hinge_top, Vector((1, 0, 0)), 60*h)
    door_L.matrix_world = about(hinge_L, Vector((0, 1, 0)), 70*h)
    door_R.matrix_world = about(hinge_R, Vector((0, 1, 0)), -70*h)
pose(0)
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "out", "vagabond.blend"))

static = {o.name: tree(o) for o in scene.collection.objects if o.type == "MESH" and o.name not in core
          and not o.name.startswith(("fan_door", "fan_duct"))}
moving = [core[n] for n in MOVING] + [top_door, door_L, door_R]
hits = {}
for k in range(21):
    pose(k/20); bpy.context.view_layer.update()
    for o in moving:
        t = tree(o, o.matrix_world.copy())
        for name, b in static.items():
            if t.overlap(b): hits.setdefault((o.name, name), []).append(k*5)
for (a, b), v in hits.items(): print("CLIP", a, "vs", b, "at %", v)
print("CLIP hits:", len(hits))

shot = studio(os.path.join(ROOT, "out")); scene.cycles.samples = 64
def side(name, direction, scale):
    co = scene.camera; co.data.type = "ORTHO"; co.data.ortho_scale = scale
    co.location = Vector(direction).normalized()*30; co.rotation_euler = (-co.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(ROOT, "out", name+".png"); bpy.ops.render.render(write_still=True)
pose(0); bpy.context.view_layer.update()
shot("front_angle", (18, 22, 10)); shot("top", ortho=22); shot("front", (6, 30, 8)); side("side", (1, 0.0001, 0.0001), 17)
shot("rear_angle", (-17, -23, 11)); shot("high", (10, 8, 24), lens=70)
pose(1); bpy.context.view_layer.update(); shot("vtol_under", (15, -17, -12)); shot("vtol_angle", (18, 22, 10))
