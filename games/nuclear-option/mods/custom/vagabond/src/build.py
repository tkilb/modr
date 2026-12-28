# Vagabond: one-piece F-35-style body with twin flat nozzles, Ifrit-style wings and V fins.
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
INSIDE = mat("inside", (0.02, 0.022, 0.027), 0.4, 0.65); INSIDE.diffuse_color = (.02, .022, .027, 1)   # dark in the solid view too

# only the lift fan blades come from the Vortex; the landing gear is our own, with wheels from the Revoker and the Brawler
def stock(key): return pickle.load(open(os.path.join(ROOT, "stock", key + ".pkl"), "rb"))
core = {}
for p in stock("smallfighter1"):
    if p["name"].startswith("liftFan_blades") and not HIDE.search(p["name"]): core[p["name"]] = mesh(p["name"], p["v"], p["f"], METAL)
exec(open(os.path.join(SRC, "gear.py")).read())
exec(open(os.path.join(SRC, "front.py")).read())     # section(), canopy, nose light
F = [(7.95, .01, .01, .01, -.36), (7.2, .36, .22, .22, -.38), (6.1, .70, .46, .54, -.37), (5.0, .91, .62, .91, -.26),
     (4.0, 1.05, .62, 1.18, -.02), (3.0, 1.14, .78, 1.20, .00), (1.5, 1.28, 1.00, 1.04, -.19), (0.0, 1.34, .88, 1.00, -.16),
     (-1.8, 1.30, .78, .88, -.13), (-3.4, 1.20, .62, .85, -.12), (-4.45, 1.08, .40, .72, -.12)]
# rear deck after the KR-67: aft of the wing root the body's own upper surface splits into two engine humps with a
# valley between, then flat shelves out to the fin roots. One surface, so nothing overlaps.
# Station: y, valley z, crest inner x, crest outer x, crest z, hump foot (x, z), outer edge (x, z).
DECK = [(-1.2, .68, .25, .55, .62, .95, .35, 1.30, -.12), (-2.2, .54, .36, .76, .58, 1.10, .25, 1.36, .04),
        (-3.0, .40, .34, .80, .52, 1.14, .18, 1.42, .11), (-3.8, .28, .32, .82, .42, 1.12, .17, 1.42, .11),
        (-4.45, .21, .30, .84, .31, 1.08, .17, 1.40, .10), (-4.69, .19, .28, .86, .245, 1.06, .17, 1.36, .10)]
def deck_at(y):
    d = spline(DECK, 12)
    for p, q in zip(d, d[1:]):
        if q[0] <= y <= p[0]:
            u = (p[0]-y)/(p[0]-q[0]) if p[0] != q[0] else 0
            return [a + (b-a)*u for a, b in zip(p, q)]
    return list(d[0] if y > d[0][0] else d[-1])
def deck_upper(y):                                       # same point count as facet()'s upper half: right edge to left
    _, zv, x2, x1, zc, xs, zs, xe, ze = deck_at(y)
    half = [(xe, ze), (xs, zs), (x1, zc), (x2, zc)]
    return _poly(half + [(0, zv)] + [(-x, z) for x, z in reversed(half)] + [(0, -.14)], [6]*8 + [1, 1])[:49]
def aft_ring(k):
    ring = facet(*k)
    t = min(1.0, max(0.0, (-1.2 - k[0])/1.6)); t = t*t*(3 - 2*t)
    if t: ring[:49] = [(a[0] + (b[0]-a[0])*t, a[1], a[2] + (b[1]-a[2])*t) for a, b in zip(ring[:49], deck_upper(k[0]))]
    return ring
# The belly line has its own curve, so it cannot ripple: splining depth and height separately made it dip and climb
# again. Level from the nose gear aft, then one steady rise. (y, z), monotone cubic.
BELLY = [(-4.45, -.84), (-3.4, -.95), (-1.8, -1.05), (0.0, -1.17), (1.5, -1.20), (3.0, -1.20), (4.0, -1.20), (5.0, -1.17),
         (6.1, -.91), (7.2, -.60), (7.95, -.37)]
def belly(y):
    d = [(q[1]-p[1])/(q[0]-p[0]) for p, q in zip(BELLY, BELLY[1:])]
    m = [d[0]] + [0 if a*b <= 0 else 2*a*b/(a+b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = max(0, min(len(d)-1, sum(y >= p[0] for p in BELLY)-1)); (x0, y0), (x1, y1) = BELLY[i], BELLY[i+1]
    h = x1-x0; t = (y-x0)/h
    return y0*(2*t**3-3*t*t+1) + h*m[i]*(t**3-2*t*t+t) + y1*(-2*t**3+3*t*t) + h*m[i+1]*(t**3-t*t)
HULL = [(y, w, top, z - belly(y), z) for y, w, top, _, z in spline(F)]
# F-35 style nose forward of the canopy, traced from the owner's photo without the chin sensor (2026-12-26):
# low fine tip, straight top, a chin that runs level back to the gear bay, climbing chine. (y, half width, chine z, top z, bottom z)
RADOME = [(4.0, 1.05, -.02, .60, -1.20), (5.0, .92, -.20, .36, -1.18), (5.6, .84, -.21, .22, -1.15), (6.35, .73, -.28, .03, -1.08),
          (6.75, .64, -.33, -.10, -1.02), (7.1, .52, -.39, -.22, -.93), (7.45, .37, -.45, -.33, -.82), (7.7, .23, -.50, -.43, -.70),
          (7.95, .01, -.56, -.55, -.57)]
def mono(keys, y):                                       # monotone cubic through (y, value)
    keys = sorted(keys); y = max(keys[0][0], min(keys[-1][0], y))
    d = [(q[1]-p[1])/(q[0]-p[0]) for p, q in zip(keys, keys[1:])]
    m = [d[0]] + [0 if a*b <= 0 else 2*a*b/(a+b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = max(0, min(len(d)-1, sum(y >= k[0] for k in keys)-1)); (x0, y0), (x1, y1) = keys[i], keys[i+1]; h = x1-x0; t = (y-x0)/h
    return y0*(2*t**3-3*t*t+1) + h*m[i]*(t**3-2*t*t+t) + y1*(-2*t**3+3*t*t) + h*m[i+1]*(t**3-t*t)
def nose_at(y): return [mono([(k[0], k[i]) for k in RADOME], y) for i in range(1, 5)]
def nose_hull(k):
    if k[0] <= 4.0: return k
    w, c, t, b = nose_at(k[0])
    return (k[0], w, t - c, c - b, c)
HULL = [nose_hull(k) for k in HULL]
body = grid("body", [aft_ring(k) for k in HULL], SKIN, caps=(True, True), sharp=25)
def bulge(y, z):                                          # the diverterless bump just ahead of each intake mouth
    r = math.hypot((y - 4.15)/1.05, (z + .34)/.50)
    return .22*.5*(1 + math.cos(math.pi*r)) if r < 1 else 0
for v in body.data.vertices:
    if abs(v.co.x) > .5: v.co.x += math.copysign(bulge(v.co.y, v.co.z), v.co.x)
# The canopy is the game's own part and cannot change, so the spine rises to meet its rear arch and runs on from it, like the Vortex's
# (owner, 2026-12-26). Under the frame it steps down again, out of sight, to the old deck below the glass.
ARCH_Y = 3.168                                            # just behind the arch
_soft = lambda t: (lambda t: t*t*(3 - 2*t))(max(0.0, min(1.0, t)))
bm = bmesh.new(); bm.from_mesh(body.data)
for y in [ARCH_Y, ARCH_Y + .02, 3.25, 3.35, 3.5, 3.65, 3.8] + [5.86 + .03*i for i in range(12)]:
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-4)
bm.to_mesh(body.data); bm.free()
_deck, _arch = tree(body), tree(core["canopyFrame"])
def _z(t, x, y): return t.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0].z
_need = [_z(_arch, x, ARCH_Y + .03) - .008 - _z(_deck, x, ARCH_Y) for x in (i*.05 for i in range(11))]     # out to x .5
print("SPINE rises to the canopy by", [round(n, 3) for n in _need])
def spine_lift(x, y):
    x = abs(x); i = min(9, int(x/.05)); u = min(1.0, x/.05 - i)
    g = _need[i] + (_need[i+1] - _need[i])*u if x <= .5 else (_need[-1] + .02*_soft((x - .5)/.06))*(1 - _soft((x - .58)/.37))
    if y <= ARCH_Y + 1e-3: return g*(1 - _soft((ARCH_Y - y)/3.3))
    inside = max(0.0, g - .045)*(1 - _soft((y - ARCH_Y - .02)/.33)); beside = g*(1 - _soft((y - ARCH_Y)/.7))
    return inside + (beside - inside)*_soft((x - .52)/.08)
for v in body.data.vertices:
    if v.co.y < 3.9 and v.co.z > 0 and abs(v.co.x) < .95: v.co.z += spine_lift(v.co.x, v.co.y)
    elif 5.6 < v.co.y < 7.1 and v.co.z > nose_at(v.co.y)[1]:   # the nose rises over the frame's notched front edge
        v.co.z += .048*(1 - _soft((abs(v.co.x) - .16)/.32))*(_soft((v.co.y - 5.88)/.22) if v.co.y < 6.13 else 1 - _soft((v.co.y - 6.13)/.95))
def key(p): return tuple(round(c, 4) for c in p)
creases = {key(aft_ring(k)[j]) for k in HULL for j in range(0, 49, 6)}
for e in body.data.edges:
    a, b = (body.data.vertices[i].co for i in e.vertices)
    if max(a.y, b.y) < -1.3 and abs(a.y - b.y) > 1e-3: e.use_edge_sharp = key(a) in creases and key(b) in creases
def tail_ring(y):                                        # a thin lip over the nozzles: its underside stays above the nozzles
    up = [(x, y, z) for x, z in deck_upper(y)]
    return up + [(-1.06, y, .15), (1.06, y, .15)]
grid("body_deck", [tail_ring(y) for y in (-4.45, -4.57, -4.69)], SKIN, sharp=25)

# V fins (Ifrit angle and outline). SEAT_U: where each pivots on its fairing, measured along the fin from its datum
SEAT_U = -.26
K = [(SEAT_U + .015, -2.83, -6.055, 1.27), (2.65, -5.10, -6.20, .3), (3.05, -5.41, -6.06, .1)]
V = [tuple(a + (b-a)*i/12 for a, b in zip(p, q)) for p, q in zip(K, K[1:]) for i in range(12)] + [K[-1]]
V[0] = (V[0][0], -3.15) + V[0][2:]                       # the root's front corner is clipped, clear of the wing root
cant = math.radians(41)
for s in (1, -1):
    surface(f"vfin{s}", V, .13, SKIN, lambda u, y, h: (s*(1.38 + u*math.cos(cant) - h*math.sin(cant)), y, 0.12 + u*math.sin(cant) + h*math.cos(cant)))
core_wings = True
exec(open(os.path.join(SRC, "wing.py")).read())

# a square nacelle per engine; the lobster plates and vane are added after the tail is shaped
NX, HW, ZC, HH, YH = 0.57, 0.34, -0.12, 0.15, -4.7      # exit: half width, centre, half height, station
RAISE = .08                                             # the exit sits this far above the engine's own axis
def box(y, x, hw, hh, p, n=64, dz=0):
    out = []
    for i in range(n):
        a = 2*math.pi*i/n; c, q = math.cos(a), math.sin(a)
        out.append((x + hw*math.copysign(abs(c)**p, c), y, ZC + dz + hh*math.copysign(abs(q)**p, q)))
    return out
for s_ in (1, -1):
    x = s_*NX
    grid(f"nacelle{s_}", [box(-2.2, x*.8, .30, .28, .8), box(-3.3, x, .46, .34, .55), box(-4.2, x, .42, .27, .3, dz=.04), box(YH+.01, x, HW+.03, HH+.035, .08, dz=RAISE)], SKIN, caps=(False, False))
    mesh(f"fan_duct_throat{s_}", box(-4.2, x, .34, .19, .2, dz=.04), [tuple(range(64))], INSIDE)
    grid(f"liner{s_}", [box(YH+.01, x, HW+.03, HH+.035, .08, dz=RAISE), box(YH+.01, x, HW, HH, .08, dz=RAISE), box(-4.2, x, .34, .19, .2, dz=.04)], TRIM, caps=(False, False))
# stretch the airframe behind the lift fan to fit Ifrit-length bays; the nose and canopy do not move
SA, SB, SL = 1.4, -2.0, 2.6
def S(y): return y if y >= SA else (y - SL if y <= SB else SA - (SA-y)*(SA-SB+SL)/(SA-SB))
for o in scene.collection.objects:
    if o.type == "MESH" and o.name not in core and o not in wings:   # wing.py is already in final coordinates
        for v in o.data.vertices: v.co.y = S(v.co.y)

# the tail (owner, 2026-12-25): the ducts are DUCT_ADD longer, so the nozzles finish level with the fin ends; the fins
# and their fairings stay. The belly holds the front bay's depth (KEEL) through the rear bay and sweeps up behind it.
# The engines sit TAIL_DROP lower with the top sloping down to them. Final coordinates.
DUCT_ADD, ADD_Y0, ADD_Y1 = .83, -4.6, -6.2                    # the extra length eases in between these stations
TAIL_DROP, DROP_Y0, DROP_Y1 = .25, -5.7, -7.1 - DUCT_ADD
RISE_Y0, TAIL_END, AXIS = -6.6, -7.29 - DUCT_ADD, -.12          # the belly starts up at RISE_Y0; below AXIS counts as belly
KEEL, KEEL_Y0, KEEL_Y1 = -1.17, -1.0, -2.3                      # the belly eases down to KEEL between these stations
FLUSH = ZC + .08 - .17 - .03 - TAIL_DROP                               # the lowered nozzles' lower edge
def ease(t): t = max(0.0, min(1.0, t)); return t*t*(3 - 2*t)
EXIT_DROP = 0                                                 # extra, all behind the rear bay
def tail_drop(y): return TAIL_DROP * ease((DROP_Y0 - y) / (DROP_Y0 - DROP_Y1)) + EXIT_DROP * ease((RISE_Y0 - y) / (RISE_Y0 - (-7.3 - DUCT_ADD)))
def longer(y): return y - DUCT_ADD * ease((ADD_Y0 - y) / (ADD_Y0 - ADD_Y1))
def old_belly(y):                                               # the belly at y, before the ducts were lengthened
    return belly(max(y + SL if y <= SB - SL else SA - (SA-y)*(SA-SB)/(SA-SB+SL), BELLY[0][0]))
def new_belly(y, old):
    if y >= RISE_Y0: return old + (KEEL - old) * ease((KEEL_Y0 - y) / (KEEL_Y0 - KEEL_Y1))
    return KEEL + (FLUSH - KEEL) * ease((RISE_Y0 - y) / (RISE_Y0 - TAIL_END))
def tail_point(c, hull):
    y = longer(c.y)
    if hull and c.z < AXIS:                                     # fit the lower half between the axis and the new belly line
        old = old_belly(c.y); axis = AXIS - tail_drop(y)
        return Vector((c.x, y, axis + (c.z - AXIS) * (axis - new_belly(y, old)) / (AXIS - old)))
    return Vector((c.x, y, c.z - tail_drop(y)))
for o in scene.collection.objects:
    hull = o.name in ("body", "body_deck")
    if o.type != "MESH" or not (hull or o.name.startswith(("nacelle", "liner", "fan_duct_throat", "wall_"))): continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    for i in range(48):                                        # more cross-sections, so the slopes read as curves
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, -1.0 - i*.13, 0), plane_no=(0, 1, 0))
    for v in bm.verts: v.co = tail_point(v.co, hull)
    bm.to_mesh(o.data); bm.free()

