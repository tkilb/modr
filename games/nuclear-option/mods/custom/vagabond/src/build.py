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
body = grid("body", [aft_ring(k) for k in HULL], SKIN, caps=(True, True), sharp=25)
def key(p): return tuple(round(c, 4) for c in p)
creases = {key(aft_ring(k)[j]) for k in HULL for j in range(0, 49, 6)}
for e in body.data.edges:
    a, b = (body.data.vertices[i].co for i in e.vertices)
    if max(a.y, b.y) < -1.3 and abs(a.y - b.y) > 1e-3: e.use_edge_sharp = key(a) in creases and key(b) in creases
def tail_ring(y):                                        # a thin lip over the nozzles: its underside stays above the nozzles
    up = [(x, y, z) for x, z in deck_upper(y)]
    return up + [(-1.06, y, .15), (1.06, y, .15)]
grid("body_deck", [tail_ring(y) for y in (-4.45, -4.57, -4.69)], SKIN, sharp=25)
chine_strip([k for k in spline(F) if 3.7 < k[0] < 7.45], lip=(1.63, 3.7 + .38, -.23))    # nose light runs onto the intake lip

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
NX, HW, ZC, HH, YH = 0.57, 0.28, -0.12, 0.15, -4.7      # exit: half width, centre, half height, station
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

# the intake fairings' tails ease in behind the side bays, to pass inboard of the folding main wheels. Final
# coordinates: from TUCK_Y0 the outer face blends along an S-curve into a width of TUCK_X1 at TUCK_Y1, with no crease.
TUCK_Y0, TUCK_Y1, TUCK_X1 = -2.58, -3.75, 1.23   # not further forward: the side bays
for s_ in (1, -1):
    cheek = scene.collection.objects[f"cheek{s_}"]
    bm = bmesh.new(); bm.from_mesh(cheek.data)
    for i in range(1, 30):                                     # more cross-sections, so the curve reads as a curve
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, TUCK_Y0 - i*.07, 0), plane_no=(0, 1, 0))
    bm.to_mesh(cheek.data); bm.free()
    rings = {}
    for v in cheek.data.vertices:
        if v.co.y < TUCK_Y0: rings.setdefault(round(v.co.y, 3), []).append(v)
    for y, ring in rings.items():                              # each cross-section is squeezed towards its buried side
        width = max(abs(v.co.x) for v in ring)
        u = min(1.0, (TUCK_Y0-y) / (TUCK_Y0-TUCK_Y1)); ease = u*u*(3 - 2*u)
        limit = width + (TUCK_X1-width)*ease
        for v in ring:
            if abs(v.co.x) > BURIED: v.co.x = s_*(BURIED + (abs(v.co.x)-BURIED) * (limit-BURIED) / (width-BURIED))

# the tail (owner, 2026-12-25): the engines sit TAIL_DROP lower with the top sloping down to them, and the belly sweeps
# up to meet them, so no flat face is left under the nozzles. Final coordinates. The engines only come down behind the
# rear weapon bay: its missiles lie right beside the ducts.
TAIL_DROP, DROP_Y0, DROP_Y1 = .25, -5.7, -7.1
RISE_Y0, TAIL_END, AXIS = -6.1, -7.29, -.12                     # the belly starts up at RISE_Y0; below AXIS counts as belly
FLUSH = ZC + .08 - .17 - .03 - TAIL_DROP                               # the lowered nozzles' lower edge
def tail_drop(y):
    t = max(0.0, min(1.0, (DROP_Y0 - y) / (DROP_Y0 - DROP_Y1))); return TAIL_DROP * t*t*(3 - 2*t)
def old_belly(y): return belly(max(y + SL, BELLY[0][0]))
def tail_point(c, hull):
    if hull and c.z < AXIS:                                     # squeeze the lower half between the axis and the new belly line
        old = old_belly(c.y); t = max(0.0, min(1.0, (RISE_Y0 - c.y) / (RISE_Y0 - TAIL_END)))
        new, axis = old + (FLUSH - old_belly(TAIL_END)) * t**1.6, AXIS - tail_drop(c.y)
        return Vector((c.x, c.y, axis + (c.z - AXIS) * (axis - new) / (AXIS - old)))
    return Vector((c.x, c.y, c.z - tail_drop(c.y)))
