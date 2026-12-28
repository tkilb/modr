# Mockup (backup plan only): one F-35B-like three-bearing swivel nozzle in place of the twin flat nozzles and the belly
# hover vents. Edits the last build in memory and renders it to out/mockup/swivel/. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/swivel_nozzle_mockup.py
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from common import mat, mesh, studio
OUT = os.path.join(ROOT, "out", "mockup", "swivel"); os.makedirs(OUT, exist_ok=True)
GROUND = -1.97
scene = bpy.context.scene
for o in list(scene.collection.all_objects):
    if o.type in ("LIGHT", "CAMERA", "CURVE") or o.name.startswith(("hood", "keel", "lip_", "vent_", "engine_duct", "fan_duct_vent", "fan_duct__seal_vent")):
        bpy.data.objects.remove(o)
posed = [o.name for o in scene.collection.all_objects if o.matrix_world != Matrix()]
print("SWIVEL saved pose reset on", posed)
for o in scene.collection.all_objects:                           # the build saves its last pose (bays open): back to the built one
    if o.name in posed: o.matrix_world = Matrix()
bpy.context.view_layer.update()
body = scene.collection.all_objects["body"]
SKIN = bpy.data.materials["skin"]

YC, XK = -6.30, .975                     # the old tail is cut aft of YC inside |x| < XK; the fin booms outside stay
ZC, R, r = -.30, .53, .48                # axis height, fairing radius, duct radius
Y0, S1, S2, S3, L = -7.33, .36, .86, 1.12, 1.47        # duct root; along it: two bearings, petals, exit
BETA = math.radians(95/4)                # two slant bearings, each turned 180 degrees: four times their tilt
T = math.tan(BETA)

old = BVHTree.FromPolygons([v.co.copy() for v in body.data.vertices], [list(p.vertices) for p in body.data.polygons])
def cast(x, y, top):
    h = old.ray_cast(Vector((x, y, 3 if top else -3)), Vector((0, 0, -1 if top else 1)))[0]
    return h.z if h else None

# the profile at the cut and its slope, the booms' inner edge
def at_cut(x, top):
    a, b = cast(x, YC - .005, top), cast(x, YC - .125, top)   # sampled aft: forward of the cut is the open rear bay
    return a, (a - b)/.12                                  # height, dz/dy
def edge(y, top):
    for d in (.004, .02, .05):
        z = cast(XK + d, max(y, -8.08), top)
        if z is not None: return z
    return ZC
def ease(t): t = max(0.0, min(1.0, t)); return t*t*(3 - 2*t)
def y_end(x, top):                       # the fairing's rim follows the first bearing's slant; the web beside it sweeps out to the booms
    a = abs(x); face = Y0 - S1
    if a < R: return face - (1 if top else -1)*math.sqrt(R*R - a*a)*T
    return face + (-8.15 - face)*(a - R)/(XK - R)
def end_z(x, y, top):
    a = abs(x); sg = 1 if top else -1
    if a < R: return ZC + sg*math.sqrt(R*R - a*a)
    u = (a - R)/(XK - R); return ZC + (edge(y, top) - ZC)*u**1.6
def surf(x, y, top):
    z0, m = at_cut(x, top); ye = y_end(x, top); Y1 = Y0 + .05                    # full section reached by the duct's root
    if y >= Y1:                                                                 # one smooth run from the old section to the new
        t = (YC - y)/(YC - Y1); h = YC - Y1
        z1 = end_z(x, Y1, top); p0, m0 = z0, -m*h
        z = (2*t**3 - 3*t**2 + 1)*p0 + (t**3 - 2*t**2 + t)*m0 + (-2*t**3 + 3*t**2)*z1
    else: z = end_z(x, y, top)
    a = abs(x)
    if a > .55:                                                                  # meet the booms' own surface
        w = ((a - .55)/(XK - .55))**3*(1 if y > Y1 else 0); z += (edge(y, top) - z)*w
    return z

# cut the old tail away
bm = bmesh.new(); bm.from_mesh(body.data)
def bis(co, no, sel):
    fs = [f for f in bm.faces if sel(f.calc_center_median())]
    bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
bis((0, YC, 0), (0, 1, 0), lambda c: abs(c.y - YC) < 1.5)
for s in (1, -1): bis((s*XK, 0, 0), (1, 0, 0), lambda c: c.y < YC + .5 and abs(c.x) < 2.2)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if (c := f.calc_center_median()).y < YC and (c.y > -8.165 or abs(c.x) < .5) and abs(c.x) < XK - 1e-4], context="FACES")
bm.to_mesh(body.data); bm.free()

# the new tail: top and bottom sheets, and the walls against the booms
xs = sorted({round(s*v, 5) for s in (1, -1) for v in [XK*i/40 for i in range(41)] + [R*math.sin(math.pi/2*i/24) for i in range(25)]})
N = 44
tail = []
for top in (True, False):
    v = [(x, y, surf(x, y, top)) for i in range(N + 1) for x in xs for y in [YC + (y_end(x, top) - YC)*i/N]]
    n = len(xs)
    f = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(N) for j in range(n-1)]
    if top: f = [q[::-1] for q in f]
    tail.append(mesh(f"sw_tail_{'top' if top else 'low'}", v, f, SKIN, sharp=30))
for s in (1, -1):
    ys = [YC + (-8.15 - YC)*i/60 for i in range(61)]
    v = [(s*XK, y, surf(s*XK, y, top)) for y in ys for top in (True, False)]
    mesh(f"sw_boomwall{s}", v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(60)], SKIN, sharp=30)