# the V fins' roots: one flat seat square to each fin, the same line from end to end, so the fin can turn on it (skin.py)
FIN = math.radians(41); ALONG, ACROSS = (math.cos(FIN), math.sin(FIN)), (-math.sin(FIN), math.cos(FIN))     # (x, z)

# the KR-67's own vectoring paddles (owner, 2026-12-26), scaled to our exits; their tips finish level with the fin ends
FIN_END, PADDLE, TV_DEG = -8.80, .7, 20                    # paddle scale across and up; vectoring either way
EXIT_Y = S(YH) - DUCT_ADD
EXIT_Z = ZC + RAISE - tail_drop(EXIT_Y)
KR = {q["name"]: q for q in stock("multirole1")}
_src = KR["nozzle_upper_R"]["v"] + KR["nozzle_lower_R"]["v"]
_mx, _mz = [(min(v[i] for v in _src) + max(v[i] for v in _src))/2 for i in (0, 2)]
_front, _back = max(v[1] for v in _src), min(v[1] for v in _src)
STEEL = mat("vane steel", (.45, .45, .47), 1.0, .3)
CMC = mat("cmc dark", (.11, .095, .085), .5, .55)
def paddle(name, key, s_):
    q = KR[key]
    v = [(s_*(NX + (p[0]-_mx)*PADDLE), EXIT_Y - .025 + (p[1]-_front)*(EXIT_Y - .025 - FIN_END)/(_front - _back), EXIT_Z + (p[2]-_mz)*PADDLE) for p in q["v"]]
    o = mesh(name, v, [tuple(f) for f in q["f"]], CMC)
    for f in o.data.polygons: f.use_smooth = False
    return o
hoods = [[paddle(f"hood{s_}", "nozzle_upper_R", s_)] for s_ in (1, -1)]
keels = [[paddle(f"keel{s_}", "nozzle_lower_R", s_)] for s_ in (1, -1)]
nozzles = [o for parts in hoods + keels for o in parts]
def hinge_of(sg): return Vector((0, EXIT_Y - .025, EXIT_Z + sg*.17))
CLOSE_DEG, PINCH_DEG = 20, 6.5                              # each paddle: until the tips meet, in the hover; pinched, in flight
# the deck's shelves reach up past the seats: lower them onto the seat's plane, easing in ahead of the fins. Straight down
# and rounded where it starts, so the engine hump runs into the seat without a fold (stage 2 of the owner's list)
def tucked(x, z):
    room = .12 + (SEAT_U - .02 - (abs(x) - 1.38)*ALONG[0])/ALONG[1] - z         # below the plane when positive
    h = max(0.0, 1 - abs(room)/.10)
    return z + min(room, 0.0) - h*h*.10/4
for o in (body, scene.collection.objects["body_deck"]):
    for v in o.data.vertices:
        x, y, z = v.co
        if y < -4.6 and abs(x) > 1.2: x = v.co.x = math.copysign(abs(x) + (1.2 - abs(x))*ease((-4.6 - y)/.9), x)      # inside the seat
        if abs(x) > .60 and y < -4.6 and z > -.5: v.co.z += (tucked(x, z) - z)*ease((-4.6 - y)/.9)*ease((abs(x) - .60)/.15)
    o.data.update()

# the belly's lower corners are chamfered from just outside the bay doors (owner, 2026-12-26)
CHAM_X, CHAM_UP = .70, .86
CHAM_Y0, CHAM_Y1 = 4.0, 1.0                                 # it fades in from nothing to full, no step
_skin = tree(body)
def _centre(y): return _skin.ray_cast(Vector((.02, y, -3)), Vector((0, 0, 1)))[0].z
_raw = [(y/10, _centre(y/10)) for y in range(-66, 41)]
_line = [(y, sum(z for _, z in _raw[max(0, i-4):i+5])/len(_raw[max(0, i-4):i+5])) for i, (y, _) in enumerate(_raw)]
def _keel(y):                                              # the belly's centre line, smoothed
    y = max(_line[0][0], min(_line[-1][0], y))
    i = max(0, min(len(_line)-2, int((y - _line[0][0])*10))); (a, za), (b_, zb) = _line[i], _line[i+1]
    return za + (zb - za)*(y - a)/(b_ - a)
bm = bmesh.new(); bm.from_mesh(body.data)
for x in (-CHAM_X, CHAM_X):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
for i in range(int((CHAM_Y0 + 6.6)/.12)):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, CHAM_Y0 - i*.12, 0), plane_no=(0, 1, 0))
for v in bm.verts:
    x, y, z = v.co
    if z < -.12 and abs(x) > CHAM_X + 1e-3 and -7.9 < y < CHAM_Y0:
        f = min(1.0, (CHAM_Y0 - y)/(CHAM_Y0 - CHAM_Y1)); f = f*f*(3 - 2*f)
        line = _keel(y) + .03 + (abs(x) - CHAM_X)*CHAM_UP
        if line > z: v.co.z = min(-.12, z + (line - z)*f)
bm.to_mesh(body.data); bm.free()

# the belly rises in one straight line (about 16 degrees), from just behind the rear bay to the underside of the lower hinge block
# (owner, 2026-12-26)
HINGE_FACE = EXIT_Y - .025
HINGE_LOW = min(v.co.z for o in keels[0] for v in o.data.vertices if v.co.y > HINGE_FACE - .02)
KEEL_Z, RAMP_Y = -1.128, -6.28                            # the rise starts just behind the rear bay doors' tips, so they stay flat; KEEL_Z is the doors' level there
RAMP = (HINGE_LOW - KEEL_Z)/(RAMP_Y - EXIT_Y - .012)
CURVE = .70                                                # the belly rolls into the rise as the top does, no crease (owner)
RAMP = (HINGE_LOW - KEEL_Z)/(RAMP_Y - EXIT_Y - .012 - CURVE/2)
def ramp_z(y):
    t = max(0.0, RAMP_Y - y)
    return KEEL_Z + RAMP*(t*t/(2*CURVE) if t < CURVE else t - CURVE/2)
