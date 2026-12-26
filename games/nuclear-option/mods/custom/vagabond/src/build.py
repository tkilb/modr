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
INSIDE = mat("inside", (0.02, 0.022, 0.027), 0.4, 0.65)

# only the lift fan blades come from the Vortex; the landing gear is the Vagrant's
def stock(key): return pickle.load(open(os.path.join(ROOT, "stock", key + ".pkl"), "rb"))
core = {}
for p in stock("smallfighter1"):
    if p["name"].startswith("liftFan_blades") and not HIDE.search(p["name"]): core[p["name"]] = mesh(p["name"], p["v"], p["f"], METAL)
exec(open(os.path.join(SRC, "gear.py")).read())
exec(open(os.path.join(SRC, "front.py")).read())     # section(), canopy, cheek intakes, nose light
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
def key(p): return tuple(round(c, 4) for c in p)
creases = {key(aft_ring(k)[j]) for k in HULL for j in range(0, 49, 6)}
for e in body.data.edges:
    a, b = (body.data.vertices[i].co for i in e.vertices)
    if max(a.y, b.y) < -1.3 and abs(a.y - b.y) > 1e-3: e.use_edge_sharp = key(a) in creases and key(b) in creases
def tail_ring(y):                                        # a thin lip over the nozzles: its underside stays above the nozzles
    up = [(x, y, z) for x, z in deck_upper(y)]
    return up + [(-1.06, y, .15), (1.06, y, .15)]
grid("body_deck", [tail_ring(y) for y in (-4.45, -4.57, -4.69)], SKIN, sharp=25)
chine_strip([(k[0], k[1] + bulge(k[0], k[4]), k[2], k[3], k[4]) for k in map(nose_hull, spline(F)) if 4.1 < k[0] < 7.45],
            lip=(1.58, 3.7 + .40, -.06))              # the nose light runs over the bump onto the intake lip

# the centre wall between the nozzles doubles as the centre tail
def wall(name, x, stations):                             # station: y, half width, top z, bottom z
    grid(name, [[(x-w, y, t), (x+w, y, t), (x+w, y, b), (x-w, y, b)] for y, w, t, b in stations], SKIN, sharp=25)
wall("wall_mid", 0, [(-4.2, .11, .22, -.20), (-4.69, .17, .19, -.23), (-5.05, .14, .12, -.19), (-5.45, .055, .04, -.10)])
# V fins (Ifrit angle and outline). SEAT_U: where each pivots on its fairing, measured along the fin from its datum
SEAT_U = -.26
K = [(SEAT_U + .015, -2.83, -6.055, 1.27), (2.65, -5.10, -6.20, .3), (3.05, -5.41, -6.06, .1)]
V = [tuple(a + (b-a)*i/12 for a, b in zip(p, q)) for p, q in zip(K, K[1:]) for i in range(12)] + [K[-1]]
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

# the wing root blend (owner approved the wires, 2026-12-26), final coordinates: one edge from the intake lip into the
# wing's leading edge, the intake shoulder flowing into the wing's top, a fillet underneath above the side bays.
ROOT_EDGE = [(-1.0, 3.30), (-.2, 2.35), (1.2, 1.95), (2.6, 1.72), (4.1, 1.58)]        # (y, x)
BAY_TOP = -.29                                             # the side face stays flat up to here: the bay doors
_wingR = tree(wings[0])
def _step(y, a, b): t = max(0.0, min(1.0, (a - y)/(a - b))); return t*t*(3 - 2*t)     # 0 at y=a, 1 at y=b, aft of it
def _on_wing(x, y, top, otherwise):
    h = _wingR.ray_cast(Vector((x, y, 3 if top else -3)), Vector((0, 0, -1 if top else 1)))[0]
    return Vector((x, h.z + (-.006 if top else .006))) if h else otherwise
def _bez(a, b, c, d, t): return a*(1-t)**3 + b*3*t*(1-t)**2 + c*3*t*t*(1-t) + d*t**3
def cheek_ring(k, s_, n_):
    y, xp, zp, xo, zo, xl, zl, xb, zb = k
    P1, P2, P4, P5 = Vector((xp, zp)), Vector((xo, zo)), Vector((xl, zl)), Vector((xb, zb))
    Bb, Bt = Vector((BURIED, zb)), Vector((BURIED, zp))
    corners, count = [P1, P2, P4, P5, Bb, Bt], [14, 16, 10, 4, 10, 6]
    flat_ = []
    for i, m_ in enumerate(count):
        flat_ += [corners[i].lerp(corners[(i+1) % 6], j/m_) for j in range(m_)]
    edge = Vector((max(xo, spline_x(y)), -.09))
    k_wing, k_end, k_under = _step(y, .4, -.8), _step(y, -3.0, -4.5), _step(y, -1.6, -3.1)
    T = edge.lerp(_on_wing(2.45, y, True, edge), k_wing).lerp(P2, k_end)
    U = (edge + Vector((0, -.004))).lerp(_on_wing(2.0, y, False, edge), k_wing)
    U = U.lerp(_on_wing(1.2, y, True, P2), k_under)          # over the wheel wells the underside stays inboard of them
    Q = P4.lerp(P2, max(0.0, min(1.0, (BAY_TOP - zl)/(zo - zl))))
    c1, c2 = T.lerp(P1, .0), T
    up = [_bez(P1, P1 + Vector(((T.x - xp)*.45, -.01)), T + Vector(((xp - T.x)*.35, .03 + .10*(1 - k_wing))), T, j/14) for j in range(14)]
    def clear(p):                                            # never under the wing's own top: the folded struts are there
        h = _on_wing(p.x, y, True, p) if p.x > 1.2 else p
        return Vector((p.x, max(p.y, h.y + .012))) if h is not p else p
    up = [clear(p) if y < -3.0 else p for p in up]
    def across(j):                                           # from top to underside, inside the wing over the wheels
        p = T.lerp(U, j/6)
        return p.lerp(_on_wing(p.x, y, True, p) + Vector((0, -.006)), k_under)
    low = [across(j) for j in range(6)]
    low += [_bez(U, U.lerp(Q, .4) + Vector((0, .02*k_wing)), Q + Vector((.05, .07))*(1 - k_under), Q, j/7) if k_under < 1 else U.lerp(Q, j/7) for j in range(7)]
    low += [Q.lerp(P4, j/3) for j in range(3)]
    curved = up + low + flat_[30:]
    m = _step(y, 3.7, 2.4)                                   # the mouth keeps its flat faces
    f = max(0.0, 1 - n_/10)                                  # its rake
    lead, rk = [-.15, .40, -.30, -.45, -.45, -.15], []
    for i, c_ in enumerate(count): rk += [lead[i] + (lead[(i+1) % 6] - lead[i])*j/c_ for j in range(c_)]
    return [(s_*v.x, y + f*r, v.y) for v, r in zip((a.lerp(b, m) for a, b in zip(flat_, curved)), rk)]
