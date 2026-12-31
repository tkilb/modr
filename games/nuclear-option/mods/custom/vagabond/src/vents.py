# The hover vents (owner, 2026-12-26/27; wires in tools/rear_mockup2.py): one long vent under each engine, a ramp in the engine's duct that
# blocks the nozzle and feeds the vent, and a roll vent under each wing. Run from build.py once the belly doors are cut.
VENT_X, VENT_AFT, VENT_FORE = (.18, .353, .527, .70, .97), (1.35/3.90, -7.95), (-2.90/3.70, VENT_Y)      # belly vent: its sides and the lines between its
VENT_T = .011                                                             # thin enough that two doors' backs do not meet where the belly bends
VX0, VXM, VX1 = VENT_X[0], VENT_X[2], VENT_X[4]                              # doors, one on the belly's lower corner; each end: how it slopes away from its point (parallel to the wing's
# trailing and leading edge, src/wing.py) and the point's y
def vent_end(x, e): return e[1] + e[0]*abs(abs(x) - VXM)
DUCT_X, DUCT_FWD = (NX - HW, NX + HW), -6.38                                 # the duct inside: sides, front end
DUCT_TOP, DUCT_LOW = EXIT_Z + HH + .01, EXIT_Z - HH - .01
RAMP_FORE, RAMP_AFT = -6.72, -7.80                                         # the opening in the duct's floor, which the ramp closes in flight
RAMP_DEG = math.degrees(math.asin((DUCT_TOP - DUCT_LOW - .03)/(RAMP_FORE - RAMP_AFT - .01)))
def slab(name, quad, way, m, t=.010):                                    # a closed thin plate, so the game draws it from both sides
    q = [Vector(p) for p in quad]; w = Vector(way)*t
    return mesh(name, [tuple(p) for p in q] + [tuple(p + w) for p in q], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4)], m)
for s_ in (1, -1):                                                       # the old casing and liner make way for the duct
    for n in ("liner", "fan_duct_throat"): bpy.data.objects.remove(scene.collection.objects[f"{n}{s_}"])
    o = scene.collection.objects[f"nacelle{s_}"]; bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, DUCT_FWD + .03, 0), plane_no=(0, 1, 0), clear_inner=True)
    bm.to_mesh(o.data); bm.free()
vent_doors, vent_vanes, ramps = [], [], []
# the doors are straight across and follow the belly along their length (owner, 2026-12-27): press the skin they are cut from flat, strip by strip
_belly = tree(body)
def under_(x, y): return _belly.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0].z
bm = bmesh.new(); bm.from_mesh(body.data)
def _near(c): return VX0 - .05 < abs(c.x) < VX1 + .05 and VENT_AFT[1] - .1 < c.y < VENT_FORE[1] + .12 and c.z < -.45
for x in [s_*x for x in VENT_X for s_ in (1, -1)]:
    fs = [f for f in bm.faces if _near(f.calc_center_median())]
    bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=(x, 0, 0), plane_no=(1, 0, 0))
_moved = 0
for v in bm.verts:
    x, y = abs(v.co.x), v.co.y
    if not _near(v.co) or not VX0 < x < VX1 or abs(under_(v.co.x, y) - v.co.z) > .003: continue
    xa, xb = next((a, b) for a, b in zip(VENT_X, VENT_X[1:]) if a <= x <= b); g = math.copysign(1, v.co.x)
    out_ = max(vent_end(x, VENT_AFT) - y, y - vent_end(x, VENT_FORE), 0); za, zb = under_(g*xa, y), under_(g*xb, y)
    dz = (za + (zb - za)*(x - xa)/(xb - xa) - v.co.z)*(1 - ease(out_/.08)); v.co.z += dz; _moved = max(_moved, abs(dz))