# the bays start from one level plane: press the skin the doors are cut from onto it, easing off around it; sculpt() then shapes the belly
def iron(obj, axis, box, ease_, side):                     # box, ease_: per axis (lo, hi) and how far the press fades out
    bm = bmesh.new(); bm.from_mesh(obj.data)
    mine = lambda c: side(c) and all(box[i][0] - ease_[i] <= c[i] <= box[i][1] + ease_[i] for i in box)
    for i in box:
        for at in box[i]:
            fs = [f for f in bm.faces if mine(f.calc_center_median())]
            no = [0, 0, 0]; no[i] = 1; co = [0, 0, 0]; co[i] = at
            bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
    others = sorted(box)
    pts = [v.co for v in bm.verts if side(v.co) and all(box[i][0] - 1e-3 <= v.co[i] <= box[i][1] + 1e-3 for i in box)]
    A = [[1.0] + [p[i] for i in others if i != 0 or axis != 2] for p in pts]      # across the belly stays level
    n = len(A[0]); M = [[sum(a[r]*a[c] for a in A) for c in range(n)] + [sum(a[r]*p[axis] for a, p in zip(A, pts))] for r in range(n)]
    for c in range(n):
        for r in range(n):
            if r != c: M[r] = [x - M[r][c]/M[c][c]*y for x, y in zip(M[r], M[c])]
    k = [M[r][n]/M[r][r] for r in range(n)]
    for v in bm.verts:
        if not mine(v.co): continue
        w = 1.0
        for i in box:
            out = max(box[i][0] - v.co[i], v.co[i] - box[i][1], 0.0)
            w *= 1 - ease(out/ease_[i]) if ease_[i] else float(out <= 1e-3)
        want = sum(a*b for a, b in zip(k, [1.0] + [v.co[i] for i in others if i != 0 or axis != 2]))
        v.co[axis] += (want - v.co[axis])*w
    bm.to_mesh(obj.data); bm.free(); return k

# the two belly bays on one plane, level across (their half width is .63); it stops short of the tail panel's join
bay_plane = iron(body, 2, {0: (-.65, .65), 1: (-6.28, 1.66)}, {0: .15, 1: .30}, lambda c: c.z < -.3)
# one clean panel under the tail, from just behind the rear bay to the bottom lips, in place of the squeezed body skin:
# its front edge is the body's own cross-section, its aft edge a straight line under the exits
PANEL_Y, PANEL_TOP = RAMP_Y, EXIT_Z
BELLY_END = EXIT_Y + .055                                  # just ahead of the lower paddles' swing
# The belly tail is lofted like the top (owner): a rounded hump under each engine and a soft valley between, growing out of
# the flat bay floor. SECTION is half of it: (x, height above the rise line), mirrored; DIMPLE_* keep their names
SECTION = [(0, .11), (.25, .065), (.50, -.025), (.68, 0), (.99, 0)]
SECTION = [(-x, z) for x, z in SECTION[:0:-1]] + SECTION
DIMPLE_XS = [i*.055 for i in range(-12, 13)]
def grown(y): return ease((RAMP_Y - y)/(RAMP_Y + 7.25))
def dimple(x, y): return grown(y)*mono(SECTION, x)
bm = bmesh.new(); bm.from_mesh(body.data)
def bisect(co, no, faces):
    bmesh.ops.bisect_plane(bm, geom=faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts}), plane_co=co, plane_no=no)
bisect((0, PANEL_Y, 0), (0, 1, 0), bm.faces[:])
for x in DIMPLE_XS:                                         # enough points across the front edge to carry the section
    bisect((x, 0, 0), (1, 0, 0), [f for f in bm.faces if PANEL_Y - .4 < f.calc_center_median().y < PANEL_Y + .2 and f.calc_center_median().z < -.5])
bisect((0, 0, PANEL_TOP), (0, 0, 1), [f for f in bm.faces if f.calc_center_median().y < PANEL_Y])
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < PANEL_Y and f.calc_center_median().z < PANEL_TOP], context="FACES")
edge = {}
for v in bm.verts:
    if abs(v.co.y - PANEL_Y) < 1e-4 and v.co.z <= PANEL_TOP + 1e-4: edge[round(v.co.x, 3)] = v.co.copy()
bm.to_mesh(body.data); bm.free()
front = [edge[x] for x in sorted(edge)]
aft = [Vector((max(-.99, min(.99, q.x)), BELLY_END, HINGE_LOW)) for q in front]
def belly_row(t):                                          # one cross-section: the front edge easing into SECTION
    y = front[0].y + (BELLY_END - front[0].y)*t
    g = 1.0 if t == 1 else grown(y)
    return [(a.x + (b.x - a.x)*t, y, ramp_z(y) + (a.z - KEEL_Z)*(1 - t) + g*mono(SECTION, a.x + (b.x - a.x)*t)) for a, b in zip(front, aft)]
rows = [belly_row(i/28) for i in range(29)]
belly_aft = mesh("belly_aft", [q for row in rows for q in row],
                 [(i*len(front)+j, i*len(front)+j+1, (i+1)*len(front)+j+1, (i+1)*len(front)+j) for i in range(28) for j in range(len(front)-1)], SKIN)
for q in belly_aft.data.polygons: q.use_smooth = abs(q.center.x) < .99      # smooth, like the upper tail
under = BVHTree.FromPolygons([v.co for v in belly_aft.data.vertices], [list(q.vertices) for q in belly_aft.data.polygons])
for o in scene.collection.objects:                         # the engine casings stay inside it
    if o.type == "MESH" and o.name.startswith("nacelle"):
        for v in o.data.vertices:
            hit = under.ray_cast(Vector((v.co.x, v.co.y, -3)), Vector((0, 0, 1)))[0]
            room = .13 if .62 < abs(v.co.x) and -7.45 < v.co.y < -6.55 else .012
            if hit and v.co.z < hit.z + room: v.co.z = hit.z + room

# the hinge housing: a block running each paddle's front face into the tail, its underside on the belly's line, and a
# thin side plate each side tying the upper and lower paddle together, so each pair reads as one nozzle
def solid(name, x0, x1, back, front):                      # back, front: (y, z low, z high)
    v = [(x, y, z) for y, lo, hi in (front, back) for x, z in ((x0, lo), (x1, lo), (x1, hi), (x0, hi))]
    o = mesh(name, v, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4)], SKIN)
    for q in o.data.polygons: q.use_smooth = False
for s_, up, low in zip((1, -1), hoods, keels):
    ends = []
    for o in (up[0], low[0]):
        pts = [v.co for v in o.data.vertices if v.co.y > HINGE_FACE - .02]
        ends.append((min(p.x for p in pts), max(p.x for p in pts), min(p.z for p in pts), max(p.z for p in pts)))
    (x0, x1, ua, ub), (_, _, la, lb) = ends
    y0 = HINGE_FACE; ua, lb = max(ua, EXIT_Z + HH + .037), min(lb, EXIT_Z - HH - .037)      # clear of the duct's end
    lid, sole = tree(up[0]), tree(low[0])
    yb = BELLY_END                                         # where the skin ends: each fairing starts
    def on(t, x, y, d=-1): return t.ray_cast(Vector((x, y, -2*d)), Vector((0, 0, d)))[0].z     # on that edge and ends on
    def over(x): return min(max(x, x0 + .002), x1 - .002)                                      # the paddle's own face,
    def top0(x): return on(lid, over(x), y0 - .004)                                            # so nothing stands proud
    def bot0(x): return on(sole, over(x), y0 - .004, 1)
    xs = sorted([x0 + i*(x1 - x0)/12 for i in range(13)] + [x for x in DIMPLE_XS if x0 < x < x1])
    grid(f"lip_hinge_up{s_}", [[(x, y0 + .001, top0(x)), (x, yb, top0(x)), (x, yb, ua), (x, y0 + .001, ua)] for x in xs], SKIN, sharp=20)
    grid(f"lip_hinge_low{s_}", [[(x, y0 + .001, bot0(x)), (x, BELLY_END, bot0(x)), (x, BELLY_END, lb), (x, y0 + .001, lb)] for x in xs], SKIN, sharp=20)

exec(open(os.path.join(SRC, "skin.py")).read())       # one skin from spine to belly, the wings, the intake lips

# The belly (owner, 2026-12-27: option B2, tools/belly_blend_mockup.py): a ridge along each bay door that forks at the bays' joint into the seams of
# the two inner vent doors, a trough between, and the trunks sloping to one straight line a side. The doors' hinge edges stay. Before the openings are cut.
RIDGE, HINGE_X, FORK_Y, VENT_Y = .36, .63, -2.35, -6.47          # the ridge, the hinges, where the ridge forks, the vents' front points
CREST = [(5.2, 0), (3.07, -.045), (1.55, -.065)]              # (y, height against the hinge edge) of the ridge ahead of the fork
TROUGH = [(4.95, 0), (1.55, .045), (FORK_Y, .055), (-4.43, .062), (VENT_Y, .090), (-7.1, .115), (-7.6, .095), (-8.1, .078)]     # and of the centre line
VENT_SLOPES = ((.28, .20), (0, 0), (-.26, -.22))              # across the three inner vent doors, from the outside in: at their front points, 1.2 m aft
TRUNK_FILL, TRUNK_FORE, TRUNK_FULL = .60, 3.05, 1.30           # how much of the step beside the hinges is taken away; it fades in between the two
ROUND_Y0, ROUND_Y1 = -6.12, -6.62                             # behind the bays the trough's bottom turns round
BLEND_AFT = (-7.6, -7.93)                                     # and all of it fades out ahead of the nozzles, at one of the skin's own rows
def keyed(keys, y):                                           # straight lines through (y, value), y falling
    if y >= keys[0][0]: return keys[0][1]
    return next((u + (v - u)*(a - y)/(a - b) for (a, u), (b, v) in zip(keys, keys[1:]) if y >= b), keys[-1][1])
def trunk_x(y): return .70 + .053*(y - VENT_Y)                 # the straight line on the trunk, ending on the vents' corner crease
def corner_x(y): return FACE_X(y) + CANT(y)*(LOW_Z(y) + .52)     # the body's lower outside corner
_flat = tree(body)
def flat_z(x, y): return _flat.ray_cast(Vector((x + 2e-4, y + 1e-4, -3)), Vector((0, 0, 1)))[0].z
def through(pts, x):
    (a, u), (b, v) = next((q for q in zip(pts, pts[1:]) if x <= q[1][0]), (pts[-2], pts[-1])); return u + (v - u)*(x - a)/(b - a)
def belly_vent(y):                                            # heights at x .18, .353, .527 and .70 along the vents
    t = min(1, max(0, (VENT_Y - y)/1.2)); s2, s1, s0 = (p + (q - p)*t for p, q in VENT_SLOPES); z3 = flat_z(.70, y); z2 = z3 - .173*s2; z1 = z2 - .174*s1
    return z1 - .173*s0, z1, z2, z3