for o in scene.collection.objects:
    hull = o.name in ("body", "body_deck")
    if o.type != "MESH" or not (hull or o.name.startswith(("nacelle", "liner", "fan_duct_throat", "wall_"))): continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    for i in range(12):                                        # more cross-sections, so the slopes read as curves
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, DROP_Y0 - i*.13, 0), plane_no=(0, 1, 0))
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

# lobster nozzle (owner, 2026-12-25), in final coordinates. Top and bottom each have a fixed lip just aft of the exit
# with composite plates nested outside it, small at the root to large at the tip, so nothing stowed is in the exhaust.
# The top plates curl down for pitch down and VTOL, the bottom ones curl up for pitch up, and one double-wedge vane
# across the middle of each exit tilts with them. No flaps and no upright vanes.
STEEL = mat("vane steel", (.45, .45, .47), 1.0, .3)
CMC = [mat("cmc dark", (.11, .095, .085), .5, .55), mat("cmc light", (.19, .165, .14), .5, .55)]
ARC, TEETH, TV_DEG = math.radians(28), math.radians(3), 20     # arc per plate, saw tooth depth, vectoring either way
LEAD = math.radians(6)                    # the fixed lips reach this far forward, to close the gap at the exit
VTOL_DEG, PITCH_DEG, PINCH_DEG = 72, 30, 16                    # tip plate curl: VTOL, full vectoring, full throttle
VANE_DEG = 15
EXIT_Y, EXIT_Z = S(YH), ZC + RAISE - tail_drop(S(YH))
PIVOT = Vector((0, EXIT_Y, EXIT_Z - HH))
LOW_PIVOT = PIVOT + Vector((0, 0, 2*HH))                      # the bottom plates swing about the exit's top edge
bm = bmesh.new(); bm.from_mesh(body.data)                  # the body's aft wall ran across both nozzles: open it
for co, no in [((x, 0, 0), (1, 0, 0)) for s_ in (1, -1) for x in (s_*(NX - HW), s_*(NX + HW))] + [((0, 0, EXIT_Z + HH), (0, 0, 1))]:
    wall_ = [f for f in bm.faces if abs(f.calc_center_median().y - (EXIT_Y + .25)) < .03 and abs(f.normal.y) > .99]
    bmesh.ops.bisect_plane(bm, geom=wall_ + list({e for f in wall_ for e in f.edges}) + list({v for f in wall_ for v in f.verts}), plane_co=co, plane_no=no)
    bm.normal_update()
gone = [f for f in bm.faces if abs(f.calc_center_median().y - (EXIT_Y + .25)) < .03 and abs(f.normal.y) > .99
        and abs(abs(f.calc_center_median().x) - NX) < HW and f.calc_center_median().z < EXIT_Z + HH]
bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY"); bm.to_mesh(body.data); bm.free()
def arc(x, r, a, side=1):                                  # side 1: top plates, -1: bottom plates
    p = PIVOT if side > 0 else LOW_PIVOT
    return (x, EXIT_Y - r*math.sin(a), p.z + side*r*math.cos(a))
def parts_mesh(name, parts):                               # parts: (vertices, faces, material), joined into one object
    v, f, mats, idx = [], [], [], []
    for pv, pf, m in parts:
        if m not in mats: mats.append(m)
        f += [tuple(i + len(v) for i in q) for q in pf]; idx += [mats.index(m)]*len(pf); v += pv
    o = mesh(name, v, f, mats[0])
    for m in mats[1:]: o.data.materials.append(m)
    for p, i in zip(o.data.polygons, idx): p.material_index = i; p.use_smooth = False
    return o