bm.to_mesh(body.data); bm.free(); print("MESH belly pressed straight across under the vent doors, by at most %.3f m" % _moved)
_belly = tree(body)                                                      # the skin before the openings are cut
def under_(x, y): return _belly.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0].z
for s_ in (1, -1):
    a, b = (s_*x for x in DUCT_X); e = EXIT_Y + .012
    def flat_(name, y0, y1, z, up_): return slab(name, [(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], (0, 0, up_), TRIM)
    flat_(f"engine_duct_top{s_}", e, DUCT_FWD, DUCT_TOP, 1)
    flat_(f"engine_duct_fore{s_}", RAMP_FORE, DUCT_FWD, DUCT_LOW, -1)
    flat_(f"engine_duct_aft{s_}", e, RAMP_AFT - .006, DUCT_LOW, -1)       # clear of the ramp's hinge
    for k, x in enumerate((a, b)):
        slab(f"engine_duct_side{k}{s_}", [(x, e, DUCT_LOW), (x, DUCT_FWD, DUCT_LOW), (x, DUCT_FWD, DUCT_TOP), (x, e, DUCT_TOP)], (s_*(1 if k else -1), 0, 0), TRIM)
    slab(f"engine_duct_end{s_}", [(a, DUCT_FWD, DUCT_LOW), (b, DUCT_FWD, DUCT_LOW), (b, DUCT_FWD, DUCT_TOP), (a, DUCT_FWD, DUCT_TOP)], (0, 1, 0), INSIDE)
    # the ramp is the duct's floor over the vent, hinged along its back edge; three ribs show on it once it stands in the nozzle
    x0, x1 = sorted((a, b)); x0 += .006; x1 -= .006; far = RAMP_FORE - .01
    boxes = [(x0, x1, RAMP_AFT, far, DUCT_LOW - .012, DUCT_LOW)] + [(x - .012, x + .012, RAMP_AFT + .03, far - .12, DUCT_LOW, DUCT_LOW + .014) for x in (x0 + (x1 - x0)*i/4 for i in (1, 2, 3))]
    v, f = [], []
    for bx0, bx1, by0, by1, bz0, bz1 in boxes:
        i = len(v); v += [(x, y, z) for x in (bx0, bx1) for y, z in ((by0, bz0), (by1, bz0), (by1, bz1), (by0, bz1))]
        f += [tuple(i + j for j in q) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    ramps.append((mesh(f"vent_ramp{s_}", v, f, STEEL, sharp=20), Vector((0, RAMP_AFT, DUCT_LOW))))
    # vanes: bands that follow the skin across, flat in flight with the lower edge folded aft, upright in the hover
    for k in range(5):
        y = -6.80 - k*.17; room = (VENT_FORE[1] - y - .075)/-VENT_FORE[0]      # clear of the opening's slanted front end
        xa, xb = max(VX0 + .05, VXM - room), min(VX1 - .05, VXM + room); xs = [xa + i*(xb - xa)/10 for i in range(11)]
        pivot = Vector((0, y, max(max(under_(s_*x, y), under_(s_*x, y - .32)) for x in xs) + .05))
        rings = [[(s_*x, y + dy, under_(s_*x, y) + dz) for dy, dz in ((-.006, .048), (.006, .048), (.006, .155), (-.006, .155))] for x in xs]
        vent_vanes.append((grid(f"vent_vane{s_}_{k}", rings, STEEL), pivot))
    # four narrow doors, so they clear the ground nose up; two meet at the points, the others hang beside them (owner, 2026-12-27)
    for k, (xa, xb) in enumerate(zip(VENT_X, VENT_X[1:])):
        pts = [(s_*xa, vent_end(xa, VENT_AFT)), (s_*xb, vent_end(xb, VENT_AFT)), (s_*xb, vent_end(xb, VENT_FORE)), (s_*xa, vent_end(xa, VENT_FORE))]
        d = cut([((px, py, 0), Vector((qy - py, px - qx, 0)).normalized()) for (px, py), (qx, qy) in zip(pts, pts[1:] + pts[:1])],
                lambda c: c.z < -.45 and in_outline(c, pts), f"vent_door{s_}_{k}", dist=1e-5)
        def shaft(p): return Vector((s_*min(max(abs(p.x), DUCT_X[0]), DUCT_X[1]), min(max(p.y, RAMP_AFT), RAMP_FORE), DUCT_LOW - .016))
        walls(f"fan_duct_vent_wall{s_}_{k}", d, shaft, lambda p, q: any(abs(abs(p.x) - x) < 2e-3 and abs(abs(q.x) - x) < 2e-3 for x in VENT_X[1:-1]))
        x_ = xb if k > 1 else xa                                         # it hangs from its side away from the points
        rim_ = sorted((v.co.copy() for v in d.data.vertices if abs(abs(v.co.x) - x_) < 1e-3), key=lambda p: p.y); p, q = rim_[0], rim_[-1]
        dz = .015 if k else .025; p.z -= dz; q.z -= dz                                         # offset hinge, so the opening edge clears the skin
        centre = sum((v.co for v in d.data.vertices), Vector())/len(d.data.vertices); way_ = (q - p).normalized()
        vent_doors.append((d, p, way_, (78, 88, 80, 70)[k]*min((1, -1), key=lambda g: (about(p, way_, g*30) @ centre).z), (.02, .06, 0, .02)[k]))
    # the two middle doors hang from thin strips along the opening, which also close the line of sight through the gap
    for k, x, lean in ((1, VENT_X[1], -.018), (2, VENT_X[3], .018)):
        y0, y1 = vent_end(x, VENT_AFT) + .03, vent_end(x, VENT_FORE) - .03
        up_by = lambda y, dx: math.hypot(1, (under_(s_*(x + dx), y) - under_(s_*x, y))/dx) if dx else 1      # measured square to a sloping door
        rows_ = [[(s_*(x + dx), y0 + (y1 - y0)*i/40, under_(s_*(x + dx), y0 + (y1 - y0)*i/40) + dz*up_by(y0 + (y1 - y0)*i/40, lean)) for dx, dz in ((0, .023), (lean, .023), (lean, .031), (0, .031))] for i in range(41)]
        grid(f"fan_duct_vent_beam{s_}_{k}", rows_, STEEL)

# heat tiles on the inside of the doors and under the ramp (owner, 2026-12-27): low blocks with pointed ends, in three plain metals that go
# from dark bronze to heat-blued steel where the blast is strongest, on a dark liner inside a bare steel rim
BRONZE, WARM, BLUED = mat("tile bronze", (.13, .085, .055), .9, .42), mat("tile warm", (.25, .155, .085), .95, .38), mat("tile blued", (.13, .185, .27), .95, .34)
def tiled(o, x0, x1, ends, at, n, hot, sides=.019, tips=.025, high=.0045, tooth=.035):     # at(x, y, up): a point that far off the surface; hot(i): a metal
    v, f, mats = [], [], []; m = (x0 + x1)/2; a, b = x0 + sides, x1 - sides
    def edge_(i, x):
        lo, hi = ends(x)[0] + tips, ends(x)[1] - tips
        if i in (0, n): return hi if i else lo
        lo, hi = ends(m)[0] + tips, ends(m)[1] - tips; return lo + (hi - lo)*i/n + tooth*(.5 - 2*abs(x - m)/(b - a))
    def put(rows, metal, caps):
        i = len(v); k = len(rows[0]); v.extend(tuple(p) for r in rows for p in r); f_ = [(i + r*k + c, i + r*k + (c+1) % k, i + (r+1)*k + (c+1) % k, i + (r+1)*k + c) for r in range(len(rows) - 1) for c in range(k)]
        if caps: f_ += [tuple(i + c for c in range(k)), tuple(i + (len(rows) - 1)*k + c for c in range(k))]
        f.extend(f_); mats.extend([metal]*len(f_))
    g = .005; rows = []                                                  # the liner shows as thin dark lines between the tiles
    for j in range(17):
        r = []
        for x, up_ in ((a - g, .0002), (b + g, .0002), (b + g, .0014), (a - g, .0014)): lo, hi = ends(x)[0] + tips - g, ends(x)[1] - tips + g; r.append(at(x, lo + (hi - lo)*j/16, up_))
        rows.append(r)
    put(rows, INSIDE, True)
    for i in range(n):
        ring = [(x, edge_(i, x) + (.0035 if i else 0)) for x in (a, m, b)] + [(x, edge_(i + 1, x) - (.0035 if i < n - 1 else 0)) for x in (b, m, a)]
        cx, cy = sum(p[0] for p in ring)/6, sum(p[1] for p in ring)/6; s = 1 - .005/max(math.hypot(x - cx, y - cy) for x, y in ring)
        put([[at(x, y, .0010) for x, y in ring], [at(cx + (x - cx)*s, cy + (y - cy)*s, high) for x, y in ring]], hot(i), True)
    bm = bmesh.new(); bm.from_mesh(o.data); q = [bm.verts.new(p) for p in v]; slot = {}
    for metal in mats:
        if metal not in slot:
            names = [m_.name for m_ in o.data.materials]
            if metal.name not in names: o.data.materials.append(metal); names.append(metal.name)
            slot[metal] = names.index(metal.name)
    new = []
    for face, metal in zip(f, mats):
        g_ = bm.faces.new([q[i] for i in face]); g_.material_index = slot[metal]; g_.smooth = False; new.append(g_)
    bmesh.ops.recalc_face_normals(bm, faces=new); bm.to_mesh(o.data); bm.free()
def line_vents(T):                                                       # once the doors have their thickness
    for o, *_ in vent_doors:
        s_, k = (int(p) for p in o.name[9:].split("_")); xa, xb = VENT_X[k], VENT_X[k + 1]
        STEEL_ = len(o.data.materials); o.data.materials.append(STEEL)
        for p in o.data.polygons:                                        # bare steel inside; the sides stay dark, so the shut gaps do too
            if p.material_index and p.normal.z > .3: p.material_index = STEEL_
        def at(x, y, up_):
            za, zb = under_(s_*(xa + 1e-3), y), under_(s_*(xb - 1e-3), y); b = (zb - za)/(xb - xa - 2e-3); n = Vector((-s_*b, 0, 1)).normalized()
            return Vector((s_*x, y, za + b*(x - xa - 1e-3))) + n*(T + up_)
        inner_ = k in (1, 2)
        tiled(o, xa, xb, lambda x: (vent_end(x, VENT_AFT), vent_end(x, VENT_FORE)), at, 6, lambda i: BLUED if inner_ and i in (2, 3) else WARM if inner_ or i in (2, 3) else BRONZE)
    for o, _ in ramps:
        s_ = int(o.name[9:]); w = (DUCT_X[1] - DUCT_X[0] - .012)/3
        for c in range(3):
            x0 = DUCT_X[0] + .006 + w*c
            tiled(o, x0, x0 + w, lambda x: (RAMP_AFT, RAMP_FORE - .01), lambda x, y, up_: Vector((s_*x, y, DUCT_LOW - .012 - up_)), 5,
                  lambda i: BLUED if c == 1 and i in (1, 2, 3) else WARM if i in (1, 2, 3) else BRONZE, sides=.008, high=.0032)

# plates that slide out of each paddle as it shuts and fill the corners beside its tapered tip; in flight they lie inside it
tip_plates = []                                                          # plate, its paddle, the way it slides in, metres
for s_, parts in zip((1, -1), zip(hoods, keels)):
    for sg, (o,) in zip((1, -1), parts):
        ps = [v.co for v in o.data.vertices]; tip = min(p.y for p in ps); xs = [abs(p.x) for p in ps]; face = tree(o)
        t0, t1 = (g(abs(p.x) for p in ps if p.y < tip + .02) for g in (min, max)); ty = min(p.y for p in ps if abs(p.x) < min(xs) + .02 or abs(p.x) > max(xs) - .02)
        def z_(y): return face.ray_cast(Vector((s_*(t0 + t1)/2, max(y, tip + .004), EXIT_Z)), Vector((0, 0, sg)))[0].z + sg*.004
        for k, (xe, xt) in enumerate(((min(xs), t0), (max(xs), t1))):
            a, b = abs(tip - ty), abs(xt - xe); way_ = Vector((s_*a*(1 if xt > xe else -1), b, 0)).normalized()
            tri = [Vector((s_*x, y, z_(y) + sg*.005*k)) for x, y in ((xe, ty), (xt, tip + .004), (xe, tip + .004))]
            tip_plates.append((mesh(f"lip_plate{s_}_{sg}_{k}", [tuple(p) for p in tri] + [tuple(p + Vector((0, 0, sg*.004))) for p in tri],
                                    [(0, 1, 2), (5, 4, 3)] + [(i, i + 3, (i+1) % 3 + 3, (i+1) % 3) for i in range(3)], CMC), o, way_*(a*b/math.hypot(a, b) + .01)))

# the cuts leave hair-thin faces beside the opening, which shade as dark nicks: melt them into their neighbours
bm = bmesh.new(); bm.from_mesh(body.data)
def by_vent(p): return VX0 - .04 < abs(p.x) < VX1 + .05 and Y_END - 1e-3 < p.y < VENT_FORE[1] + .1 and p.z < -.45      # right to the skin's end: short of it half-joined slivers stayed (owner, 2026-12-30)
open_ = sum(e.is_boundary for e in bm.edges)
bmesh.ops.dissolve_degenerate(bm, dist=.0012, edges=[e for e in bm.edges if all(by_vent(v.co) for v in e.verts)])
bm.normal_update()                                                       # and join what the lines along the doors split beyond the opening
def beyond(p): return p.y > vent_end(p.x, VENT_FORE) - 1e-3 or p.y < vent_end(p.x, VENT_AFT) + 1e-3
bmesh.ops.dissolve_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and all(by_vent(v.co) and beyond(v.co) and min(abs(abs(v.co.x) - x) for x in VENT_X) < .004 for v in e.verts)
                                    and abs((e.verts[0].co - e.verts[1].co).normalized().y) > .9 and e.calc_face_angle(9) < math.radians(1)], use_verts=False)
