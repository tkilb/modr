# Main wheel wells and doors (side-fold gear, part 1; approved in tools/gear_side_mockup.py). Two flaps a side, no fixed plate: the side door on
# the belly's side, between its two creases (hinged on the lower one, open while the gear is down), and the wing door outboard of it (hinged on
# its outer edge, open only while the leg moves). They meet on the upper crease. Everything is given for the right side and mirrored.
MAIN_Y, MAIN_HALF, WING_HX = -3.6, .41, 2.335               # middle and half length of both doorways; x of the wing door's hinge
WING_OPEN, SIDE_OPEN = 100, 155
CAVITY = (.66, WING_HX + .012, MAIN_Y - .425, MAIN_Y + .425, .16)     # x0, x1, y0, y1, highest roof
_whole = [tree(body), tree(wings[0])]                        # the skin before it is cut
def crease(y, u0, u1):                                       # the sharpest bend of the outer skin at station y, for x + z between u0 and u1
    d = Vector((-1, 0, 1)).normalized(); H, W = .004, 15; P = []       # seen along d, the belly's side and the wing's underside both show once
    for i in range(round((u1 - u0)/H) + 2*W + 1):
        o = Vector((u0 + (i - W)*H + 1.5, y, -1.5)); hs = [h for t in _whole for h in [t.ray_cast(o, d)[0]] if h and h.z < -.15]
        P.append(min(hs, key=lambda h: h.z) if hs else None)
    turn = lambda i: (P[i] - P[i-W]).angle(P[i+W] - P[i])
    best = max((i for i in range(W, len(P) - W) if P[i-W] and P[i] and P[i+W]), key=turn); return P[best], math.degrees(turn(best))
_ends = (MAIN_Y - MAIN_HALF, MAIN_Y + MAIN_HALF)
_lo, _up = [crease(y, .0, .5) for y in _ends], [crease(y, .5, 1.1) for y in _ends]
print("GEAR main doors' creases:", "; ".join(f"{n} " + ", ".join("(%.3f, %.2f, %.3f) %.0f deg" % (*p, a) for p, a in c) for n, c in (("lower", _lo), ("upper", _up))))
LOWER, UPPER = [p for p, _ in _lo], [p for p, _ in _up]
def half_plane(p, q, side): n = Vector((q.y - p.y, p.x - q.x, 0)).normalized()*side; return n, n.dot(p)      # inside where n.c < k
_n, _k = half_plane(*UPPER, 1); _trim = Vector((.5, 1, 0)).normalized()     # the wing door's two outer corners are cut off
SIDE_SLANT = .18                                              # how much longer the side door is at each end along its hinge than at its seam
def end_plane(i, g):                                         # an end of the side door: MAIN_HALF at the seam, SIDE_SLANT more at the hinge
    p, q = Vector((UPPER[i].x, MAIN_Y + g*MAIN_HALF, 0)), Vector((LOWER[i].x, MAIN_Y + g*(MAIN_HALF + SIDE_SLANT), 0))
    n = Vector((q.y - p.y, p.x - q.x, 0)).normalized(); n *= 1 if n.y*g > 0 else -1; return n, n.dot(p)
SIDE_PLAN = [half_plane(*LOWER, -1), (_n, _k), end_plane(0, -1), end_plane(1, 1)]
WING_PLAN = [(-_n, -_k), (Vector((1, 0, 0)), WING_HX), (-Vector((0, 1, 0)), -_ends[0]), (Vector((0, 1, 0)), _ends[1])] + [
    (n, n.dot(Vector((WING_HX, MAIN_Y + g*MAIN_HALF*.55, 0)))) for g in (1, -1) for n in [Vector((_trim.x, g*_trim.y, 0))]]
