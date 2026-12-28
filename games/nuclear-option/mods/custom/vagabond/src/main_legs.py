# Main legs (side-fold gear, part 2; layout and motion approved in tools/gear_side_mockup.py). They fold straight out to the side, 90 degrees about
# MP. Built for the right side standing on the ground (strut at 0), mirrored for the left. Every group is one rigid object: main_leg (hinge, braced
# arm, post), main_strut (slides: piston, foot, axle, brake), main_wheel (the FS-12 Revoker's main at 87 %, slides too), main_link_up / _low (torque
# links), main_ram_cyl / _rod, main_ram_mount (fixed to the well's inner wall).
X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
MP = Vector((.84, -3.6, -.70)); ME = MP + X_*.48 - Z_*.36; MK = MP + Vector((.27, 0, -.03))     # hinge, top of the post, knee of the arm
MHUB = Vector((ME.x, -3.6, GROUND + .368)); MWHEEL = MHUB + X_*.213; MD = -Z_
DROOP, SHRINK = .12, .09                                     # the strut hangs this much longer in the air, and is drawn in this much to fold
RAM_A, RAM_B = Vector((.71, -3.6, .02)), MP + Vector((.17, 0, .125))      # the ram: under the well's roof, and on the arm
RUBBER = mat("tyre", (.03, .03, .032), 0, .75)
def solid_tube(a, b, r, n=20, bev=.008):                     # a closed round bar with chamfered ends
    d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); bev = min(bev, r*.4)
    rows = ((a, r - bev), (a + d*bev, r), (b - d*bev, r), (b, r - bev))
    v = [p + (u*math.cos(math.tau*i/n) + w*math.sin(math.tau*i/n))*q for p, q in rows for i in range(n)]
    return v, [(k*n + i, k*n + (i+1) % n, k*n + n + (i+1) % n, k*n + n + i) for k in range(3) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(3*n, 4*n))]
def bar(a, b, side, wa, wb, t):                              # a flat tapered link: half widths wa, wb along side, half thickness t
    d = (b - a).normalized(); n = d.cross(side).normalized()
    v = [p + side*w*i + n*t*j for p, w in ((a, wa), (b, wb)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i+1) % 4, 4 + (i+1) % 4, 4 + i) for i in range(4)]
def loft(rows):                                              # a closed solid through equal rings of points
    n, m = len(rows[0]), len(rows); return [p for r in rows for p in r], [(k*n + i, k*n + (i+1) % n, k*n + n + (i+1) % n, k*n + n + i) for k in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((m-1)*n, m*n))]
def turned(a, d, prof, n=24):                                # a turned part: (way along d from a, radius) pairs
    d = d.normalized(); u = d.orthogonal().normalized(); w = d.cross(u); return loft([[a + d*s + (u*math.cos(math.tau*i/n) + w*math.sin(math.tau*i/n))*r for i in range(n)] for s, r in prof])
def forged(st, c=.012, f=.017):                              # an I-beam. Stations: (middle, across, up, half width, half depth, how deep the sides are milled out)
    return loft([[p + a*x + u*y for x, y in ((c-w, -h), (w-c, -h), (w, c-h), (w, f-h), (w-m, f+m-h), (w-m, h-f-m), (w, h-f), (w, h-c), (w-c, h), (c-w, h), (-w, h-c), (-w, h-f), (m-w, h-f-m), (m-w, f+m-h), (-w, f-h), (-w, c-h))] for p, a, u, w, h, m in st])
MAIN_PARTS = ("leg", "strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod", "ram_mount")
def main_part(kind, lumps, m=METAL, fix=True):
    v, f = [], []
    for lv, lf in lumps: f += [[i + len(v) for i in g] for g in lf]; v += [Vector(p) for p in lv]
    for s, side in ((1, "R"), (-1, "L")):
        n = f"main_{kind}{s}"; o = core[n] = mesh(n, [(p.x*s, p.y, p.z) for p in v], f if s > 0 else [g[::-1] for g in f], m); MAIN[side].append(n); GEAR.append(n)
        if fix: bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