def spline_x(y):
    for (a, xa), (b, xb) in zip(ROOT_EDGE, ROOT_EDGE[1:]):
        if a <= y <= b: return xa + (xb - xa)*(y - a)/(b - a)
    return ROOT_EDGE[0][1] if y < ROOT_EDGE[0][0] else ROOT_EDGE[-1][1]
for s_ in (1, -1):
    old = scene.collection.objects[f"cheek{s_}"]
    new = grid(f"blend{s_}", [cheek_ring(k, s_, i) for i, k in enumerate(spline(INTAKE, 16))], SKIN, caps=(False, True), sharp=30)
    old.data = new.data; bpy.data.objects.remove(new)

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

# the fairings beside the nozzles, in final coordinates: they carry the V fins' roots aft and close the nozzle bay
# station: y, inner x, outer x, top z, bottom z
# each has one flat seat square to its fin, the same line from end to end, so the fin can turn on it
FIN = math.radians(41); ALONG, ACROSS = (math.cos(FIN), math.sin(FIN)), (-math.sin(FIN), math.cos(FIN))     # (x, z)
def seat(h): return (1.38 + SEAT_U*ALONG[0] + h*ACROSS[0], .12 + SEAT_U*ALONG[1] + h*ACROSS[1])
# station: y, inner x, outer x, bottom z, seat half width (narrowing to a point at the aft end)
FAIR = [(-4.2, .99, 1.29, -.18, .12), (-6.0, .99, 1.34, -.28, .12), (-7.3, .97, 1.34, -.50, .12), (-8.0, 1.0, 1.32, -.36, .12),
        (-8.68, 1.14, 1.22, -.19, .035)]
def fair_ring(k, s):
    y, a, b, u, w = k; c = (b-a)*.28
    (xi, zi), (xo, zo) = seat(w), seat(-w)                     # inboard (high) and outboard (low) edges of the seat
    pts = [(a, zi-.05), (xi, zi), (xo, zo), (b, zo-.04), (b, u+.07), (b-c, u), (a+c*.5, u), (a, u+.05)]
    return [(s*x, y, z) for x, z in pts]
for s_ in (1, -1):
    o = grid(f"boom{s_}", [fair_ring(k, s_) for k in FAIR], SKIN, sharp=25)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
for v in body.data.vertices:                               # the body's aft outer corner showed through the fairings
    if v.co.y < -7.2 and v.co.z < .1:
        lim = 1.31 - min(1.0, (-7.2 - v.co.y)/.4)*.14
        if abs(v.co.x) > lim: v.co.x = math.copysign(lim, v.co.x)

# the KR-67's own vectoring paddles (owner, 2026-12-26), scaled to our exits; their tips finish level with the fin ends
FIN_END, PADDLE, TV_DEG = -8.80, .7, 20                    # paddle scale across and up; vectoring either way
EXIT_Y = S(YH) - DUCT_ADD
EXIT_Z = ZC + RAISE - tail_drop(EXIT_Y)
bm = bmesh.new(); bm.from_mesh(body.data)                  # the body's aft wall ran across both nozzles: open it
for co, no in [((x, 0, 0), (1, 0, 0)) for s_ in (1, -1) for x in (s_*(NX - HW), s_*(NX + HW))] + [((0, 0, EXIT_Z + HH), (0, 0, 1))]:
    wall_ = [f for f in bm.faces if abs(f.calc_center_median().y - (EXIT_Y + .25)) < .03 and abs(f.normal.y) > .99]
    bmesh.ops.bisect_plane(bm, geom=wall_ + list({e for f in wall_ for e in f.edges}) + list({v for f in wall_ for v in f.verts}), plane_co=co, plane_no=no)
    bm.normal_update()
gone = [f for f in bm.faces if abs(f.calc_center_median().y - (EXIT_Y + .25)) < .03 and abs(f.normal.y) > .99
        and abs(abs(f.calc_center_median().x) - NX) < HW and f.calc_center_median().z < EXIT_Z + HH]
bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY"); bm.to_mesh(body.data); bm.free()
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
CLOSE_DEG = 13                                             # each paddle, to shut the exit in the hover
# the deck's shelves reach up past the seats: tuck them under, easing in ahead of the fins
for o in (body, scene.collection.objects["body_deck"]):
    for v in o.data.vertices:
        x, y, z = v.co
        over = (abs(x) - 1.38)*ALONG[0] + (z - .12)*ALONG[1] - (SEAT_U - .02)
        if abs(x) > .98 and y < -4.9 and over > 0:
            f = min(1.0, (-4.9 - y)/.5)
            v.co.x -= math.copysign(f*over*ALONG[0], x); v.co.z -= f*over*ALONG[1]
    o.data.update()

# the centre wall becomes a long slim spine ending level with the fins (owner: like the Ifrit)
SPINE = -6.9
o = scene.collection.objects["wall_mid"]
lo, hi = min(v.co.y for v in o.data.vertices), max(v.co.y for v in o.data.vertices)
for v in o.data.vertices: v.co.x *= .8; v.co.y = FIN_END + (v.co.y - lo)*(SPINE - FIN_END)/(hi - lo)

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
KEEL_Z, RAMP_Y = -1.17, -6.28                             # the rise starts just behind the rear bay doors' tips, so they stay flat
RAMP = (HINGE_LOW - KEEL_Z)/(RAMP_Y - EXIT_Y - .012)
CURVE = .55                                                # the belly rolls into the rise as the top does, no crease (owner)
RAMP = (HINGE_LOW - KEEL_Z)/(RAMP_Y - EXIT_Y - .012 - CURVE/2)
def ramp_z(y):
    t = max(0.0, RAMP_Y - y)
    return KEEL_Z + RAMP*(t*t/(2*CURVE) if t < CURVE else t - CURVE/2)
bm = bmesh.new(); bm.from_mesh(body.data)
for i in range(8):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, RAMP_Y - i*.09, 0), plane_no=(0, 1, 0))
for v in bm.verts:
    if v.co.y < RAMP_Y and v.co.z < -.3 and abs(v.co.x) < 1.05: v.co.z = max(v.co.z, min(HINGE_LOW, ramp_z(v.co.y)))
bm.to_mesh(body.data); bm.free()

# one clean panel under the tail, from just behind the rear bay to the bottom lips, in place of the squeezed body skin:
# its front edge is the body's own cross-section, its aft edge a straight line under the exits
PANEL_Y, PANEL_TOP = RISE_Y0, EXIT_Z
BELLY_END = EXIT_Y + .055                                  # just ahead of the lower paddles' swing
bm = bmesh.new(); bm.from_mesh(body.data)
def bisect(co, no, faces):
    bmesh.ops.bisect_plane(bm, geom=faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts}), plane_co=co, plane_no=no)
bisect((0, PANEL_Y, 0), (0, 1, 0), bm.faces[:])
bisect((0, 0, PANEL_TOP), (0, 0, 1), [f for f in bm.faces if f.calc_center_median().y < PANEL_Y])
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < PANEL_Y and f.calc_center_median().z < PANEL_TOP], context="FACES")
edge = {}
for v in bm.verts:
    if abs(v.co.y - PANEL_Y) < 1e-4 and v.co.z <= PANEL_TOP + 1e-4: edge[round(v.co.x, 3)] = v.co.copy()
bm.to_mesh(body.data); bm.free()
front = [edge[x] for x in sorted(edge)]
aft = [Vector((max(-.99, min(.99, q.x)), BELLY_END, HINGE_LOW)) for q in front]
def belly_row(t):                                          # front to aft along the belly's curve, chamfer kept
    y = front[0].y + (aft[0].y - front[0].y)*t
    off = ramp_z(y) - ((1 - t)*ramp_z(front[0].y) + t*ramp_z(aft[0].y))
    return [tuple(a.lerp(b, t) + Vector((0, 0, off))) for a, b in zip(front, aft)]
rows = [belly_row(i/16) for i in range(17)]
belly_aft = mesh("belly_aft", [q for row in rows for q in row],
                 [(i*len(front)+j, i*len(front)+j+1, (i+1)*len(front)+j+1, (i+1)*len(front)+j) for i in range(16) for j in range(len(front)-1)], SKIN)
# a centre valley down the belly tail, like the one between the engine humps on top (owner, 2026-12-26)
DIMPLE_HALF, DIMPLE_DEPTH, DIMPLE_Y0, DIMPLE_Y1 = .45, .13, -6.45, -7.25          # starts clear of the rear bay doors, tips at -6.26 (owner)
def dimple(x, y): return DIMPLE_DEPTH*ease((DIMPLE_Y0 - y)/(DIMPLE_Y0 - DIMPLE_Y1))*max(0.0, 1 - abs(x)/DIMPLE_HALF)
bm = bmesh.new(); bm.from_mesh(belly_aft.data)
for x in (-DIMPLE_HALF, 0, DIMPLE_HALF):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
for v in bm.verts: v.co.z += dimple(v.co.x, v.co.y)
bm.to_mesh(belly_aft.data); bm.free()
for q in belly_aft.data.polygons: q.use_smooth = False
bm = bmesh.new(); bm.from_mesh(body.data)
for x in (-DIMPLE_HALF, 0, DIMPLE_HALF):
    low_ = [f for f in bm.faces if f.calc_center_median().y < DIMPLE_Y0 + .1 and f.calc_center_median().z < -.5]
    bmesh.ops.bisect_plane(bm, geom=low_ + list({e for f in low_ for e in f.edges}) + list({v for f in low_ for v in f.verts}), plane_co=(x, 0, 0), plane_no=(1, 0, 0))
for v in bm.verts:
    if v.co.y < DIMPLE_Y0 and v.co.z < -.5: v.co.z += dimple(v.co.x, v.co.y)