VENT_HINGE, VENT_FRONT = flat_z(HINGE_X, VENT_Y), belly_vent(VENT_Y)
def belly_rails(y):                                           # [(x, z)] aft of the fork, straight between
    h = flat_z(HINGE_X, y); c = h + keyed(TROUGH, y)
    if y <= VENT_Y: return [(0, c)] + list(zip((.18, .353, .527, .70), belly_vent(y)))
    k = (FORK_Y - y)/(FORK_Y - VENT_Y); f, u = CREST[-1][1], keyed(TROUGH, FORK_Y); v0, v1, v2, v3 = (z - VENT_HINGE for z in VENT_FRONT)
    return [(0, c)] + [(x, h + p + (q - p)*k) for x, p, q in ((.18, u + (f - u)*.5, v0), (RIDGE - .007*k, f, v1), (RIDGE + .167*k + 1e-6, f, v2))] \
         + [(HINGE_X, h + (v2 + (v3 - v2)*(HINGE_X - .527)/.173)*max(0, (-6.04 - y)/(-6.04 - VENT_Y)))]
_t0, _t1 = flat_z(trunk_x(1.2), 1.2), flat_z(HINGE_X, 1.2) - CREST[-1][1]/(HINGE_X - RIDGE)*(trunk_x(1.2) - HINGE_X)      # the skin, the ridge's own slope run on
TRUNK_Z = _t0 - TRUNK_FILL*(_t0 - _t1), flat_z(.70, VENT_Y)     # the line's height at y 1.2 and at the vents
def belly_z_at(x, y, z):                                      # the new height of a point of the skin at height z
    x = abs(x)
    if x <= HINGE_X or y <= VENT_Y and x <= .70:
        ahead = z + (through([(0, keyed(TROUGH, y)), (RIDGE, keyed(CREST, y)), (HINGE_X, 0)], x) if x <= HINGE_X else 0)
        if y >= FORK_Y: return ahead
        r = belly_rails(y); w = through(r, x)
        if x < .18 and y < ROUND_Y0:                           # flat at the centre line, then down to the first vent door's edge
            (_, c), (_, e), t = r[0], r[1], x/.18; w += (c + (e - c)*(t*t*(3 - 2*t) + 1.05*t*t*(t - 1)) - w)*ease((ROUND_Y0 - y)/(ROUND_Y0 - ROUND_Y1))
        w = ahead + (w - ahead)*min(1, (FORK_Y - y)/.5); return z + (w - z)*(1 - min(1, max(0, (BLEND_AFT[0] - y)/(BLEND_AFT[0] - BLEND_AFT[1]))))
    xc, xl = corner_x(y), trunk_x(y); k = min(1, max(0, (TRUNK_FORE - y)/(TRUNK_FORE - TRUNK_FULL)))
    if x >= xc or not k: return z
    if y <= VENT_Y: xl = .70; zl = flat_z(.70, y); k = 1 - ease((VENT_Y - y)/.4); h = zl
    else: h = belly_rails(y)[-1][1] if y < -6.04 else flat_z(HINGE_X, y); zl = TRUNK_Z[0] + (TRUNK_Z[1] - TRUNK_Z[0])*(1.2 - y)/(1.2 - VENT_Y)
    return z + k*(through([(HINGE_X if xl > HINGE_X else 0, h), (xl, zl), (xc, flat_z(xc - 2e-3, y))], x) - z)
def sculpt():
    aft = BLEND_AFT[1]
    lines = [((0, 5.2), (0, ROUND_Y0)), ((RIDGE, 5.2), (RIDGE, FORK_Y)), ((RIDGE, FORK_Y), (.353, VENT_Y)), ((RIDGE, FORK_Y), (.527, VENT_Y)), ((trunk_x(TRUNK_FORE), TRUNK_FORE), (.70, VENT_Y)),
             ((HINGE_X, TRUNK_FORE), (HINGE_X, VENT_Y)), ((.18, FORK_Y), (.18, VENT_Y))] + [((x, VENT_Y), (x, aft)) for x in (.18, .353, .527, .70)]      # the creases
    extra = [((x, ROUND_Y0), (x, aft)) for x in (.0246, .0738, .123)] + [((-1.4, y), (1.4, y)) for y in (TRUNK_FORE, 1.55, TRUNK_FULL, FORK_Y, FORK_Y - .25, FORK_Y - .5, -4.43, -6.04, ROUND_Y0, VENT_Y)]     # .0246...: halfway between the skin's own points
    bm = bmesh.new(); bm.from_mesh(body.data); bm.normal_update(); bm.faces.ensure_lookup_table()
    def low(v): return abs(v.co.x) < 1.5 and -8.05 < v.co.y < 5.25 and v.co.z < -.4 and (h := _flat.ray_cast(Vector((v.co.x, v.co.y, -3)), Vector((0, 0, 1)))[0]) and v.co.z - h.z < .004
    for (x0, y0), (x1, y1) in lines + extra:
        d = Vector((x1 - x0, y1 - y0, 0)).normalized(); lo, hi = min(y0, y1), max(y0, y1)
        for g in ((1, -1) if x0 and x0 > 0 else (1,)):
            no, co = Vector((d.y, -g*d.x, 0)), Vector((g*x0, y0, 0)); fs = []
            for f in bm.faces:
                c = f.calc_center_median()
                if c.z > -.4 or f.normal.z > -.2 or abs(c.x) > 1.5 or not lo - .01 < c.y < hi + .02: continue
                q = [(v.co - co).dot(no) for v in f.verts]
                if min(q) < -1e-4 and max(q) > 1e-4: fs.append(f)
            bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-4, plane_co=co, plane_no=no)
    mine = [v for v in bm.verts if v.co.z < -.4 and low(v)]; moved = [belly_z_at(*v.co) for v in mine]; was = {v: v.co.z for v in mine}
    for v, z in zip(mine, moved): v.co.z = z
    bm.normal_update(); mine = set(mine)
    def on(p, line):                                          # on that crease, either side
        (x0, y0), (x1, y1) = line; return min(y0, y1) - 2e-3 < p.y < max(y0, y1) + 2e-3 and abs(abs(p.x) - x0 - (x1 - x0)*(p.y - y0)/(y1 - y0)) < 6e-4
    for e in bm.edges:
        if len(e.link_faces) != 2 or not all(v in mine for v in e.verts): continue
        turn = math.degrees(e.calc_face_angle(0))
        if any(all(on(v.co, l) for v in e.verts) for l in lines): e.smooth = turn < 1.5
        elif abs(e.verts[0].co.x) + abs(e.verts[1].co.x) < 1e-3 and turn > 16: e.smooth = False                  # the trough's crease dies out as it turns round
        elif turn < 16 and any(abs(v.co.z - was[v]) > 2e-3 for v in e.verts): e.smooth = True
    print("MESH belly: open edges", sum(1 for e in bm.edges if e.is_boundary), "before", _open, "| moved %.3f to %.3f m" % (min(v.co.z - was[v] for v in mine), max(v.co.z - was[v] for v in mine)), "| faces", len(bm.faces))
    bm.to_mesh(body.data); bm.free()
bm = bmesh.new(); bm.from_mesh(body.data); _open = sum(1 for e in bm.edges if e.is_boundary); bm.free()
sculpt()

# openings cut from the body skin
def cut(planes, inside, keep_as=None, obj=None, dist=0, near=None):     # near: a box (x0, x1, y0, y1); only faces reaching into it are split. dist: a point this close to a plane counts as on it
    obj = obj or body
    bm = bmesh.new(); bm.from_mesh(obj.data)
    was = bm.edges.layers.int.new("was")
    for e in bm.edges: e[was] = 1
    for co, no in planes:
        geom = bm.verts[:]+bm.edges[:]+bm.faces[:]
        if near:
            reach_ = lambda f, i, a, b: max(v.co[i] for v in f.verts) > a and min(v.co[i] for v in f.verts) < b
            fs = [f for f in bm.faces if reach_(f, 0, *near[:2]) and reach_(f, 1, *near[2:])]
            geom = list({e for f in fs for q in (f.verts, f.edges) for e in q}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, dist=dist, plane_co=co, plane_no=no)
    bm.faces.ensure_lookup_table()
    sel = [f for f in bm.faces if inside(f.calc_center_median())]
    part = None
    if keep_as:
        v = [tuple(q.co) for f in sel for q in f.verts]; faces, i = [], 0
        for f in sel: faces.append(tuple(range(i, i+len(f.verts)))); i += len(f.verts)
        part = mesh(keep_as, v, faces, SKIN)
    bmesh.ops.delete(bm, geom=sel, context="FACES_ONLY")
    while True:                                            # strips of no width along a seam between two openings showed as broken lines
        thin = [f for f in bm.faces if f.calc_area() < 1e-7 and all(len(e.link_faces) == 1 for e in f.edges if e.calc_length() > 1e-4)]
        if not thin: break
        bmesh.ops.delete(bm, geom=thin, context="FACES")
    # the planes ran on across the whole skin: join the faces they split outside the opening, or the slivers glint
    bmesh.ops.dissolve_edges(bm, edges=[e for e in bm.edges if not e[was] and len(e.link_faces) == 2], use_verts=False)
    bmesh.ops.dissolve_verts(bm, verts=[v for v in bm.verts if len(v.link_edges) == 2 and len(v.link_faces) == 2
                             and (v.link_edges[0].other_vert(v).co - v.co).angle(v.co - v.link_edges[1].other_vert(v).co, 9) < 1e-3])
    bm.edges.layers.int.remove(was); bm.to_mesh(obj.data); bm.free(); return part
def about(p, axis, deg):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(p))

def chevron(x0, x1, y, a=.07):                                   # door end with one tooth: straight planes and the edge's y at x
    mid = (x0+x1)/2
    pts = [(x0, y), (mid, y+a), (x1, y)]
    planes = [((p[0], p[1], 0), Vector((q[1]-p[1], p[0]-q[0], 0)).normalized()) for p, q in zip(pts, pts[1:])]
    return planes, lambda x: y + a*max(0.0, 1 - abs(x - mid)/abs(x1 - mid))
Y0, Y1, W = 1.53, 2.98, 0.66                                  # lift fan bay
# saw-tooth ends, one tooth per half. Both ends point forwards: the rear one is notched, because the front
# weapon bay is right behind it
FAN_TOOTH = math.tan(math.radians(30)) * W/2
# the front end is cut like the belly's fan doors and stops 12 cm short of the canopy frame, like the Vortex's (owner, 2026-12-26)
def toothed(x1, ys):                                       # an end given at the centre line, the middle of the half and its corner
    pts = [(0, ys[0]), (x1/2, ys[1]), (x1, ys[2])]
    planes = [((p[0], p[1], 0), Vector((q[1]-p[1], p[0]-q[0], 0)).normalized()) for p, q in zip(pts, pts[1:])]
    def at(x):
        t = abs(x/x1)*2; i = min(1, int(t)); return ys[i] + (ys[i+1] - ys[i])*(t - i)
    return planes, at