bmesh.ops.dissolve_verts(bm, verts=[v for v in bm.verts if by_vent(v.co) and len(v.link_edges) == 2 and (v.link_edges[0].other_vert(v).co - v.co).angle(v.co - v.link_edges[1].other_vert(v).co, 9) < .02])     # not the opening's corners
bm.normal_update(); fs = [f for f in bm.faces if by_vent(f.calc_center_median())]
bmesh.ops.reverse_faces(bm, faces=[f for f in fs if f.normal.z > .2])
for e in bm.edges:                                       # melting the hair-thin faces took the hard edge off the belly's line in places: smudges beside the vents (owner, 2026-12-30)
    if len(e.link_faces) == 2 and all(p.y < VENT_FORE[1] + .3 and p.z < -.45 and abs(abs(p.x) - edge_x(p.y)) < 2e-3 for p in (v.co for v in e.verts)) and all(f.normal.z < -.3 for f in e.link_faces):
        if e.calc_face_angle(0) > math.radians(4): e.smooth = False
print("MESH vent openings: open edges", open_, "before cleaning,", sum(e.is_boundary for e in bm.edges), "after, upside-down faces", sum(f.normal.z > .2 for f in fs))
bm.to_mesh(body.data); bm.free()

# the roll vents: five slats cut from the wing's underside between the weapons, swept with its leading edge, each turning on its middle
ROLL_X, ROLL_Y, SLAT, SLATS, SLAT_SWEEP, SLAT_DEG, ROLL_DEEP = (3.45, 4.0), -2.0, .15, 5, .8, 65, .092
roll_slats = []                                                          # slat, pivot, axis, turn, side
def slat_y(x, k): return ROLL_Y - SLAT_SWEEP*(abs(x) - ROLL_X[0]) - SLAT*k
for w in wings:
    s_ = 1 if sum(v.co.x for v in w.data.vertices) > 0 else -1; t_ = tree(w)
    def low_(x, y): return t_.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0]
    def mid_(c): u, d = t_.ray_cast(Vector((c.x, c.y, 3)), Vector((0, 0, -1)))[0], low_(c.x, c.y); return (u.z + d.z)/2 if u and d else 9
    corner = lambda x, k, dz=0.0: Vector((s_*x, slat_y(x, k), low_(s_*x, slat_y(x, k)).z + dz))
    no = Vector((s_*SLAT_SWEEP, 1, 0)).normalized()
    for k in range(SLATS):
        d = cut([((s_*x, 0, 0), (1, 0, 0)) for x in ROLL_X] + [((s_*ROLL_X[0], ROLL_Y - SLAT*j, 0), no) for j in (k, k + 1)],
                lambda c: ROLL_X[0] < abs(c.x) < ROLL_X[1] and slat_y(c.x, k + 1) < c.y < slat_y(c.x, k) and c.z < mid_(c), f"roll_slat{s_}_{k}", w)
        a, b = ((corner(x, k) + corner(x, k + 1))/2 for x in ROLL_X)
        roll_slats.append((d, a, (b - a).normalized(), s_*SLAT_DEG, s_))
    # a shallow dark box behind them, a little wider than the opening so the turning corners clear its sides
    m_ = .04; ring = [(ROLL_X[0] - m_, -.10), (ROLL_X[1] + m_, -.10), (ROLL_X[1] + m_, SLATS + .10), (ROLL_X[0] - m_, SLATS + .10)]
    foot, roof_ = [corner(x, k, .006) for x, k in ring], [corner(x, k, ROLL_DEEP) for x, k in ring]
    mesh(f"fan_duct_roll_box{s_}", [tuple(p) for p in foot + roof_], [(4, 5, 6, 7)] + [(i, (i+1) % 4, (i+1) % 4 + 4, i + 4) for i in range(4)], INSIDE)
    skin_top = min(t_.ray_cast(Vector((p.x, p.y, 3)), Vector((0, 0, -1)))[0].z - p.z for p in roof_)
    print("MESH roll vent box to the wing's upper skin %.3f m" % skin_top)

def stage(h, a, b): return ease((h - a)/(b - a))                          # when each part moves on the way to the hover
def vents_pose(h, roll=0):                                               # roll: 1 is full stick right, so the left wing is lifted
    doors, block, plates = stage(h, 0, .4), stage(h, .35, .7), stage(h, .75, 1)
    for d, a, axis, turn, late in vent_doors: d.matrix_world = about(a, axis, turn*stage(h, late, .34 + late))
    for o, paddle_, way_ in tip_plates: o.matrix_world = paddle_.matrix_world @ Matrix.Translation(way_*(1 - plates))
    for o, pivot in vent_vanes: o.matrix_world = about(pivot, Vector((1, 0, 0)), -84*(1 - doors))
    for o, pivot in ramps: o.matrix_world = about(pivot, Vector((1, 0, 0)), RAMP_DEG*block)
    for o, pivot, axis, turn, s_ in roll_slats: o.matrix_world = about(pivot, axis, turn*block*min(1, max(0, .5 - .5*roll*s_)))
vent_parts = [d for d, *_ in vent_doors] + [o for o, _ in vent_vanes + ramps] + [o for o, *_ in roll_slats]