def main_swing(t): return about(MP, Y_, -90*t)
LK0, LK1, LN, LLEN = ME - Z_*.11 + Y_*.12, MHUB + Y_*.085, Y_, .335       # torque links ahead of the strut
def link_knee(k1):
    u = (k1 - LK0).normalized(); n = (LN - u*LN.dot(u)).normalized(); return (LK0 + k1)/2 + n*math.sqrt(max(0, LLEN**2 - ((k1 - LK0).length/2)**2))
LE = link_knee(LK1)
# the ram: its lengths over the swing decide the cylinder and rod
RAM_L = [(main_swing(t/60) @ RAM_B - RAM_A).length for t in range(61)]
RAM_CYL = min(RAM_L) - .05; RAM_ROD = max(RAM_L) - RAM_CYL + .03; RAM_U = (RAM_B - RAM_A).normalized()

# the arm: two forged limbs from the hinge's ends, bent at the knee, closing on the post; a middle beam carries the ram
def limb(i):
    p, k, e = MP + Y_*i*.33, MK + Y_*i*.10, ME + Y_*i*.03 + Z_*.02; t1, t2 = (k - p).normalized(), (e - k).normalized()
    up_ = lambda t: Vector((-t.z, 0, t.x)).normalized(); u1, u2 = up_(t1), up_(t2); um = (u1 + u2).normalized(); g = 1/um.dot(u1)
    st = [(p.lerp(k, s), t1.cross(u1).normalized(), u1, .042 + .004*s, .056 + .010*s, m) for s, m in ((0, 0), (.26, 0), (.33, .016), (.70, .016), (.77, 0))]
    st += [(k, (t1 + t2).cross(um).normalized(), um, .046, .066*g, 0)]
    return forged(st + [(k.lerp(e, s), t2.cross(u2).normalized(), u2, w, h, m) for s, w, h, m in ((.20, .046, .067, 0), (.27, .047, .067, .016), (.58, .048, .068, .016), (.65, .048, .068, 0), (1, .040, .060, 0))])
_t = (MK - MP).normalized(); _u = Vector((-_t.z, 0, _t.x)); _lug = MP + X_*.17
_leg = [limb(1), limb(-1), forged([(MP.lerp(MK, s), Y_, _u, .046, .050, m) for s, m in ((0, 0), (.32, 0), (.38, .014), (.84, .014), (.90, 0), (1, 0))]), solid_tube(MK - Y_*.12, MK + Y_*.12, .050)]
_leg += [turned(MP - Y_*.417, Y_, [(0, .042), (.006, .048), (.040, .048), (.040, .076), (.046, .082), (.066, .082), (.068, .076), (.120, .076), (.122, .082), (.140, .082), (.146, .076), (.146, .062),
                (.350, .062), (.350, .070), (.356, .076), (.478, .076), (.484, .070), (.484, .062), (.688, .062), (.688, .076), (.694, .082), (.712, .082), (.714, .076), (.766, .076), (.768, .082), (.788, .082), (.794, .076), (.794, .048), (.828, .048), (.834, .042)])]
for g in (1, -1):                                            # the fork that takes the ram's rod
    _leg += [bar(_lug + Y_*g*.037, RAM_B + Y_*g*.037, X_, .058, .032, .009), solid_tube(RAM_B + Y_*g*.028, RAM_B + Y_*g*.046, .033, 16, .002)]