FAN_FORE = (2.97, 3.05, 2.86)
halves = [(chevron(0, s_*W, Y0, FAN_TOOTH), toothed(s_*W, FAN_FORE), sorted((0.0, s_*W))) for s_ in (-1, 1)]
planes = [((W, 0, 0), (1, 0, 0)), ((-W, 0, 0), (1, 0, 0)), ((0, 0, 0), (1, 0, 0))] + [q for (pa, _), (pb, _), _ in halves for q in pa + pb]
def bay(c): return any(x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x) for (_, fa), (_, fb), (x0, x1) in halves)
top_door = cut(planes, lambda c: bay(c) and c.z > 0, "fan_door_top")
# The belly doors follow the Ifrit's cuts (owner, 2026-12-26). Each end is (centre line, middle of the door, outer corner).
# Front and rear bays meet in one point aft, shallower than the Ifrit's so the stores clear; every other end has a point
# on each door. About 3 cm of skin between neighbours.
BH = .63                                                   # half width of all the belly doors
def end(c, m, o): return (c, m, o)
FAN_END = (end(1.53, 1.66, 1.49), end(2.94, 3.08, 2.87))                     # (aft, fore)
FRONT_END = (end(-2.37, -2.23, -2.09), end(1.50, 1.63, 1.46))
REAR_END = (end(-6.09, -6.28, -6.04), end(-2.41, -2.27, -2.45))
def half_outline(ends, s_):
    aft, fore = ends
    return [(s_*x, y) for x, y in zip((0, BH/2, BH), aft)] + [(s_*x, y) for x, y in zip((BH, BH/2, 0), fore[::-1])]
def in_outline(c, pts):
    n = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > c.y) != (by > c.y) and c.x < ax + (bx-ax)*(c.y-ay)/(by-ay): n = not n
    return n
def belly_door(ends, s_, name):
    pts = half_outline(ends, s_)
    return cut([((ax, ay, 0), Vector((by-ay, ax-bx, 0)).normalized()) for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1])],
               lambda c: c.z < -.3 and in_outline(c, pts), name)
door_L = belly_door(FAN_END, -1, "fan_door_L")
door_R = belly_door(FAN_END, 1, "fan_door_R")
TILT = {}                                                 # each door's own hinge direction
def hinge_line(o, pts, inset=.010):                      # along the door's own edge and a little inside it, like an offset hinge: the edge
    pts = sorted(pts, key=lambda p: p.y); a, b = pts[0], pts[-1]                  # then swings clear of the skin, however the side tapers
    axis = (b - a).normalized(); mid = sum(pts, Vector())/len(pts)
    way = sum((v.co for v in o.data.vertices), Vector())/len(o.data.vertices) - mid; way -= axis*way.dot(axis)
    way.normalize(); out = axis.cross(way)
    if out.dot(mid - Vector((0, mid.y, -.2))) < 0: out = -out                 # and no deeper than the edge's outermost point: a curved
    TILT[o.name] = axis; return mid + way*inset + out*max((p - mid).dot(out) for p in pts)     # edge then swings into the opening, not the skin
def edge(o, axis, value):
    pts = [v.co for v in o.data.vertices if abs(v.co[axis]-value) < 0.01]; return sum(pts, Vector()) / len(pts)
hinge_top = edge(top_door, 1, Y0); hinge_L, hinge_R = (hinge_line(d, [v.co.copy() for v in d.data.vertices if abs(v.co.x - x) < 1e-3], .021) for d, x in ((door_L, -BH), (door_R, BH)))
hinge_top.z = max(v.co.z for v in top_door.data.vertices if abs(v.co.y-Y0) < 0.01) + 0.012
def wall(z, n=64): return [(0.63*math.cos(2*math.pi*i/n), (Y0+Y1)/2 + 0.70*math.sin(2*math.pi*i/n), z) for i in range(n)]
over = [tree(body), tree(top_door)]                          # the deck drops towards the sides: the rim stays under it
def under_deck(x, y):
    hits = [h.z for h in (t.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0] for t in over) if h and h.z > 0]
    return min(.55, max(hits) - .06) if hits else .44
grid("fan_duct", [wall(-1.0), [(x, y, under_deck(x, y)) for x, y, _ in wall(0)]], INSIDE, caps=(False, False))

# louvre vanes across the bottom of the duct, like the F-35B's vane box: they hang straight for lift and swing
# their lower edges forward to push the exhaust 20 degrees ahead of straight down, to go backwards
VANE_Z, VANE_CHORD, REVERSE = -.86, .20, 20
vanes = []
for k in range(6):
    y = (Y0+Y1)/2 + (k - 2.5)*.22
    reach = lambda dy: .63*math.sqrt(max(0.0, 1 - ((abs(y - (Y0+Y1)/2) + dy)/.70)**2))   # half width of the duct there
    x = reach(.045) - .012                                   # room to swing without touching the round wall
    sec = [(-.011, .5), (.011, .5), (.004, -.5), (-.004, -.5)]
    v = [(s_*x, y+a, VANE_Z + b*VANE_CHORD) for s_ in (-1, 1) for a, b in sec]
    f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4)]
    for s_ in (-1, 1):                                       # pivot pins out to the wall, on the axis so they stay put
        i = len(v); n = 8
        v += [(s_*px, y + .012*math.cos(2*math.pi*j/n), VANE_Z + .012*math.sin(2*math.pi*j/n)) for px in (x, reach(0)) for j in range(n)]
        f += [(i+j, i+(j+1) % n, i+(j+1) % n + n, i+j+n) for j in range(n)]
    o = mesh(f"fan_vane_{k}", v, f, METAL, sharp=25)
    vanes.append((o, Vector((0, y, VANE_Z))))

# weapon bays in the Ifrit's layout: front and rear belly bays, one side bay in each intake; doors cut from our skin
bay_doors, missiles = [], []
STORE = mat("store", (0.62, 0.63, 0.6), 0.1, 0.45)
WELL = mat("well", (0.36, 0.38, 0.33), 0.25, 0.6)                # primer paint inside the gear wells
def walls(name, part, depth, skip, m=INSIDE):
    bm = bmesh.new(); bm.from_mesh(part.data); v, f = [], []
    for e in bm.edges:
        a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
        if len(e.link_faces) != 1 or skip(a, b): continue
        i = len(v); v += [tuple(a), tuple(b), tuple(depth(b)), tuple(depth(a))]; f.append((i, i+1, i+2, i+3))
    bm.free()
    if m is INSIDE: mesh(name, v, f, m); return
    edge_, deep = [], []                                    # light paint showed in the door gap: the first 5 cm are dark
    for k in range(0, len(v), 4):
        a, b, c, d = map(Vector, v[k:k+4]); e, g = (q + (r - q)*min(.5, .05/max((r - q).length, 1e-6)) for q, r in ((a, d), (b, c)))
        edge_ += [tuple(q) for q in (a, b, g, e)]; deep += [tuple(q) for q in (e, g, c, d)]
    mesh(name, deep, f, m); mesh(name.replace("bay_well", "bay_welledge"), edge_, f, INSIDE)
def add_door(d, axis, hinge_value, turn, centre, width):
    hinge = hinge_line(d, [v.co.copy() for v in d.data.vertices if abs(v.co[axis]-hinge_value) < 1e-3])
    bay_doors.append((d, hinge, turn))
def store(key):                                        # a game weapon mesh, centred, to prove it fits
    parts = stock(key); pts = [Vector(q) for p in parts for q in p["v"]]
    mid = Vector([(min(q[i] for q in pts) + max(q[i] for q in pts))/2 for i in range(3)])
    return [([Vector(q) - mid for q in p["v"]], p["f"]) for p in parts]
STORES = {key: store(key) for key in ("scythe", "irm_s2")}           # belly bays, side bays
def missile(name, x, y, z, key="scythe"):
    return [mesh(f"{name}_{i}", [tuple(q + Vector((x, y, z))) for q in v], f, STORE) for i, (v, f) in enumerate(STORES[key])]
def rack(name, key, at):                              # a game rack with its missiles; its own origin is the mount point
    return [mesh(f"{name}_{i}", [tuple(Vector(q) + Vector(at)) for q in p["v"]], p["f"], STORE) for i, p in enumerate(stock(key))]
HALF, CEIL = BH, -0.42
# each Scythe's middle (x, y, z), spaced across the bays (owner, 2026-12-26); the rear bay stays at two
SCYTHES = {"front": [(-.42, -.32, -.82), (.42, -.32, -.82), (0, -.39, -.62)], "rear": [(-.31, -4.25, -.75), (.31, -4.25, -.75)]}
for bay_name, ends in (("front", FRONT_END), ("rear", REAR_END)):
    for s_ in (1, -1):
        d = belly_door(ends, s_, f"bay_door_{bay_name}{s_}")
        walls(f"fan_duct_bay_{bay_name}{s_}", d, lambda p: Vector((p.x, p.y, CEIL)),
              lambda a, b: abs(a.x) < 1e-3 and abs(b.x) < 1e-3)
        add_door(d, 0, s_*HALF, s_*-92, s_*HALF/2, HALF)
    right, left = half_outline(ends, 1), half_outline(ends, -1)        # the roof follows the doors' outline
    roof = [(x, y, CEIL) for x, y in right[:4] + right[4:] + left[::-1][1:-1]]
    mesh(f"fan_duct_bay_roof_{bay_name}", roof, [tuple(range(len(roof)))], INSIDE)
    for k, at in enumerate(SCYTHES[bay_name]): missiles += missile(f"missile_{bay_name}{k}", *at)
exec(open(os.path.join(SRC, "vents.py")).read())       # the hover vents, the ramp in each duct, the roll vents
ya, yb, zl, zm, zh = -2.15, 1.15, -0.74, -0.55, -0.36
# like the Ifrit's side doors: one point at each end, on the split line (owner, 2026-12-26). (corner y, point y)
SIDE_AFT, SIDE_FORE = (-2.0, -2.15), (.80, 1.15)
def side_end(end, lo, hi):                                  # one straight slant from the outer corner to the point
    corner, point = end
    za, zb = (zm, hi) if hi > zm else (lo, zm)
    ya_, yb_ = (point, corner) if hi > zm else (corner, point)
    planes = [((0, ya_, za), Vector((0, zb-za, ya_-yb_)).normalized())]
    return planes, lambda z: ya_ + (yb_ - ya_)*(z - za)/(zb - za)
for s_ in (1, -1):
    for tag, lo, hi, hz, turn in (("up", zm, zh, zh, -95), ("low", zl, zm, zl, 95)):
        (pa, fa), (pb, fb) = side_end(SIDE_AFT, lo, hi), side_end(SIDE_FORE, lo, hi)
        d = cut([((0, 0, lo), (0, 0, 1)), ((0, 0, hi), (0, 0, 1))] + pa + pb,
                lambda c: lo < c.z < hi and fa(c.z) < c.y < fb(c.z) and c.x*s_ > 1.1, f"bay_door_side_{tag}{s_}")
        walls(f"fan_duct_bay_side_{tag}{s_}", d, lambda p: Vector((s_*.92, p.y, p.z)),
              lambda a, b: abs(a.z - zm) < 1e-3 and abs(b.z - zm) < 1e-3)
        add_door(d, 2, hz, s_*turn, (lo+hi)/2, hi-lo)
    missiles += missile(f"missile_side{s_}", s_*1.06, -0.55, -0.55, "irm_s2")