bm.to_mesh(body.data); bm.free()
def strip(name, lower, top):                               # closes the panel up to the body: no daylight under the tail
    v = [tuple(p) for p in lower] + [(p[0], p[1], max(p[2], top)) for p in lower]; n = len(lower)
    for q in mesh(name, v, [(i, i+1, n+i+1, n+i) for i in range(n-1)], SKIN).data.polygons: q.use_smooth = False
for j, side_ in ((0, "a"), (len(front)-1, "b")): strip(f"belly_aft_side{side_}", [r[j] for r in rows], PANEL_TOP + .01)
for k, (xa, xb) in enumerate(((-.99, -.968), (-.147, .147), (.968, .99))):    # aft end, only clear of the paddles' swing
    xs_ = [xa, 0, xb] if xa < 0 < xb else [xa, xb]        # the aft end follows the valley
    strip(f"belly_aft_end{k}", [(x, BELLY_END, rows[-1][0][2] + dimple(x, BELLY_END)) for x in xs_], EXIT_Z - .17)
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
    y0, y1 = HINGE_FACE, HINGE_FACE + .22
    deck, lid, sole = tree(scene.collection.objects["body_deck"]), tree(up[0]), tree(low[0])
    yb = EXIT_Y + .013                                     # where the deck and the belly panel end: each fairing starts
    def on(t, x, y, d=-1): return t.ray_cast(Vector((x, y, -2*d)), Vector((0, 0, d)))[0].z     # on that edge and ends on
    def over(x): return min(max(x, x0 + .002), x1 - .002)                                      # the paddle's own face,
    def top0(x): return on(lid, over(x), y0 - .004)                                            # so nothing stands proud
    def top1(x): return on(deck, x, yb)
    def bot0(x): return on(sole, over(x), y0 - .004, 1)
    xs = sorted([x0 + i*(x1 - x0)/12 for i in range(13)] + [s_*DIMPLE_HALF])
    grid(f"lip_hinge_up{s_}", [[(x, y0 - .004, top0(x)), (x, yb, top1(x)), (x, yb, ua), (x, y0 - .004, ua)] for x in xs], SKIN, sharp=20)
    grid(f"lip_hinge_low{s_}", [[(x, y0 - .004, bot0(x)), (x, BELLY_END, HINGE_LOW + dimple(x, BELLY_END)), (x, BELLY_END, lb), (x, y0 - .004, lb)] for x in xs], SKIN, sharp=20)
    for k, (a, b) in enumerate(((x0 - .022, x0 - .001), (x1 + .001, x1 + .022))):
        e = x0 if k == 0 else x1
        v = [(x, y, z) for x in (a, b) for y, z in ((y0 - .2, on(sole, over(e), y0 - .2, 1) + .01), (BELLY_END, HINGE_LOW + .004),
                                                     (yb, top1(e) - .004), (y0 - .2, on(lid, over(e), y0 - .2) - .01))]
        o = mesh(f"lip_hinge_side{k}{s_}", v, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4)], SKIN)
        for q in o.data.polygons: q.use_smooth = False

# openings cut from the body skin
# weapon bay doors are flat plates (owner): press the skin they are cut from onto one plane first, easing off around it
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

def cut(planes, inside, keep_as=None, obj=None):
    obj = obj or body
    bm = bmesh.new(); bm.from_mesh(obj.data)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=co, plane_no=no)
    bm.faces.ensure_lookup_table()
    sel = [f for f in bm.faces if inside(f.calc_center_median())]
    part = None
    if keep_as:
        v = [tuple(q.co) for f in sel for q in f.verts]; faces, i = [], 0
        for f in sel: faces.append(tuple(range(i, i+len(f.verts)))); i += len(f.verts)
        part = mesh(keep_as, v, faces, SKIN)
    bmesh.ops.delete(bm, geom=sel, context="FACES_ONLY"); bm.to_mesh(obj.data); bm.free(); return part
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
# the two belly bays on one plane, level across (their half width is .63); it stops short of the tail panel's join
bay_plane = iron(body, 2, {0: (-.65, .65), 1: (-6.28, 1.66)}, {0: .15, 1: .30}, lambda c: c.z < -.3)
halves = [(chevron(0, s_*W, Y0, FAN_TOOTH), chevron(0, s_*W, Y1, FAN_TOOTH), sorted((0.0, s_*W))) for s_ in (-1, 1)]
planes = [((W, 0, 0), (1, 0, 0)), ((-W, 0, 0), (1, 0, 0)), ((0, 0, 0), (1, 0, 0))] + [q for (pa, _), (pb, _), _ in halves for q in pa + pb]
def bay(c): return any(x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x) for (_, fa), (_, fb), (x0, x1) in halves)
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
    bm.free(); mesh(name, v, f, m)