_leg += [solid_tube(RAM_B - Y_*.056, RAM_B + Y_*.056, .017, 12)]
# the post. Its top is a cone, or the wing door's edge would brush it. Below .05 under the elbow it is slimmer: the tyre's side comes up beside it
# when the strut is squeezed
POST_TOP, POST_FOOT, PISTON_TOP = .150, .22, .030            # over, under and over the elbow
_leg += [turned(ME + Z_*POST_TOP, -Z_, [(0, .032), (.005, .038), (.020, .038), (.020, .050), (.026, .054), (.092, .084), (.102, .088), (.114, .088), (.116, .092), (.136, .092), (.138, .090), (.197, .090), (.207, .084), (.314, .084), (.316, .088), (.362, .088), (POST_TOP + POST_FOOT, .080)])]
# torque links ahead of the strut: open forks, wide at the post and at the foot, one inside the other at the knee
LKX = .045
def fork(a, b, w):
    d = (b - a).normalized(); r = []
    for g in (1, -1): p, q = a + X_*g*LKX, b + X_*g*w; r += [bar(p, q, X_.cross(d), .022, .017, .008), solid_tube(p - X_*.010, p + X_*.010, .024, 14, .002), solid_tube(q - X_*.0085, q + X_*.0085, .019, 14, .002)]
    c = a.lerp(b, .52); e = LKX + (w - LKX)*.52; return r + [bar(c - X_*e, c + X_*e, d, .020, .020, .006)]
def link_seat(p, y): return [bar(Vector((p.x + g*.024, y, p.z)), p + X_*g*.024, Z_, .036, .021, .007) for g in (1, -1)] + [solid_tube(p - X_*.062, p + X_*.062, .013, 12)]
main_part("leg", _leg + link_seat(LK0, MP.y + .060) + [solid_tube(ME + Vector((0, -.096, z0)), ME + Vector((0, -.096, z1)), r, 10, .002) for z0, z1, r in ((.02, -.13, .008), (-.12, -.165, .015))])      # and the brake line
_down = ME.z + PISTON_TOP - MHUB.z; _x = MWHEEL.x - MHUB.x      # length of the piston to the axle; axle to the wheel's middle
main_part("strut", [turned(ME + Z_*PISTON_TOP, -Z_, [(0, .055), (.012, .066), (_down - .110, .066), (_down - .108, .074), (_down - .085, .076), (_down - .065, .069), (_down + .040, .069), (_down + .066, .056), (_down + .075, .040)]),
                    turned(MHUB - X_*.078, X_, [(0, .040), (.008, .052), (.030, .058), (.140, .058), (.146, .050), (.078 + _x - .106, .050), (.078 + _x - .106, .138), (.078 + _x - .100, .144), (.078 + _x - .070, .144), (.078 + _x - .068, .134),
                                                (.078 + _x - .056, .134), (.078 + _x - .054, .144), (.078 + _x - .020, .144), (.078 + _x - .014, .138), (.078 + _x - .014, .040), (.078 + _x + .020, .036)])]
          + [solid_tube(c - X_*.122, c - X_*.100, .019, 12, .004) for i in range(6) for c in [MWHEEL + (Y_*math.cos(math.tau*i/6) + Z_*math.sin(math.tau*i/6))*.104]]      # the brake's pistons
          + link_seat(LK1, MHUB.y + .045))
_w = next(p for p in stock("fighter1") if p["name"] == "wheel_R"); _c = Vector([(min(q[i] for q in _w["v"]) + max(q[i] for q in _w["v"]))/2 for i in range(3)])
main_part("wheel", [([MWHEEL + (Vector(q) - _c)*.87 for q in _w["v"]], _w["f"])], fix=False)
for s in (1, -1):                                            # the tyre is rubber, the rim (out to .209 m) metal
    me = core[f"main_wheel{s}"].data; me.materials.append(RUBBER)
    for p in me.polygons: p.material_index = int(min(math.hypot(me.vertices[i].co.y - MWHEEL.y, me.vertices[i].co.z - MWHEEL.z) for i in p.vertices) > .205)