# wing pylons (Ifrit layout, one missile less on each outer pylon); the 27 mm cannon is in skin.py
def wing_under(x, y):
    hit = tree(wings[0 if x > 0 else 1]).ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0]
    return hit.z
PYLONS = (("inner", "rack_inner", 2.9, -3.1), ("outer", "rack_outer", 4.3, -3.5))
for s_ in (1, -1):
    for tag, key, u, y in PYLONS:
        low = min(wing_under(s_*u, y + d) for d in (-0.7, 0, 0.7)) - 0.14          # rack hangs from here
        rings = []
        for d, w in ((0.9, .01), (0.7, .05), (-0.6, .05), (-0.9, .01)):
            top = wing_under(s_*u, y + d) + 0.01
            rings.append([(s_*u - w, y + d, top), (s_*u + w, y + d, top), (s_*u + w, y + d, low), (s_*u - w, y + d, low)])
        grid(f"pylon_{tag}{s_}", rings, TRIM)
        rack(f"store_{tag}{s_}", key, (s_*u, y, low))
well_doors = []                                           # the nose gear's; the main ones are in main_wells.py
TOOTH = math.tan(math.radians(30))                       # door ends point outwards at about the Ifrit's angle
exec(open(os.path.join(SRC, "main_wells.py")).read())
exec(open(os.path.join(SRC, "main_legs.py")).read())
exec(open(os.path.join(SRC, "nose_leg.py")).read())

# nose gear well: one long door a side, hinged on its outer edge, open while the gear is down
NW, NY0, NY1, NCEIL = .21, 3.174, 4.76, -.16
for s_ in (1, -1):
    x0, x1 = sorted((0, s_*NW))
    point = TOOTH * NW
    def seam(y, out): return lambda x: y + out*point*max(0.0, 1 - abs(x)/NW)   # each pair of doors ends in one point
    for part, (ya, oa), (yb, ob) in (("", (NY0, -1), (NY1, 1)),):
        planes = [((0, 0, 0), (1, 0, 0)), ((s_*NW, 0, 0), (1, 0, 0))]
        planes += [((s_*NW, y, 0), Vector((out*point, s_*NW, 0)).normalized()) for y, out in ((ya, oa), (yb, ob))]
        fa, fb = seam(ya, oa), seam(yb, ob)
        d = cut(planes, lambda c: x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x) and c.z < -.5, f"well_door_nose{part}{s_}")
        def ceil(p): return Vector((p.x, p.y, NCEIL))
        inner = lambda a, b: abs(a.x) < 1e-3 and abs(b.x) < 1e-3
        walls(f"fan_duct_bay_wellnose{part}{s_}", d, ceil, inner, WELL)
        mesh(f"fan_duct_bay_wellnoseroof{part}{s_}", [tuple(ceil(v.co)) for v in d.data.vertices], [list(p.vertices) for p in d.data.polygons], WELL)
        hinge = hinge_line(d, [v.co.copy() for v in d.data.vertices if abs(v.co.x - s_*NW) < 1e-3])
        well_doors.append((d, hinge, -s_*115))          # wide, so the wheel can steer
    for k, yy in enumerate((3.5, 4.1, 4.65)):
        grid(f"fan_duct_bay_wellnoserib{s_}_{k}", [[(x, yy-.015, NCEIL-.001), (x, yy+.015, NCEIL-.001), (x, yy+.015, NCEIL-.025), (x, yy-.015, NCEIL-.025)] for x in (s_*.005, s_*(NW-.02))], WELL, sharp=25)