def shell(a, b, m):                                        # two matching grids of points closed into a solid
    R, C = len(a), len(a[0]); v = [p for g in (a, b) for row in g for p in row]; at = lambda g, i, j: g*R*C + i*C + j
    f = [(at(g,i,j), at(g,i,j+1), at(g,i+1,j+1), at(g,i+1,j)) for g in (0, 1) for i in range(R-1) for j in range(C-1)]
    rim = [(0, j) for j in range(C)] + [(i, C-1) for i in range(1, R)] + [(R-1, j) for j in range(C-2, -1, -1)] + [(i, 0) for i in range(R-2, 0, -1)]
    f += [(at(0,*p), at(0,*q), at(1,*q), at(1,*p)) for p, q in zip(rim, rim[1:] + rim[:1])]
    return (v, f, m)
def tooth(j): return 1 - abs((j % 6)/3 - 1)
def plate(name, x, k, side):
    w, r = HW + .042 + .013*k, 2*HH + .046 + .014*k
    m, start = CMC[k % 2], -LEAD if k == 0 else 0.0
    def skin(rad): return [[arc(x - w + 2*w*j/24, rad, start + (ARC - TEETH*tooth(j) - start)*i/8, side) for j in range(25)] for i in range(9)]
    def cheek(xx, deep): return [[arc(xx, rr, (ARC - TEETH)*i/8, side) for rr in (r - deep, r)] for i in range(9)]
    deep = .12 if side > 0 else .08
    out = [shell(skin(r + .012), skin(r), m)]
    for e in (-1, 1): out.append(shell(cheek(x + e*w, deep), cheek(x + e*(w - .010), deep), m))
    return parts_mesh(name, out)
VANE_Y = EXIT_Y + .15
def vane_(name, x):                                        # double wedge: sharp front and back
    section = [(VANE_Y - .12, 0), (VANE_Y, .016), (VANE_Y + .12, 0), (VANE_Y, -.016)]
    v = [(xx, y, EXIT_Z + z) for xx in (x - HW + .006, x + HW - .006) for y, z in section]
    f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4)]
    return parts_mesh(name, [(v, f, STEEL)])
hoods, keels, tvanes = [], [], []
for s_ in (1, -1):
    hoods.append([plate(f"hood{s_}_{k}", s_*NX, k, 1) for k in range(4)])      # plate 0 is the fixed lip
    keels.append([plate(f"keel{s_}_{k}", s_*NX, k, -1) for k in range(3)])
    tvanes.append(vane_(f"tvane{s_}", s_*NX))
nozzles = [o for parts in hoods + keels for o in parts] + tvanes
# the deck's shelves reach up past the seats: tuck them under, easing in ahead of the fins
for o in (body, scene.collection.objects["body_deck"]):
    for v in o.data.vertices:
        x, y, z = v.co
        over = (abs(x) - 1.38)*ALONG[0] + (z - .12)*ALONG[1] - (SEAT_U - .02)
        if abs(x) > .98 and y < -4.9 and over > 0:
            f = min(1.0, (-4.9 - y)/.5)
            v.co.x -= math.copysign(f*over*ALONG[0], x); v.co.z -= f*over*ALONG[1]
    o.data.update()

# one clean panel under the tail, from just behind the rear bay to the bottom lips, in place of the squeezed body skin:
# its front edge is the body's own cross-section, its aft edge a straight line under the exits
PANEL_Y, PANEL_TOP = -6.46, EXIT_Z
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
aft = [Vector((max(-.99, min(.99, q.x)), EXIT_Y + .012, EXIT_Z - .19)) for q in front]
rows = [[tuple(a.lerp(b, i/6)) for a, b in zip(front, aft)] for i in range(7)]
belly_aft = mesh("belly_aft", [q for row in rows for q in row],
                 [(i*len(front)+j, i*len(front)+j+1, (i+1)*len(front)+j+1, (i+1)*len(front)+j) for i in range(6) for j in range(len(front)-1)], SKIN)