def add_door(d, axis, hinge_value, turn, centre, width):
    pts = [v.co for v in d.data.vertices if abs(v.co[axis]-hinge_value) < 0.012]
    hinge = sum(pts, Vector()) / len(pts); hinge.y = 0
    for v in d.data.vertices:                                 # panel gap
        v.co[axis] = centre + (v.co[axis]-centre) * (1 - 0.02/width)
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
HALF, CEIL = 0.63, -0.42
for bay_name, ya, yb in (("front", -2.40, 1.444), ("rear", -6.08, -2.50)):
    for s_ in (1, -1):
        x0, x1 = sorted((0.0, s_*HALF))
        point = math.tan(math.radians(30)) * HALF/2           # the rear bay's ends point outwards, like the gear doors
        rear_end = -point if bay_name == "rear" else point    # the front bay's back edge runs parallel to the rear bay's front
        front_end = point                                     # the front bay's front edge runs parallel to the fan doors'
        (pa, fa) = chevron(0, s_*HALF, ya, rear_end)
        # the front bay's front edge copies the fan doors' tooth, a little wider than the bay, so the gap stays even
        (pb, fb) = chevron(0, s_*W, yb, FAN_TOOTH) if bay_name == "front" else chevron(0, s_*HALF, yb, front_end)
        d = cut([((0, 0, 0), (1, 0, 0)), ((s_*HALF, 0, 0), (1, 0, 0))] + pa + pb,
                lambda c: x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x) and c.z < -0.3, f"bay_door_{bay_name}{s_}")
        walls(f"fan_duct_bay_{bay_name}{s_}", d, lambda p: Vector((p.x, p.y, CEIL)),
              lambda a, b: abs(a.x) < 1e-3 and abs(b.x) < 1e-3)
        add_door(d, 0, s_*HALF, s_*-92, s_*HALF/2, HALF)
    back, front = ya+min(0, rear_end), yb+front_end
    edge_f = [(HALF, front), (-HALF, front)]
    if bay_name == "front":                                   # the roof follows the teeth here: straight across, it would reach into the fan duct
        _, edge = chevron(0, W, yb, FAN_TOOTH)
        edge_f = [(x, edge(abs(x)) if x else yb) for x in (HALF, W/2, 0, -W/2, -HALF)]
    roof = [(x, y, CEIL) for x, y in [(-HALF, back), (HALF, back)] + edge_f]
    mesh(f"fan_duct_bay_roof_{bay_name}", roof, [tuple(range(len(roof)))], INSIDE)
    key, dy, dz = ("rack_front", -0.62, -0.68) if bay_name == "front" else ("rack_rear", -4.55, -0.60)
    missiles += rack(f"missile_{bay_name}", key, (0, dy, dz))
VA, VB, VX0, VX1 = -7.30, -6.70, .68, .99                  # side vents: back, front, inner and outer edges
vent_doors = []
for s_ in (1, -1):
    mid = (VX0 + VX1)/2
    t_ = tree(belly_aft)                                     # the skin before the opening is cut, for the vanes
    for k, (xa, xb, edge) in enumerate(((VX0, mid, VX0), (mid, VX1, VX1))):
        x0, x1 = sorted((s_*xa, s_*xb)); point = math.tan(math.radians(30))*(xb - xa)/2
        (pa, fa), (pb, fb) = chevron(x0, x1, VA, -point), chevron(x0, x1, VB, point)
        d = cut([((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0))] + pa + pb,
                lambda c: x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x) and c.z < -.3, f"vent_door{s_}_{k}", belly_aft)
        walls(f"fan_duct_vent_wall{s_}_{k}", d, lambda p: Vector((p.x, p.y, p.z + .11)), lambda a, b: abs(abs(a.x) - mid) < 2e-3 and abs(abs(b.x) - mid) < 2e-3)
        mesh(f"fan_duct_vent_roof{s_}_{k}", [tuple(v.co + Vector((0, 0, .11))) for v in d.data.vertices], [list(q.vertices) for q in d.data.polygons], INSIDE)
        pts = [v.co for v in d.data.vertices if abs(v.co.x - s_*edge) < 2e-3]
        a, b = min(pts, key=lambda p: p.y).copy(), max(pts, key=lambda p: p.y).copy()
        centre = sum((v.co for v in d.data.vertices), Vector())/len(d.data.vertices)
        for v in d.data.vertices:                            # panel gap
            v.co.x = centre.x + (v.co.x - centre.x)*(1 - .006/(xb - xa)); v.co.y = centre.y + (v.co.y - centre.y)*(1 - .006/(VB - VA))
        a.z -= .02; b.z -= .02                               # offset hinge, so the opening edge clears the skin
        sign = min((1, -1), key=lambda g: (about(a, (b - a).normalized(), g*30) @ centre).z)
        vent_doors.append((d, a, (b - a).normalized(), sign*60))
    for k in range(4):                                       # vanes across the opening, following the skin just inside it
        y = VB - .09 - k*(VB - VA - .18)/3
        xs = [VX0 + .01 + i*(VX1 - VX0 - .02)/6 for i in range(7)]
        def inside(x, dy, lift): return Vector((s_*x, y + dy, t_.ray_cast(Vector((s_*x, y + dy, -3)), Vector((0, 0, 1)))[0].z + lift))
        rings = [[inside(x, dy, lift) for dy, lift in ((-.006, .02), (.006, .02), (.006, .09), (-.006, .09))] for x in xs]
        grid(f"fan_duct_vent_vane{s_}_{k}", rings, STEEL)
ya, yb, zl, zm, zh = -2.05, .95, -0.74, -0.52, -0.30
SIDE_TOOTH = math.tan(math.radians(30)) * (zh-zm)/2          # each side door's ends point outwards too
def side_tooth(y, out, lo, hi):                              # like chevron(), but for an upright door
    mid = (lo+hi)/2
    pts = [(y, lo), (y + out*SIDE_TOOTH, mid), (y, hi)]
    planes = [((0, p[0], p[1]), Vector((0, q[1]-p[1], p[0]-q[0])).normalized()) for p, q in zip(pts, pts[1:])]
    return planes, lambda z: y + out*SIDE_TOOTH*max(0.0, 1 - abs(z - mid)/(hi - mid))