# every door gets real thickness, inwards from the skin, so that it does not look like a sheet of paper when open
DOOR_T = .025
def thicken(o, inward, T=DOOR_T, square={}, lean={}):                                  # inward: from a point on the door towards the inside
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.calc_area() * f.normal.dot(inward(f.calc_center_median())) for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)      # normals now point out of the airframe
    bm.normal_update()
    out = {v: v.normal.copy() for v in bm.verts}
    rim = [e for e in bm.edges if len(e.link_faces) == 1]
    def bevel(v):                                        # the back face is inset at the rim, so edges clear their frame
        if not any(len(e.link_faces) == 1 for e in v.link_edges): return Vector()
        d = sum((f.calc_center_median() for f in v.link_faces), Vector()) / len(v.link_faces) - v.co
        d -= out[v] * d.dot(out[v])
        d = d.normalized() * min(T, d.length*.5); w = square.get(v.index)       # but not at the seam between two doors:
        return d - w*d.dot(w) if w else d                                        # that edge stays square, so little shows past it
    inset = {v: bevel(v) for v in bm.verts}
    inner = {v: bm.verts.new(v.co - out[v]*T + inset[v]) for v in list(bm.verts)}
    for v, q in inner.items():                            # belly doors' seam: upright but for the few millimetres the swing needs
        if v.index in lean: q.co.x = v.co.x + lean[v.index]
    skin = list(bm.faces)
    back = [bm.faces.new([inner[v] for v in reversed(f.verts)]) for f in skin]
    for e in rim: back.append(bm.faces.new((e.verts[0], e.verts[1], inner[e.verts[1]], inner[e.verts[0]])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k = len(o.data.materials); o.data.materials.append(INSIDE)
    for f in back: f.material_index = k
    bm.to_mesh(o.data); bm.free()
axis_point = lambda c: Vector((0, c.y, -.2))             # the fuselage centre line
# Shut doors must not show gaps (owner, 2026-12-26): every door is trimmed by the same few millimetres all round, a dark seal sits
# behind that gap inside the opening, and one door of each pair carries a strip behind the seam between them
GAP = .003
def rim(o, inward):                                      # the door's edge: its edges, the way out of the skin and the way in along it
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges)
    border = [v for v in bm.verts if any(len(e.link_faces) == 1 for e in v.link_edges)]; into = {}; edge_of = [e for e in bm.edges if len(e.link_faces) == 1]
    for v in set(bm.verts) - set(border):                 # points just inside the edge would fold over when it is trimmed: they join it
        near = min(border, key=lambda b: (b.co - v.co).length)
        gap = min((v.co - e.verts[0].co.lerp(e.verts[1].co, min(1, max(0, (v.co - e.verts[0].co).dot(e.verts[1].co - e.verts[0].co)/max(e.calc_length()**2, 1e-12))))).length for e in edge_of)
        if gap < .014 and (near.co - v.co).length < .06: into[v] = near
    def bend(v):                                          # how sharp a corner of the edge is
        p, q = [e.other_vert(v).co - v.co for e in v.link_edges if len(e.link_faces) == 1][:2]; return math.pi - p.angle(q, math.pi)
    for e in edge_of:                                     # and so do doubled points along the edge; the true corners stay
        a, b = sorted(e.verts, key=bend)
        if e.calc_length() < .012 and a not in into and b not in into and a not in into.values(): into[a] = b
    into = {a: into.get(b, b) for a, b in into.items()}
    bmesh.ops.weld_verts(bm, targetmap=into)
    bm.verts.index_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.calc_area()*f.normal.dot(inward(f.calc_center_median())) for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update(); edges, ways, each = [], {}, {}
    for e in bm.edges:
        if len(e.link_faces) != 1: continue
        a, b = e.verts; f = e.link_faces[0]; d = (b.co - a.co).normalized(); n = f.normal.cross(d)
        if n.dot(f.calc_center_median() - a.co) < 0: n = -n
        edges.append((a.index, b.index)); each[a.index, b.index] = n; ways.setdefault(a.index, []).append(n); ways.setdefault(b.index, []).append(n)
    def mitre(ns): return ns[0].copy() if len(ns) < 2 else (ns[0] + ns[1])/max(.35, 1 + ns[0].dot(ns[1]))
    bm.verts.ensure_lookup_table(); co = {i: bm.verts[i].co.copy() for i in ways}
    return bm, edges, co, {i: bm.verts[i].normal.copy() for i in ways}, {i: mitre(n) for i, n in ways.items()}, each, mitre
def strip(rows, runs):                                   # closed box sections along runs of points; rows[i]: its four corners
    v, f, at = [], [], {}
    for i, r in rows.items(): at[i] = len(v); v += [tuple(q) for q in r]
    ends = {}
    for a, b in runs:
        ends[a] = ends.get(a, 0) + 1; ends[b] = ends.get(b, 0) + 1
        f += [(at[a] + k, at[a] + (k+1) % 4, at[b] + (k+1) % 4, at[b] + k) for k in range(4)]
    return v, f + [tuple(at[i] + k for k in range(4)) for i, n in ends.items() if n == 1]
def fit_door(o, inward, T, seam=None, cover=False, wide=.03, clear=.004, hinge=None, reach=None, tilt=0, under=0):   # under: how far the seal reaches out behind the frame. clear: from the door's back to the strip behind the seam
    bm, edges, co, out, way, each_, mitre = rim(o, inward); lean, half, trim = {}, .007, {}
    if hinge:                                             # belly doors rise towards their seam, so the back edge there would swing across the
        a, ax = hinge, TILT[o.name]                       # centre line as they start to open: it leans back by that much. Seals and strip go
        for i in [i for i in co if seam(co[i])]:          # straight up from the seam, so both sides meet
            out[i] = Vector((0, out[i].y, out[i].z)).normalized(); g = 1 if a.x > 0 else -1
            past = lambda p: math.hypot((q := p - a - ax*(p - a).dot(ax)).x, q.z) - abs(a.x) - GAP     # how far a point swings past the centre line
            trim[i] = max(0.0, past(co[i]) + .0005); lean[i] = g*max(0.0, past(co[i] - out[i]*T) + .0015 - trim[i])      # a deep trough: the seam itself opens a little
        half = reach or max(half, -GAP + (2*GAP + max(map(abs, lean.values())))*(T + clear)/T + .001)       # still no line of sight past the strip
    on_seam = lambda e: seam and all(seam(co[i]) for i in e)
    frame = [e for e in edges if not on_seam(e)]; used = {i for e in frame for i in e}
    side = {}
    for a, b in frame:
        for i, ns in ((a, n_ := each_[a, b]), (b, n_)): side.setdefault(i, []).append(ns)
    along = {i: mitre(n) for i, n in side.items()}; line = [e for e in edges if on_seam(e)]; across = {i: each_[e] for e in line for i in e}
    for a, b in line:                                    # both doors' seals meet exactly on the seam
        for i, j in ((a, b), (b, a)):
            if i in along:
                d = (co[j] - co[i]).normalized(); along[i] = d / max(.25, d.dot(along[i]))
    rows = {i: [co[i] - out[i]*z + along[i]*w for w, z in ((-under, T + .004), (wide, T + .004), (wide, T + .008), (-under, T + .008))] for i in used}
    if hinge:                                             # a seal beside a crease would cut its corner: lift it to follow the door's back
        skin_ = BVHTree.FromBMesh(bm)
        for i, r in rows.items():
            for k in (1, 2):
                h = skin_.ray_cast(Vector((*(co[i] + along[i]*wide).xy, -3)), Vector((0, 0, 1)))[0]
                if h: r[k] = r[k] + Vector((0, 0, max(0.0, h.z - (co[i] + along[i]*wide).z)))
    kind = "bay_well" if o.name.startswith("well") else "bay" if o.name.startswith("bay") else ""
    mesh(f"fan_duct_{kind}_seal_{o.name}", *strip(rows, frame), INSIDE)
    cut_ = {}
    if cover:                                            # it stops short of the seals at both ends
        pts = sorted({i for e in line for i in e}, key=lambda i: co[i].y)
        def stop(i, g, h):                               # where the seals' inner edges reach a strip of half width h
            n = side[i][0]; return co[i].y + g*((wide - h*n.dot(across[i]))/max(.25, abs(n.y)) + .006)
        lift = T + clear                      # half is wide enough that no line of sight passes it, clear of the other door
        (y0, y1), (t0, t1) = ((stop(pts[0], 1, h), stop(pts[-1], -1, h)) for h in (half, .001))
        def at(y):                                       # reach: a set half width; tilt: how far its free edge tips up
            j = next(j for j in range(len(pts) - 1) if co[pts[j+1]].y >= y); a, b = pts[j], pts[j+1]; u = (y - co[a].y)/max(co[b].y - co[a].y, 1e-9)
            mid = min(pts[1:-1] or pts, key=lambda i: abs(co[i].y - y)); return co[a].lerp(co[b], u), out[mid], way[mid]
        ys = [(t0, .001), (y0, half)] + [(co[i].y, half) for i in pts if y0 + .01 < co[i].y < y1 - .01] + [(y1, half), (t1, .001)]
        cut_ = {k: [c - n*z + w*x for x, z in ((-h, lift + 2*h*tilt), (h, lift), (h, lift + .003), (-h, lift + 2*h*tilt + .003))] for k, (y, h) in enumerate(ys) for c, n, w in [at(y)]}
    for i in co: bm.verts[i].co += way[i]*GAP + (Vector((math.copysign(trim[i], hinge.x), 0, 0)) if i in trim else Vector())
    bm.to_mesh(o.data); bm.free(); thicken(o, inward, T, across, lean)
    if lean: print("MESH seam of", o.name, "leans back by at most %.1f mm, strip half width %.1f mm, trimmed by up to %.1f mm more" % (1000*max(map(abs, lean.values())), 1000*half, 1000*max(trim.values())))
    if cover:
        v, f = strip(cut_, [(k, k + 1) for k in range(len(cut_) - 1)]); bm = bmesh.new(); bm.from_mesh(o.data); q = [bm.verts.new(p) for p in v]
        fs = [bm.faces.new([q[i] for i in g]) for g in f]; bmesh.ops.recalc_face_normals(bm, faces=fs)
        for g in fs: g.material_index = len(o.data.materials) - 1
        if "nose" in o.name:                              # a web joins the strip to its own door's back, so they are one piece
            v, f = strip({k: [c - n*z + w*x for x, z in ((half - .004, T - .004), (half, T - .004), (half, lift + .002), (half - .004, lift + .002))]
                          for k, (y, h) in enumerate(ys[1:-1]) for c, n, w in [at(y)]}, [(k, k + 1) for k in range(len(ys) - 3)])
            q = [bm.verts.new(p) for p in v]; fs = [bm.faces.new([q[i] for i in g]) for g in f]; bmesh.ops.recalc_face_normals(bm, faces=fs)
            for g in fs: g.material_index = len(o.data.materials) - 1
        bm.to_mesh(o.data); bm.free()
up, down = lambda c: Vector((0, 0, 1)), lambda c: Vector((0, 0, -1))      # inwards, for belly and deck doors
centre_line = lambda p: abs(p.x) < 1e-3
for o, z, lean, way_in in ((top_door, -.045, 0, down), (door_L, .045, .014, up), (door_R, .045, .014, up)):    # the fan's openings have no walls
    bm, _, co, _, way, *_ = rim(o, way_in); bm.free()                    # of their own; these lean back from the swinging doors
    def foot(p): return p + Vector((0, 0, z)) - way[min(co, key=lambda i: (co[i] - p).length)]*lean
    walls(f"fan_duct_rim_{o.name}", o, foot, lambda a, b: o is not top_door and centre_line(a) and centre_line(b))
fit_door(top_door, down, DOOR_T)
for o in (door_L, door_R): fit_door(o, up, DOOR_T, centre_line, o is door_R, hinge=hinge_R if o is door_R else hinge_L)
# the nose doors are narrow, so they roll the most: their strip sits higher and its free edge tips up, or it bites the other door
for o, h_, _ in well_doors: fit_door(o, up, DOOR_T, centre_line if "nose" in o.name else None, o.name == "well_door_nose1", wide=.012, clear=.018 if "nose" in o.name else .004, hinge=h_ if "nose" in o.name else None, reach=.0195, tilt=.3)
for o, _, _, kind in main_doors:
    fit_door(o, up, DOOR_T, on_main_seam, wide=.028 if kind == "side" else .012, under=.006)      # the side door's wide seal closes the sight lines; the wheel brushes a wider one on the wing door
    if kind == "wing": corner_strip(o, DOOR_T)
    if kind == "side": relieve_corners(o)
for o, h_, _ in bay_doors:
    if "side" in o.name: fit_door(o, lambda c: axis_point(c) - c, DOOR_T, lambda p: abs(p.z - zm) < 1e-3, "low" in o.name)
    else: fit_door(o, up, DOOR_T, centre_line, o.name.endswith("t1") or o.name.endswith("r1"), hinge=h_, **(dict(clear=.014, reach=.021, tilt=.3) if "rear" in o.name else {}))     # the rear pair rolls more
for o, *_ in vent_doors:
    k = int(o.name[-1]); free = VENT_X[(1, 2, 2, 3)[k]]          # the edge towards its neighbour has no seal; the hinge side does
    fit_door(o, up, VENT_T, lambda p: abs(abs(p.x) - free) < 2e-3, k == 1, .012, .008)
    for p in o.data.polygons: p.use_smooth = p.normal.z < -.3 and p.material_index == 0
line_vents(VENT_T)
for o, *_ in roll_slats:                                    # no seals between the slats: the box behind them is dark
    bm, _, co, _, way, *_ = rim(o, up)
    for i in co: bm.verts[i].co += way[i]*GAP/2
    bm.to_mesh(o.data); bm.free(); thicken(o, up, .007)

# the body is smooth between its sharp edges, nose included (flat faces showed as steps, owner); the doors cut from it are flat,
# but for the curved one over the lift fan
for o in scene.collection.objects:
    if o.type == "MESH" and o.name.startswith(("body", "boom", "wall", "bay_door", "fan_door", "well_door_nose")):
        for p in o.data.polygons:
            p.use_smooth = o is body or o is top_door and p.normal.z > .3

# panel lines
bpy.context.view_layer.update()
trees = [tree(scene.collection.objects[n]) for n in ("body",)] + [tree(o) for o in wings]
body_lines = [[(0.03, -0.3), (0.32, -0.55), (0.62, -0.3), (0.91, -0.55)], [(0.46, -2.9), (0.70, -2.9), (0.74, -3.7), (0.48, -3.7), (0.46, -2.9)],    # hump access hatch
              [(0.7, 1.3), (0.9, -1.1)]]
wing_lines = [[(2.1, -5.2), (3.9, -4.65), (5.7, -4.0)], [(3.9, -4.65), (3.9, -5.25)]]       # control surfaces
for line in [[(x, S(y)) for x, y in l] for l in body_lines] + wing_lines:
    decal(line, LINE)

def pose(h, bays=0, gear=0, rev=0, tv=(0, 0), pinch=0, roll=0):     # tv: each engine's vectoring, degrees of exhaust down (right, left)
    nose_leg_pose(gear); main_doors_pose(gear); main_legs_pose(gear)
    for o, pivot in vanes: o.matrix_world = about(pivot, Vector((1, 0, 0)), REVERSE*rev)
    shut = main_step(gear, "doors shut")                      # the nose doors close once the leg is up
    for d, hinge, turn in well_doors:
        d.matrix_world = about(hinge, TILT.get(d.name, Vector((0, 1, 0))), turn*(1 - shut))
    for d, hinge, turn in bay_doors: d.matrix_world = about(hinge, TILT[d.name], turn*bays)
    for upper, lower, down in zip(hoods, keels, tv):
        v = max(-TV_DEG, min(TV_DEG, down)); shut_ = max(CLOSE_DEG*stage(h, .65, 1), PINCH_DEG*pinch)
        for o in upper: o.matrix_world = about(hinge_of(1), Vector((1, 0, 0)), shut_ + v*(1 - h))
        for o in lower: o.matrix_world = about(hinge_of(-1), Vector((1, 0, 0)), -shut_ + v*(1 - h))
    vents_pose(h, roll)
    top_door.matrix_world = about(hinge_top, Vector((1, 0, 0)), 60*h)
    door_L.matrix_world = about(hinge_L, TILT[door_L.name], 63*h)
    door_R.matrix_world = about(hinge_R, TILT[door_R.name], -63*h)
def within_part(t, p):                                      # inside a closed part: an odd number of crossings upwards
    n, at, up = 0, p.copy(), Vector((.0013, .0007, 1)).normalized()
    while n < 40:
        h = t.ray_cast(at, up)[0]
        if h is None: break
        n += 1; at = h + up*1e-4
    return n % 2 == 1
for w in wings:                                             # parts must only touch, so each can break off and hold its own insides
    t = tree(w); print("MESH body faces buried in", w.name, sum(all(within_part(t, q.center + q.normal*g) for g in (.004, -.004)) for q in body.data.polygons),
                       "overlap at the joint %.4f m" % (max(abs(v.co.x) for v in body.data.vertices) - min(abs(v.co.x) for v in w.data.vertices)))
pose(0)
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "out", "vagabond.blend"))

static = {o.name: tree(o) for o in scene.collection.objects if o.type == "MESH" and o.name not in core
          and not o.name.startswith(("fan_door", "fan_duct", "fan_vane", "hood", "lip", "keel", "tvane", "bay_door", "vent_", "roll_", "missile", "store", "well_door"))}
static_names = set(static)
moving = nozzles + [top_door, door_L, door_R] + vent_parts + [o for o, *_ in tip_plates]
hits = {}
for k in range(21):
    pose(k/20); bpy.context.view_layer.update()
    for o in moving:
        t = tree(o, o.matrix_world.copy())
        for name, b in static.items():
            if t.overlap(b): hits.setdefault((o.name, name), []).append(k*5)