for q in belly_aft.data.polygons: q.use_smooth = False
under = BVHTree.FromPolygons([v.co for v in belly_aft.data.vertices], [list(q.vertices) for q in belly_aft.data.polygons])
for o in scene.collection.objects:                         # the engine casings stay inside it
    if o.type == "MESH" and o.name.startswith("nacelle"):
        for v in o.data.vertices:
            hit = under.ray_cast(Vector((v.co.x, v.co.y, -3)), Vector((0, 0, 1)))[0]
            if hit and v.co.z < hit.z + .012: v.co.z = hit.z + .012

# openings cut from the body skin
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
for bay_name, ya, yb in (("front", -2.40, 1.444), ("rear", -6.25, -2.50)):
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
ya, yb, zl, zm, zh = -2.4, 1.3, -0.70, -0.52, -0.34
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
    for tag, lo, hi, hz, turn in (("up", zm, zh, zh, -95), ("low", zl, zm, zl, 95)):
        (pa, fa), (pb, fb) = side_tooth(ya, -1, lo, hi), side_tooth(yb, 1, lo, hi)
        d = cut([((0, 0, lo), (0, 0, 1)), ((0, 0, hi), (0, 0, 1))] + pa + pb,
                lambda c: lo < c.z < hi and fa(c.z) < c.y < fb(c.z) and c.x*s_ > 1.3, f"bay_door_side_{tag}{s_}", cheek)
        walls(f"fan_duct_bay_side_{tag}{s_}", d, lambda p: Vector((s_*1.18, p.y, p.z)),
              lambda a, b: abs(a.z - zm) < 1e-3 and abs(b.z - zm) < 1e-3)
        add_door(d, 2, hz, s_*turn, (lo+hi)/2, hi-lo)
    missiles += missile(f"missile_side{s_}", s_*1.30, -0.55, -0.52, "irm_s2")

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
for skin_part in (body, scene.collection.objects["cheek1"]):
    cut(planes, lambda c: c.z > -.05 and in_gun(c), None, skin_part)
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
        for p in o.data.polygons: p.use_smooth = o.name.startswith("body") and p.center.y < -3.0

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
    for upper, lower, vane, down in zip(hoods, keels, tvanes, tv):
        v = max(-1.0, min(1.0, down/TV_DEG))
        squeeze = PINCH_DEG*pinch
        top = VTOL_DEG*h + (1 - h)*min(40, PITCH_DEG*max(0, v) + squeeze)
        bottom = (1 - h)*min(40, PITCH_DEG*max(0, -v) + squeeze)
        for k, o in enumerate(upper): o.matrix_world = about(PIVOT, Vector((1, 0, 0)), top*k/3)
        for k, o in enumerate(lower): o.matrix_world = about(LOW_PIVOT, Vector((1, 0, 0)), -bottom*k/2)
        vane.matrix_world = about((0, VANE_Y, EXIT_Z), Vector((1, 0, 0)), VANE_DEG*(v*(1 - h) + h))
    top_door.matrix_world = about(hinge_top, Vector((1, 0, 0)), 60*h)
    door_L.matrix_world = about(hinge_L, Vector((0, 1, 0)), 70*h)
    door_R.matrix_world = about(hinge_R, Vector((0, 1, 0)), -70*h)
pose(0)
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "out", "vagabond.blend"))

static = {o.name: tree(o) for o in scene.collection.objects if o.type == "MESH" and o.name not in core
          and not o.name.startswith(("fan_door", "fan_duct", "fan_vane", "hood", "lip", "keel", "tvane", "bay_door", "missile", "store", "well_door"))}
static_names = set(static)
moving = nozzles + [top_door, door_L, door_R]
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
    for upper, lower, vane in zip(hoods, keels, tvanes):
        parts = upper + lower + [vane]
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
for pair in [("hood1_0", "body_deck"), ("hood-1_0", "body_deck"), ("keel1_0", "belly_aft"), ("keel-1_0", "belly_aft")]:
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