def on_main_seam(p): return abs(_n.dot(Vector((abs(p.x), p.y, 0))) - _k) < 1e-3
SEAM_AT = {}                                                 # the seam between the two doors: (point, way down the side, way out along the wing)
main_doors = []                                              # (door, hinge, angle fully open, "wing" or "side")
for s_, wing_ in ((1, wings[0]), (-1, wings[1])):
    whole = [tree(body), tree(wing_)]
    def skin_z(x, y, up_):
        hs = [t.ray_cast(Vector((x, y, -3*up_)), Vector((0, 0, up_)))[0] for t in whole]; hs = [h.z for h in hs if h]
        return (min(hs) if up_ > 0 else max(hs)) if hs else None
    JOINT = min(abs(v.co.x) for v in wing_.data.vertices)
    for name, plan, xs_ in (("_side", SIDE_PLAN, [p.x for p in LOWER + UPPER]), ("", WING_PLAN, [p.x for p in UPPER] + [WING_HX])):
        planes = [((s_*n.x*k, n.y*k, 0), (s_*n.x, n.y, 0)) for n, k in plan]
        inside = lambda c: c.x*s_ > 0 and c.z < -.14 and all(n.x*abs(c.x) + n.y*c.y < k for n, k in plan)
        n_ = f"well_door{name}{s_}"; near = (*sorted((s_*min(xs_), s_*max(xs_))), _ends[0] - SIDE_SLANT, _ends[1] + SIDE_SLANT)
        d = cut(planes, inside, n_, near=near)
        if name == "":                                       # the wing door runs on over the wing's root: one door from both skins
            w_ = cut(planes, lambda c: inside(c) and abs(c.x) > JOINT + 1e-4, n_ + "_wing", wing_, near=near)
            bm = bmesh.new(); bm.from_mesh(d.data); bm.from_mesh(w_.data)
            on_joint = [v for v in bm.verts if abs(abs(v.co.x) - JOINT) < 1e-3]
            for v in on_joint:                               # one skin may lack a point the other has on the joint: split its edge there
                for e in list(bm.edges):
                    a, b = e.verts
                    if len(e.link_faces) != 1 or v in e.verts or not all(abs(abs(q.co.x) - JOINT) < 1e-3 for q in e.verts): continue
                    d_ = b.co - a.co; u = (v.co - a.co).dot(d_)/max(d_.length_squared, 1e-12)
                    if 1e-3 < u*d_.length < d_.length - 1e-3 and (a.co + d_*u - v.co).length < 1e-3:
                        bmesh.utils.edge_split(e, a, u); print("MESH point added on the joint of", n_, "at y %.3f" % v.co.y)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3)
            bm.to_mesh(d.data); bm.free(); bpy.data.objects.remove(w_)
            for o in (body, wing_):                          # and the caps that close both skins at the joint, across the well
                cut([((0, y, 0), (0, 1, 0)) for y in CAVITY[2:4]], lambda c: c.x*s_ > 0 and abs(abs(c.x) - JOINT) < 1e-4 and CAVITY[2] < c.y < CAVITY[3], None, o,
                    near=(*sorted((s_*(JOINT - .001), s_*(JOINT + .001))), *CAVITY[2:4]))
        if name == "_side":
            q = sorted((v.co.copy() for v in d.data.vertices if on_main_seam(v.co)), key=lambda p: p.y); SEAM_AT[d.name] = []
            for i in range(21):
                y = _ends[0] + .031 + (2*MAIN_HALF - .062)*i/20; j = next(j for j in range(1, len(q)) if q[j].y >= y and q[j].y > q[j-1].y); c = q[j-1].lerp(q[j], (y - q[j-1].y)/(q[j].y - q[j-1].y))
                way_ = [(Vector((c.x + s_*e, y, skin_z(c.x + s_*e, y, 1))) - c).normalized() for e in (-.03, .05)]; SEAM_AT[d.name].append((c, *way_))
            # pins 6 mm below the skin, square to the door
            pin, ax = LOWER[0].copy(), (LOWER[1] - LOWER[0]).normalized(); a = UPPER[0] - LOWER[0]
            pin -= Vector((-a.z, 0, a.x)).normalized()*.006
            pin.x *= s_; TILT[d.name] = Vector((s_*ax.x, ax.y, ax.z)); main_doors.append((d, pin, s_*SIDE_OPEN, "side"))
        else:
            e_ = [v.co for v in d.data.vertices if abs(abs(v.co.x) - WING_HX) < 1e-3]; TILT[d.name] = Vector((0, 1, 0))
            main_doors.append((d, Vector((s_*WING_HX, MAIN_Y, min(p.z for p in e_) - .004)), -s_*WING_OPEN, "wing"))
    # the well itself: a dark lip round the opening is the doors' seal; behind it a closed box, roof just under the top skin
    X0, X1, YA, YB, TOP = CAVITY
    xl, xu = max(p.x for p in LOWER), min(p.x for p in UPPER)              # the well flares with the side door only: the wing door's ends stay close
    half = lambda x, i: (YB - YA)/2 + SIDE_SLANT*max(0.0, min(1.0, (UPPER[i].x - x)/(UPPER[i].x - LOWER[i].x)))
    wy = lambda x, y: MAIN_Y + (y - MAIN_Y)*half(x, int(y > MAIN_Y))/half(X1, 0)
    xs = sorted([X0 + (X1 - X0)*i/14 for i in range(15)] + [p.x for p in LOWER + UPPER]); ys = [YA + (YB - YA)*i/8 for i in range(9)]
    roof_z = lambda x, y: min(TOP, skin_z(s_*x, y, -1) - .015)
    floor_z = lambda x, y: max(skin_z(s_*(x + e), y, 1) for e in (-.006, 0, .006)) + .006      # the belly's side is steep
    n_ = len(ys); v = [(s_*x, wy(x, y), roof_z(x, wy(x, y))) for x in xs for y in ys]
    mesh(f"fan_duct_bay_wellroof{s_}", v, [(i*n_ + j, i*n_ + j + 1, (i+1)*n_ + j + 1, (i+1)*n_ + j) for i in range(len(xs) - 1) for j in range(8)], WELL)
    xf = [X0 + (X1 - X0)*i/500 for i in range(501)]          # fine along the end walls: the skin creases between the roof's stations
    ring_ = [(x, wy(x, YA)) for x in xf] + [(X1, y) for y in ys[1:]] + [(x, wy(x, YB)) for x in xf[-2::-1]] + [(X0, wy(X0, y)) for y in ys[-2:0:-1]]; m_ = len(ring_)
    lip_z = lambda x, y: min(roof_z(x, y) - .01, max(floor_z(max(X0 + .01, x + e), y) for e in (-.05, -.025, 0, .025, .05)) + .05)      # the first 5 cm are dark, as in the
    mesh(f"fan_duct_bay_welledge{s_}", [(s_*x, y, floor_z(x, y)) for x, y in ring_] + [(s_*x, y, lip_z(x, y)) for x, y in ring_],    # weapon bays, or light paint shows in the gap
         [(i, (i+1) % m_, m_ + (i+1) % m_, m_ + i) for i in range(m_)], INSIDE)
    mesh(f"fan_duct_bay_well{s_}", [(s_*x, y, lip_z(x, y)) for x, y in ring_] + [(s_*x, y, roof_z(x, y)) for x, y in ring_],
         [(i, (i+1) % m_, m_ + (i+1) % m_, m_ + i) for i in range(m_)], WELL)