pose(0); bpy.context.view_layer.update()                  # the fan and its duct stay inside the skin with the doors shut
for n in ("fan_duct", "liftFan"):
    for part in [o for o in scene.collection.objects if o.name == n or (n == "liftFan" and o.name.startswith(n))]:
        for skin_ in (body, top_door, door_L, door_R):
            if tree(part, part.matrix_world.copy()).overlap(tree(skin_, skin_.matrix_world.copy())): hits.setdefault((part.name, skin_.name), []).append(0)
def check(label, pairs):
    for a, b in pairs:
        if tree(a, a.matrix_world.copy()).overlap(tree(b, b.matrix_world.copy())): hits.setdefault((a.name, b.name), []).append(label)
def nozzle_pairs():                                       # every moving part of one nozzle against every other
    for upper, lower in zip(hoods, keels):
        up_, low_ = ([o for o, p, _ in tip_plates if p is q[0]] for q in (upper, lower))
        yield from ((a, b) for a in up_ for b in low_ + lower); yield from ((a, b) for a in low_ for b in upper)
        parts = upper + lower
        for i, a in enumerate(parts):
            for b in parts[i+1:]: yield a, b
for k in range(21):
    pose(k/20); bpy.context.view_layer.update(); check(k*5, nozzle_pairs())
for down in (-TV_DEG, -TV_DEG/2, TV_DEG/2, TV_DEG):       # vectoring, in forward flight
    pose(0, tv=(down, down)); bpy.context.view_layer.update(); check(f"vector {down}", nozzle_pairs())
    check(f"vector {down}", [(o, b) for o in nozzles for b in scene.collection.objects if b.name in static_names])
for down in (-TV_DEG, 0, TV_DEG):                          # pinched, on its own and with vectoring
    for squeeze in (.5, 1):
        pose(0, tv=(down, -down), pinch=squeeze); bpy.context.view_layer.update(); label = f"pinch {squeeze} vector {down}"
        check(label, nozzle_pairs())
        check(label, [(o, b) for o in nozzles for b in scene.collection.objects if b.name in static_names])
for h in (0, .02, .05, .1, .15, .2, .25, .4, .6, .8, 1):  # vectoring at any tilt, and the two engines opposed
    for r in (-TV_DEG, -TV_DEG/2, 0, TV_DEG/2, TV_DEG):
        pose(h, tv=(r, -r)); bpy.context.view_layer.update(); label = f"tilt {h} vector {r}"
        check(label, nozzle_pairs())
        check(label, [(o, b) for o in nozzles for b in scene.collection.objects if b.name in static_names])
for k in range(5):                                    # reverse vanes, with the fan open: against the fan, doors and each other
    pose(1, 0, 0, k/4); bpy.context.view_layer.update()
    others = [(o.name, tree(o, o.matrix_world.copy())) for o in (door_L, door_R)]
    others += [(n, tree(core[n], core[n].matrix_world.copy())) for n in core if n.startswith("liftFan")]
    others += [("fan_duct", tree(scene.collection.objects["fan_duct"]))] + list(static.items())
    for i, (o, _) in enumerate(vanes):
        t = tree(o, o.matrix_world.copy())
        # the pins end in the duct wall, so only the blade of the vane counts against it
        blade = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons][:6])
        for name, b in others + [(q.name, tree(q, q.matrix_world.copy())) for q, _ in vanes[i+1:]]:
            if (blade if name == "fan_duct" else t).overlap(b):
                hits.setdefault((o.name, name), []).append(k*25)
for pair in [("hood1_0", "body_deck"), ("hood-1_0", "body_deck"), ("keel1_0", "body"), ("keel-1_0", "body")]:
    hits.pop(pair, None)                                    # the fixed lips are joined into the deck and belly panel
for (a, b), v in hits.items(): print("CLIP", a, "vs", b, "at %", v)
inside_ = [o for o in scene.collection.objects if o.name.startswith(("fan_duct_vent_wall", "fan_duct_vent_beam", "fan_duct_roll_box"))] + [o for o in scene.collection.objects if o.name.startswith(("store", "pylon"))]
still = [(o.name, tree(o)) for o in inside_]
for roll in (0, 1, -1):                                 # the vents' moving parts against each other, their walls and the stores
    for k in range(21):
        pose(k/20, roll=roll); bpy.context.view_layer.update(); ts = [(o.name, tree(o, o.matrix_world.copy())) for o in vent_parts]
        for i, (a, t) in enumerate(ts):
            for b, u in ts[i+1:] + [w for w in still if not a.startswith("vent_door") or "beam" in w[0]]:
                if t.overlap(u): hits.setdefault((a, b), []).append(k*5)
for (a, b), v in hits.items():
    if a.startswith(("vent_", "roll_")): print("CLIP", a, "vs", b, "at %", sorted(set(v)))
seals = [(o.name, tree(o)) for o in scene.collection.objects if "_seal_" in o.name]
for k in range(21):                                   # the fan's and the vents' doors against every seal
    pose(k/20); bpy.context.view_layer.update()
    for o in [top_door, door_L, door_R] + [d for d, *_ in vent_doors]:
        t = tree(o, o.matrix_world.copy())
        for name, b in seals:
            if t.overlap(b): print("CLIP seal", o.name, "vs", name, "at %", k*5)
for k in range(11):                                   # bay doors and stores, including against the gear
    pose(0, k/10); bpy.context.view_layer.update()
    gear = {n: tree(core[n], core[n].matrix_world.copy()) for n in GEAR}
    for o in [d for d, _, _ in bay_doors]:
        t = tree(o, o.matrix_world.copy())
        for name, b in list(gear.items()) + [(m.name, tree(m)) for m in missiles] + list(static.items()) + seals:
            if t.overlap(b): hits.setdefault((o.name, name), []).append(k*10)
for m in missiles:
    for name, b in list(static.items()) + [(n.name, tree(n)) for n in scene.collection.objects if n.name.startswith("fan_duct_bay")]:
        if tree(m).overlap(b): hits.setdefault((m.name, name), []).append(0)
for (a, b), v in hits.items():
    if a.startswith(("bay_door", "missile")): print("CLIP", a, "vs", b, "at %", v)
for k in range(11):                                   # wing stores against the airframe, nozzles and moving gear
    pose(k/10, 0, k/10); bpy.context.view_layer.update()
    others = list(static.items()) + [(n, tree(core[n], core[n].matrix_world.copy())) for n in GEAR] + [(o.name, tree(o, o.matrix_world.copy())) for o in nozzles]
    for m in [o for o in scene.collection.objects if o.name.startswith("store")]:
        t = tree(m)
        for name, b in others:
            if not name.startswith("pylon") and t.overlap(b): hits.setdefault((m.name, name), []).append(k*10)
for (a, b), v in hits.items():
    if a.startswith("store"): print("CLIP", a, "vs", b, "at %", v)
print("STORE lowest z %.2f, ground %.2f" % (min((o.matrix_world @ v.co).z for o in scene.collection.objects if o.name.startswith("store") for v in o.data.vertices), GROUND))
for k in range(41):                                   # wheel doors against the moving gear
    pose(0, 0, k/40); bpy.context.view_layer.update()
    for d, _, _ in well_doors:
        t = tree(d, d.matrix_world.copy())
        for n in GEAR:
            if t.overlap(tree(core[n], core[n].matrix_world.copy())): hits.setdefault((d.name, n), []).append(k*100//40)
seats = ("body", "wing", "boom", "fan_duct_bay_well", "well_door", "well_lip")   # a shut door rests on these
around = [(o.name, tree(o, o.matrix_world.copy())) for o in scene.collection.objects
          if o.type == "MESH" and o.name not in GEAR and not o.name.startswith(("well_door", "store"))]
for k in range(101):                                  # main wheel doors against the airframe as they close
    pose(0, 0, 0.85 + 0.15*k/100); bpy.context.view_layer.update()
    for d, _, _ in well_doors:
        if "nose" in d.name: continue
        t = tree(d, d.matrix_world.copy())
        for name, b in around:
            if k > 90 and name.startswith(seats): continue
            if t.overlap(b): hits.setdefault((d.name, name), []).append(85 + k*15//100)
solid = [o for o in scene.collection.objects
         if o.type == "MESH" and o.name not in GEAR and not o.name.startswith(("well_door", "store"))]
for k in range(81):                                   # all gear against the airframe through the whole retraction
    pose(0, 0, k/80); bpy.context.view_layer.update()
    skins = [(o.name, tree(o, o.matrix_world.copy())) for o in solid]
    for n in GEAR:
        t = tree(core[n], core[n].matrix_world.copy())
        for name, b in skins:
            if t.overlap(b): hits.setdefault((n, name), []).append(k*100//80)
for (a, b), v in hits.items():
    if a in GEAR: print("CLIP", a, "vs", b, "at %", v)
pose(0, 0, 1); bpy.context.view_layer.update()
for o in [o for o in scene.collection.objects if o.name.startswith("fan_duct_bay_well")]:
    for n in GEAR:
        if tree(o).overlap(tree(core[n], core[n].matrix_world.copy())): hits.setdefault((o.name, n), []).append(100)
for (a, b), v in hits.items():
    if a.startswith(("well_door", "fan_duct_bay_well")): print("CLIP", a, "vs", b, "at %", v)
pairs = [(door_R, door_L)] + [tuple(bpy.data.objects[n + g] for g in ("1", "-1")) for n in ("bay_door_front", "bay_door_rear", "well_door_nose")]
for k in range(101):                                  # each pair of belly doors against each other as it opens, finely at the start
    t_ = (k/100)**2; pose(t_, t_, 1 - .23*t_); bpy.context.view_layer.update(); check(round(t_*100, 2), pairs)
for a, b in pairs:
    if (a.name, b.name) in hits: print("CLIP", a.name, "vs", b.name, "at %", hits[a.name, b.name])
pose(0, 1); bpy.context.view_layer.update(); belly_open = [d for d, *_ in bay_doors if "side" not in d.name]
print("STORE open belly bay doors %.3f m above the ground" % (min((d.matrix_world @ v.co).z for d in belly_open for v in d.data.vertices) - GROUND))
pose(0); bpy.context.view_layer.update(); _t = [tree(d, d.matrix_world.copy()) for d in belly_open]
print("STORE nearest belly missile to a shut door %.3f m" % min(t.find_nearest(v.co)[3] for m in missiles if m.name.startswith(("missile_front", "missile_rear")) for v in m.data.vertices for t in _t))
exec(open(os.path.join(SRC, "main_wells_check.py")).read())
exec(open(os.path.join(SRC, "nose_check.py")).read())
print("CLIP hits:", len(hits))

exec(open(os.path.join(SRC, "gear_fit.py")).read())
exec(open(os.path.join(SRC, "poc_mesh.py")).read())
exec(open(os.path.join(SRC, "wire.py" if os.environ.get("WIRE") else "renders.py")).read())