for s_ in (1, -1):
    cheek = scene.collection.objects[f"cheek{s_}"]
    cut([((s_*1.12, 0, 0), (1, 0, 0)), ((0, 0, zl), (0, 0, 1)), ((0, 0, zh), (0, 0, 1)), ((0, ya, 0), (0, 1, 0)), ((0, yb, 0), (0, 1, 0))],
        lambda c: c.x*s_ > 1.12 and zl < c.z < zh and ya-SIDE_TOOTH < c.y < yb+SIDE_TOOTH)     # body skin hidden inside the intake would block the bay
    iron(cheek, 0, {1: (ya - SIDE_TOOTH - .02, yb + SIDE_TOOTH + .02), 2: (zl - .02, zh + .02)}, {1: .35, 2: .10}, lambda c: c.x*s_ > 1.3)
    for tag, lo, hi, hz, turn in (("up", zm, zh, zh, -95), ("low", zl, zm, zl, 95)):
        (pa, fa), (pb, fb) = side_tooth(ya, -1, lo, hi), side_tooth(yb, 1, lo, hi)
        d = cut([((0, 0, lo), (0, 0, 1)), ((0, 0, hi), (0, 0, 1))] + pa + pb,
                lambda c: lo < c.z < hi and fa(c.z) < c.y < fb(c.z) and c.x*s_ > 1.3, f"bay_door_side_{tag}{s_}", cheek)
        walls(f"fan_duct_bay_side_{tag}{s_}", d, lambda p: Vector((s_*1.18, p.y, p.z)),
              lambda a, b: abs(a.z - zm) < 1e-3 and abs(b.z - zm) < 1e-3)
        add_door(d, 2, hz, s_*turn, (lo+hi)/2, hi-lo)
    missiles += missile(f"missile_side{s_}", s_*1.26, -0.55, -0.52, "irm_s2")

# wing pylons (Ifrit layout, one missile less on each outer pylon) and the 27 mm cannon port, 540 rounds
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
port = [tree(body), tree(scene.collection.objects["cheek1"])]
def on_top(x, y):
    hits = [h for h in (t.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0] for t in port) if h]
    return max(hits, key=lambda h: h.z) + Vector((0, 0, 0.005))
GUN = [(1.22, 1.18), (1.31, .95), (1.31, .38), (1.22, .15), (1.13, .38), (1.13, .95)]        # (x, y) outline
def in_gun(c):
    inside = False
    for (ax, ay), (bx, by) in zip(GUN, GUN[1:] + GUN[:1]):
        if (ay > c.y) != (by > c.y) and c.x < ax + (bx-ax)*(c.y-ay)/(by-ay): inside = not inside
    return inside
rim = [on_top(ax + (bx-ax)*i/8, ay + (by-ay)*i/8) - Vector((0, 0, .004)) for (ax, ay), (bx, by) in zip(GUN, GUN[1:] + GUN[:1]) for i in range(8)]
planes = [((ax, ay, 0), Vector((by-ay, ax-bx, 0)).normalized()) for (ax, ay), (bx, by) in zip(GUN, GUN[1:] + GUN[:1])]
for skin_part in (body, scene.collection.objects["cheek1"], wings[0]):    # the wing root would fill the slot
    cut(planes, lambda c: c.z > (-.2 if skin_part is wings[0] else -.05) and in_gun(c), None, skin_part)
floor = [p - Vector((0, 0, .11)) for p in rim]; n = len(rim)
mesh("gun_slot", [tuple(p) for p in rim + floor], [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)] + [tuple(range(n, 2*n))], INSIDE)
mz = on_top_z = min(p.z for p in rim) - .06
grid("gun_muzzle", [[(1.22 + .032*math.cos(math.pi*i/8), y, mz + .032*math.sin(math.pi*i/8)) for i in range(16)] for y in (.2, .72)], METAL)