main_part("link_up", fork(LK0, LE, .024) + [solid_tube(LE - X_*.040, LE + X_*.040, .010, 12)])
main_part("link_low", fork(LK1, LE, .0045))
main_part("ram_cyl", [solid_tube(RAM_A - Y_*.036, RAM_A + Y_*.036, .036), turned(RAM_A, RAM_U, [(0, .026), (.030, .030), (.050, .045), (.110, .045), (.112, .049), (.128, .049), (.130, .045), (RAM_CYL - .040, .045), (RAM_CYL - .038, .050), (RAM_CYL - .006, .050), (RAM_CYL, .044)]),
                      solid_tube(RAM_A + RAM_U*.09 - Y_*.050, RAM_A + RAM_U*(RAM_CYL - .05) - Y_*.050, .007, 8, .002)])
main_part("ram_rod", [solid_tube(RAM_B - RAM_U*RAM_ROD, RAM_B - RAM_U*.02, .028, 16), solid_tube(RAM_B - Y_*.025, RAM_B + Y_*.025, .034, 18, .004)])
_wall = CAVITY[0] + .004                                     # the ram's mount stops 4 mm short of the well's inner wall
main_part("ram_mount", [bar(Vector((_wall + .003, RAM_A.y, RAM_A.z - .015)), Vector((_wall + .003, RAM_A.y, RAM_A.z + .095)), Y_, .085, .085, .003), solid_tube(RAM_A - Y_*.062, RAM_A + Y_*.062, .016, 12)]
          + [x for g in (1, -1) for y in [Y_*g*.047] for x in (bar(Vector((_wall, RAM_A.y, RAM_A.z + .030)) + y, RAM_A + y, Z_, .055, .030, .007), solid_tube(RAM_A + y - Y_*.007, RAM_A + y + Y_*.007, .030, 16, .002))])
_t = tree(core["main_leg1"]); _sq = {c: (tree(core["main_wheel1"], Matrix.Translation(Z_*c)), [v.co + Z_*c for v in core["main_wheel1"].data.vertices]) for c in (0, .05, .10, .15, .20)}
print("GEAR main strut overlap %.3f m hanging, %.3f standing | ram %.3f to %.3f m | tyre to post, mm by cm of squeeze:" % (PISTON_TOP + POST_FOOT - DROOP, PISTON_TOP + POST_FOOT, min(RAM_L), max(RAM_L)),
      ", ".join("%d: %s" % (100*c, "TOUCHING" if w.overlap(_t) else "%.1f" % (1000*min(min(_t.find_nearest(p)[3] for p in ps), min(w.find_nearest(v.co)[3] for v in core["main_leg1"].data.vertices)))) for c, (w, ps) in _sq.items()))
_FLIP = Matrix.Diagonal((-1, 1, 1, 1))
def aim(old, new, a, b):                                     # carries point a to b and turns direction old to new
    return Matrix.Translation(b) @ old.rotation_difference(new).to_matrix().to_4x4() @ Matrix.Translation(-a)
def main_legs_pose(q, ext=None):                             # q as in MAIN_SEQ. ext: strut length over standing height, if not the timeline's
    t = main_step(q, "leg swings"); m = main_swing(t); e = MD*(DROOP - (DROOP + SHRINK)*main_step(q, "strut shortens") if ext is None else ext)
    k1 = LK1 + e; knee = link_knee(k1); b = m @ RAM_B; u = (b - RAM_A).normalized(); slide = m @ Matrix.Translation(e)
    at = dict(leg=m, strut=slide, wheel=slide, link_up=m @ aim(LE - LK0, knee - LK0, LK0, LK0), link_low=m @ aim(LE - LK1, knee - k1, LK1, k1),
              ram_cyl=aim(RAM_U, u, RAM_A, RAM_A), ram_rod=aim(RAM_U, u, RAM_B, b), ram_mount=Matrix())
    for s in (1, -1):
        for k, w in at.items(): core[f"main_{k}{s}"].matrix_world = w if s > 0 else _FLIP @ w @ _FLIP