def corner_strip(d, T):                                      # the doors meet in a sharp corner, so the strip behind their seam is folded. It rides on the
    seam_ = SEAM_AT[d.name.replace("door", "door_side")]     # wing door, shut while the gear is down, so that no lip hangs off the open side door: from
    s_ = 1 if seam_[0][0].x > 0 else -1; rows = []           # the wing door's back round the corner to 16 mm down the side door's back. The wing door shuts first, or the lip would be dragged
    # through the side door. It has a gap in the middle, where the door swings past the top of the leg's post
    for c, a, w in seam_:
        n, m = Vector((a.z, 0, -a.x)).normalized()*s_, Vector((-w.z, 0, w.x)).normalized()*s_      # inwards from the side, and from the wing
        q = [c + w*.014 + m*(T - .002), c + w*.002 + m*(T + .010), c - a*.006 + n*(T + .010), c + a*.016 + n*(T + .010)]
        rows.append((q, [p + k*.003 for p, k in zip(q, (m, m, n, n))]))
    bm = bmesh.new(); bm.from_mesh(d.data); new = []
    for k in range(3):
        v, f = strip({i: [q[k], q[k+1], r[k+1], r[k]] for i, (q, r) in enumerate(rows)}, [(i, i + 1) for i in range(len(rows) - 1) if abs((seam_[i][0].y + seam_[i+1][0].y)/2 - MAIN_Y) > .09])      # open where the
        p = [bm.verts.new(x) for x in v]; new += [bm.faces.new([p[i] for i in g]) for g in f]
    bmesh.ops.recalc_face_normals(bm, faces=new)
    for g in new: g.material_index = len(d.data.materials) - 1
    bm.to_mesh(d.data); bm.free()