# main wheel wells in the wing roots: one door each, hinged on its outboard edge, open while the gear is down
well_doors = []
TOOTH = math.tan(math.radians(30))                       # door ends point outwards at about the Ifrit's angle
WX0, WX1, WY0, WY1 = 1.22, 1.975, -5.65, -3.40
DOOR_GAP = .036                                             # door edge to fairing, before the 3% panel gap
for i, s_ in enumerate((1, -1)):
    x0, x1 = sorted((s_*WX0, s_*WX1))
    tip = TOOTH * (WX1-WX0)/2                                   # the corners stay at WY0 and WY1: the gear needs that much
    (pa, fa), (pb, fb) = chevron(s_*WX0, s_*WX1, WY0, -tip), chevron(s_*WX0, s_*WX1, WY1, tip)
    box_planes = [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0))] + pa + pb
    within = lambda c: x0 < c.x < x1 and fa(c.x) < c.y < fb(c.x)
    cut(box_planes, within, None, scene.collection.objects[f"boom{s_}"])          # boom skin buried in the wing root
    d = cut(box_planes, lambda c: within(c) and c.z < -0.14, f"well_door{s_}", wings[i])
    top = tree(wings[i])
    def under_wing_top(c):
        hit = top.ray_cast(Vector((c.x, c.y, 3)), Vector((0, 0, -1)))[0]
        return hit is not None and c.z < hit.z
    cut(box_planes, lambda c: within(c) and under_wing_top(c), None, body)        # body skin buried in the wing root
    def ceil(p): return Vector((p.x, p.y, max(p.z, top.ray_cast(Vector((p.x, p.y, 3)), Vector((0, 0, -1)))[0].z - 0.004)))
    walls(f"fan_duct_bay_well{s_}", d, ceil, lambda a, b: False, WELL)
    mesh(f"fan_duct_bay_wellroof{s_}", [tuple(ceil(v.co)) for v in d.data.vertices], [list(p.vertices) for p in d.data.polygons], WELL)
    for k, yy in enumerate((-5.25, -4.55)):                     # roof ribs, clear of the folded wheel
        line = [ceil(Vector((s_*(WX0 + .03 + (WX1-WX0-.06)*j/8), yy, -9))) for j in range(9)]
        grid(f"fan_duct_bay_wellrib{s_}_{k}", [[(p.x, p.y-.015, p.z-.001), (p.x, p.y+.015, p.z-.001), (p.x, p.y+.015, p.z-.022), (p.x, p.y-.015, p.z-.022)] for p in line], WELL, sharp=25)
    # the door's inboard edge follows the fairing; the well behind keeps its full size for the folding wheel
    fairing = tree(scene.collection.objects[f"cheek{s_}"]); skin = tree(d)
    def fairing_x(y):                                          # how far out the fairing reaches at the door's height
        out = WX0
        zs = [h.z for h in (skin.ray_cast(Vector((s_*x, y, -3)), Vector((0, 0, 1)))[0] for x in (1.23, 1.3, 1.4, 1.5)) if h]
        if not zs: return out
        for i in range(int((max(zs) - min(zs) + .06)/.01) + 1):
            hit = fairing.ray_cast(Vector((s_*3, y, min(zs) - .04 + .01*i)), Vector((-s_, 0, 0)))[0]
            if hit: out = max(out, abs(hit.x) + DOOR_GAP)
        return out
    reach = [(y, fairing_x(y)) for y in (WY0 + (WY1-WY0)*i/60 for i in range(61))]
    x_in = reach[0][1]                                         # square at the rear; one straight cut where the fairing comes out
    def front_x(y0): return max(x_in + (x-x_in)*(WY1-y0)/(y-y0) for y, x in reach if y > y0)
    def area(y0): return (front_x(y0)-x_in) * (WY1-y0)
    y0 = min((y for y, _ in reach[:-1] if all(x <= x_in + 1e-4 for yy, x in reach if yy <= y)), key=area)
    xf = front_x(y0); slope = (xf-x_in) / (WY1-y0)
    edge_line = [(WY0-.2, x_in), (y0, x_in), (WY1+.2, xf + slope*.2)]
    print("MESH well door edge: x %.3f up to y %.2f, then straight to x %.3f at y %.2f" % (x_in, y0, xf, WY1))
    def trim_x(y):
        for (ya, xa), (yb, xb) in zip(edge_line, edge_line[1:]):
            if ya <= y <= yb: return xa + (xb-xa)*(y-ya)/(yb-ya)
        return edge_line[-1][1]
    planes = [((s_*xa, ya, 0), Vector((yb-ya, -s_*(xb-xa), 0)).normalized())        # one plane per bend: repeats make slivers
              for (_, before), (ya, xa), (yb, xb) in zip(edge_line[:1] + edge_line, edge_line, edge_line[1:])
              if max(xa, xb) > WX0 and not before == xa == xb]
    cut(planes, lambda c: s_*c.x < trim_x(c.y), f"well_lip{s_}", d)   # the trimmed strip stays as fixed skin: no open slot
    edge_ = [v.co for v in d.data.vertices if abs(v.co.x - s_*WX1) < 0.02]
    hinge = sum(edge_, Vector()) / len(edge_); hinge.y = 0
    for v in d.data.vertices: v.co.x = s_*(WX0+WX1)/2 + (v.co.x - s_*(WX0+WX1)/2)*0.97        # panel gap
    well_doors.append((d, hinge, -s_*104))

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
        edge_ = [v.co for v in d.data.vertices if abs(v.co.x - s_*NW) < 0.012]
        hinge = sum(edge_, Vector()) / len(edge_); hinge.y = 0
        # the hinge line sits a little inboard of and above the skin edge, like an offset hinge, so that the open door's
        # edge ends up just inside the belly: otherwise it shows daylight where the belly curves up to the nose
        hinge.x, hinge.z = s_*.191, hinge.z + .006
        for v in d.data.vertices: v.co.x *= 0.97                           # panel gap at the hinge only: the doors meet in the middle
        well_doors.append((d, hinge, -s_*98))
    for k, yy in enumerate((3.5, 4.1, 4.65)):
        grid(f"fan_duct_bay_wellnoserib{s_}_{k}", [[(x, yy-.015, NCEIL-.001), (x, yy+.015, NCEIL-.001), (x, yy+.015, NCEIL-.025), (x, yy-.015, NCEIL-.025)] for x in (s_*.005, s_*(NW-.02))], WELL, sharp=25)