# the three-bearing duct. s: distance aft of the root; phi: round the axis, pi/2 at the top
STEEL = mat("sw duct", (.16, .16, .17), .85, .42); RING = mat("sw bearing", (.36, .36, .38), 1.0, .28)
PETAL = mat("sw petal", (.075, .068, .062), .55, .48); DARK = mat("sw inside", (.008, .008, .009), .1, .8)
K = 72
def pt(s, phi, rad): return (rad*math.cos(phi), Y0 - s, ZC + rad*math.sin(phi))
def band(name, a, b, ra, rb, m, n=4, sharp=30):                  # a, b: s as a function of phi
    v = [pt(a(p) + (b(p) - a(p))*i/n, p, ra + (rb - ra)*i/n) for i in range(n + 1) for p in (2*math.pi*k/K for k in range(K))]
    f = [(i*K+k, (i+1)*K+k, (i+1)*K+(k+1)%K, i*K+(k+1)%K) for i in range(n) for k in range(K)]
    return mesh(name, v, f, m, sharp=sharp)
j1 = lambda p: S1 + r*T*math.sin(p)                              # bearing planes: slanted opposite ways
j2 = lambda p: S2 - r*T*math.sin(p)
flat = lambda s: (lambda p: s)
def tooth(p, depth=.11): u = (p*12/(2*math.pi)) % 1; return L - depth*abs(2*u - 1)
def segment(name, a, b, extra=()):
    parts = [band(name, a, b, r, r, STEEL), band(name + "_in", b, a, r*.9, r*.9, DARK)]
    return parts + list(extra)
def ring(name, at, d=.028): return band(name, lambda p: at(p) - d, lambda p: at(p) + d, r + .014, r + .014, RING, 1)
seg1 = segment("sw_seg1", flat(.02), j1, [ring("sw_ring1", lambda p: j1(p) - .03)])
seg2 = segment("sw_seg2", j1, j2, [ring("sw_ring1b", lambda p: j1(p) + .03, .02), ring("sw_ring2", lambda p: j2(p) - .03)])
petals = band("sw_petals", flat(S3), tooth, r + .004, r - .065, PETAL, 6, 20)
pin = band("sw_petals_in", tooth, flat(S3), r - .09, r*.88, DARK, 6)
seg3 = segment("sw_seg3", j2, flat(S3), [ring("sw_ring2b", lambda p: j2(p) + .03, .02), ring("sw_ring3", flat(S3), .022), petals, pin])
def disc(name, s): return mesh(name, [pt(s, 2*math.pi*k/K, r*.9) for k in range(K)], [tuple(range(K))], DARK)
seg1.append(disc("sw_blank", .04))

def about(p, axis, a): return Matrix.Translation(p) @ Matrix.Rotation(a, 4, axis) @ Matrix.Translation(-p)
def joint(s, sg): return Vector((0, Y0 - s, ZC)), Vector((0, -math.cos(BETA), sg*math.sin(BETA)))
def pose(h):                                                     # h: 0 aft, 1 swivelled 95 degrees down
    M1 = about(*joint(S1, -1), math.pi*h); M2 = M1 @ about(*joint(S2, 1), math.pi*h)
    for o in seg2: o.matrix_world = M1
    for o in seg3: o.matrix_world = M2
    bpy.context.view_layer.update()
def world(objs): return [o.matrix_world @ v.co for o in objs for v in o.data.vertices]

for h, name in ((0, "aft"), (1, "down")):
    pose(h); P = world(seg2 + seg3); low = min(P, key=lambda p: p.z); E = world([petals])
    tip = min(math.degrees(math.atan2(p.z - GROUND, -3.6 - p.y)) for p in P if p.y < -3.6)
    print(f"SWIVEL {name}: lowest z {low.z:.3f} ({low.z - GROUND:.3f} m above ground), aft-most y {min(p.y for p in P):.2f}, "
          f"touches {tip:.1f} deg nose up about the main wheels")
pose(1); a = world([petals]); c = sum(a, Vector())/len(a); print("SWIVEL exit centre when down", tuple(round(v, 2) for v in c))

# a ground strip for the side views
gm = mat("sw ground", (.05, .05, .055), 0, .9)
ground = mesh("sw_ground", [(x, y, GROUND - d) for x in (-.05, .05) for y, d in ((-10.5, 0), (9.5, 0), (9.5, .035), (-10.5, .035))],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], gm)

shot = studio(OUT, (0, 0, 0), 1.0); scene.cycles.samples = 48
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
def view(name, aim, direction, scale, up="Z"):
    co = scene.camera; co.data.type = "ORTHO"; co.data.ortho_scale = scale
    d = Vector(direction).normalized()*30; co.location = Vector(aim) + d
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    if up == "nose right": co.rotation_euler = (math.pi, 0, math.pi/2)          # from below, nose to the right
    scene.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
ONLY = os.environ.get("VIEWS")
for h, tag in ((0, "cruise"), (1, "hover")):
    pose(h)
    for name, aim, d, scale, up in (("rear34", (0, -6.4, -.3), (-.62, -.74, .28), 8.5, "Z"),
                                    ("rear34_low", (0, -6.8, -.5), (-.55, -.72, -.36), 6.5, "Z"),
                                    ("side", (0, -.5, -.2), (-1, 0, 0), 19, "Z"),
                                    ("below", (0, -2.0, 0), (0, 0, -1), 16, "nose right")):
        ground.hide_render = name != "side"
        if not ONLY or name in ONLY: view(f"{name}_{tag}", aim, d, scale, up)
pose(0); ground.hide_render = True
if not ONLY or "belly" in ONLY: view("belly_clean", (0, -5.8, -.6), (0, 0, -1), 7.5, "nose right")