def relieve_corners(d):                                      # the hinge-side corners are 6 mm shorter, or they catch the slanted frame as the door swings
    for v in d.data.vertices:
        u = (v.co.z - LOWER[0].z)/(UPPER[0].z - LOWER[0].z)  # 0 at the hinge's crease, 1 at the seam
        if u < .2 and abs(v.co.y - MAIN_Y) > MAIN_HALF + SIDE_SLANT*(1 - u) - .045: v.co.y -= math.copysign(.006, v.co.y - MAIN_Y)
def drop_spikes(o):                                          # the cuts leave spikes of no width on faces at the seams: they run out into the opening,
    bm = bmesh.new(); bm.from_mesh(o.data); n = 0            # show as dark slivers, and doors swing through them
    for f in list(bm.faces):
        if not (CAVITY[2] - .1 - SIDE_SLANT < f.calc_center_median().y < CAVITY[3] + .1 + SIDE_SLANT): continue
        vs = list(f.verts); was = len(vs); i = 0; same = lambda p, q: (p.co - q.co).length < 2e-4
        while i < len(vs) and len(vs) > 2:
            if same(vs[i], vs[i-1]): vs.pop(i); i = 0
            elif same(vs[i-1], vs[(i+1) % len(vs)]): vs.pop(i); i = 0
            else: i += 1
        if len(vs) == was: continue
        n += 1
        if len(vs) > 2: g = bm.faces.new(vs, f); g.smooth, g.material_index = f.smooth, f.material_index
        bm.faces.remove(f)
    bm.to_mesh(o.data); bm.free(); print("MESH spikes of no width removed from", o.name, n)
for o in (body, *wings): drop_spikes(o)
# the timeline, raising (q: 0 = down, 1 = up and shut); lowering runs it backwards. "doors shut" is the nose gear's
MAIN_SEQ = {"big opens": (0, .20), "strut shortens": (0, .20), "leg swings": (.20, .75), "side shuts": (.86, 1), "wing shuts": (.76, .87), "doors shut": (.77, 1)}
def main_step(q, k):
    a, b = MAIN_SEQ[k]; u = max(0.0, min(1.0, (q - a)/(b - a))); return u*u*(3 - 2*u)
def main_doors_pose(q):                                      # with the gear down the wing door is shut again and the side door stays open
    side, wing = 1 - main_step(q, "side shuts"), main_step(q, "big opens")*(1 - main_step(q, "wing shuts"))
    for d, hinge, turn, kind in main_doors: d.matrix_world = about(hinge, TILT[d.name], turn*(side if kind == "side" else wing))