# every door gets real thickness, inwards from the skin, so that it does not look like a sheet of paper when open
DOOR_T = .025
def thicken(o, inward):                                  # inward: from a point on the door towards the inside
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
        return d.normalized() * min(DOOR_T, d.length*.5)
    inset = {v: bevel(v) for v in bm.verts}
    inner = {v: bm.verts.new(v.co - out[v]*DOOR_T + inset[v]) for v in list(bm.verts)}
    skin = list(bm.faces)
    back = [bm.faces.new([inner[v] for v in reversed(f.verts)]) for f in skin]
    for e in rim: back.append(bm.faces.new((e.verts[0], e.verts[1], inner[e.verts[1]], inner[e.verts[0]])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k = len(o.data.materials); o.data.materials.append(INSIDE)
    for f in back: f.material_index = k
    bm.to_mesh(o.data); bm.free()
axis_point = lambda c: Vector((0, c.y, -.2))             # the fuselage centre line
for o in [d for d, _, _ in well_doors] + [d for d, _, _ in bay_doors] + [door_L, door_R, top_door]:
    flat = o.name.startswith(("well_door", "fan_door"))  # belly and deck doors: inwards is straight up or down
    thicken(o, (lambda c: Vector((0, 0, -1 if o is top_door else 1))) if flat else (lambda c: axis_point(c) - c))

# body, intakes and the doors cut from them are shaded as flat faces: smoothed normals drew a zigzag along the nose
for o in scene.collection.objects:
    if o.type == "MESH" and o.name.startswith(("body", "cheek", "boom", "wall", "bay_door", "fan_door", "well_door_nose")):
        for p in o.data.polygons: p.use_smooth = o.name.startswith("cheek") or o.name.startswith("body") and p.center.y < -3.0 and p.center.z > -.12     # flat below: the switch drew a ridge

# panel lines
bpy.context.view_layer.update()
trees = [tree(body), tree(scene.collection.objects["body_deck"])] + [tree(o) for o in wings]
body_lines = [[(0.03, -0.3), (0.32, -0.55), (0.62, -0.3), (0.91, -0.55)], [(0.46, -2.9), (0.70, -2.9), (0.74, -3.7), (0.48, -3.7), (0.46, -2.9)],    # hump access hatch
              [(0.7, 1.3), (0.9, -1.1)]]
wing_lines = [[(2.1, -5.2), (3.9, -4.65), (5.7, -4.0)], [(3.9, -4.65), (3.9, -5.25)]]       # control surfaces
for line in [[(x, S(y)) for x, y in l] for l in body_lines] + wing_lines:
    decal(line, LINE)

def pose(h, bays=0, gear=0, rev=0, tv=(0, 0), pinch=0):             # tv: each engine's vectoring, degrees of exhaust down (right, left)
    gear_pose(gear)
    for o, pivot in vanes: o.matrix_world = about(pivot, Vector((1, 0, 0)), REVERSE*rev)
    shut = min(1.0, max(0.0, (gear - 0.93)/0.07))             # the wheel door closes once the leg is nearly up
    for d, hinge, turn in well_doors:
        d.matrix_world = about(hinge, Vector((0, 1, 0)), turn*(1 - shut))
    for d, hinge, turn in bay_doors: d.matrix_world = about(hinge, Vector((0, 1, 0)), turn*bays)
    for upper, lower, down in zip(hoods, keels, tv):
        v = max(-TV_DEG, min(TV_DEG, down)); shut_ = CLOSE_DEG*max(h, .5*pinch)
        for o in upper: o.matrix_world = about(hinge_of(1), Vector((1, 0, 0)), shut_ + v*(1 - h))
        for o in lower: o.matrix_world = about(hinge_of(-1), Vector((1, 0, 0)), -shut_ + v*(1 - h))
    for d, a, axis, turn in vent_doors: d.matrix_world = about(a, axis, turn*h)
    top_door.matrix_world = about(hinge_top, Vector((1, 0, 0)), 60*h)
    door_L.matrix_world = about(hinge_L, Vector((0, 1, 0)), 70*h)
    door_R.matrix_world = about(hinge_R, Vector((0, 1, 0)), -70*h)
# the tail panel and the belly ahead of it are one welded skin (owner, 2026-12-26)
bm = bmesh.new(); bm.from_mesh(body.data); bm.from_mesh(belly_aft.data)
def on_seam(v): return abs(v.co.y - PANEL_Y) < 1e-3
for p in [v.co.copy() for v in bm.verts if on_seam(v)]:     # a point only one side has: split the other side's edge there
    for e in [e for e in bm.edges if e.is_boundary and all(on_seam(v) for v in e.verts)]:
        a, b = (v.co for v in e.verts); d = b - a
        t = (p - a).dot(d)/max(d.length_squared, 1e-12)
        if .001 < t*d.length < d.length - .001 and (a + d*t - p).length < .002:
            bmesh.utils.edge_split(e, e.verts[0], t); break
bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.y - PANEL_Y) < 1e-3], dist=2e-3)
print("MESH belly seam open edges:", sum(1 for e in bm.edges if e.is_boundary and all(abs(v.co.y - PANEL_Y) < 1e-3 and v.co.z < -.6 for v in e.verts)))
floor_ = bay_plane[0] + bay_plane[1]*-6.28                  # behind the doors nothing hangs below their line: it showed as a swell
for v in bm.verts:
    if -7.0 < v.co.y < -6.2 and abs(v.co.x) < .65 and -1.3 < v.co.z < floor_: v.co.z = floor_
bm.to_mesh(body.data); bm.free()
bpy.data.objects.remove(belly_aft)
pose(0)
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "out", "vagabond.blend"))

static = {o.name: tree(o) for o in scene.collection.objects if o.type == "MESH" and o.name not in core
          and not o.name.startswith(("fan_door", "fan_duct", "fan_vane", "hood", "lip", "keel", "tvane", "bay_door", "vent_door", "missile", "store", "well_door"))}
static_names = set(static)
moving = nozzles + [top_door, door_L, door_R] + [d for d, *_ in vent_doors]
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
for k in range(11):                                   # bay doors and stores, including against the gear
    pose(0, k/10); bpy.context.view_layer.update()
    gear = {n: tree(core[n]) for n in GEAR}
    for o in [d for d, _, _ in bay_doors]:
        t = tree(o, o.matrix_world.copy())
        for name, b in list(gear.items()) + [(m.name, tree(m)) for m in missiles]:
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
print("CLIP hits:", len(hits))

exec(open(os.path.join(SRC, "gear_fit.py")).read())
exec(open(os.path.join(SRC, "poc_mesh.py")).read())
exec(open(os.path.join(SRC, "wire.py" if os.environ.get("WIRE") else "renders.py")).read())
