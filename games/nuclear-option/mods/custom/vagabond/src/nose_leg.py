# Nose leg (gear build part 3; "trimmed B" of tools/nose_gear_tough_mockup.py). It folds straight forward, 90 degrees about NP, once the strut has
# drawn in by NDROOP + NSHRINK, and the wheel turns flat on the way: the pilot sits above the bay (owner, 2026-12-30, tools/nose_bay_fit.py). Built standing on the ground (strut at 0). Every group is one rigid object: nose_leg (hinge, cylinder, brace lug), nose_light,
# nose_strut (slides: piston, fork, axle, mud guard), nose_wheel (the A-19 Brawler's nose wheel at 85 %, slides too), nose_link_up / _low (torque
# links), nose_brace_up / _low (sliding drag brace, two tubes a side; its fixed shaft and the hinge reach the well's walls).
NSCALE, NDROOP, NSHRINK = .85, .10, .10                      # the strut hangs NDROOP longer in the air, and is drawn in by NSHRINK to fold
_w = next(p for p in stock("brawler") if p["name"] == "wheel_F"); _lo, _hi = ([f(q[i] for q in _w["v"]) for i in range(3)] for f in (min, max))
_c = (Vector(_lo) + Vector(_hi))/2; NWR, NWW = (_hi[2] - _lo[2])*NSCALE/2, (_hi[0] - _lo[0])*NSCALE      # tyre radius and width
NP = Vector((0, 3.47, -.84)); NHUB = Vector((0, NP.y, GROUND + NWR)); NK = Vector((0, NP.y, -1.17)); NCR = NHUB + Z_*(NWR + .055)     # hinge, wheel, foot of the cylinder, crown of the fork
NATT, NB = NP + Vector((0, .09, -.22)), Vector((0, 3.90, -.74))         # the brace: on the leg, and on the airframe; it slides
NBX, NBL = .110, .24                                         # a tube each side of the leg, and each half's length
NAX, NWALL_X = NWW/2 + .023, .352                            # the fork's blades; the shafts stop 8 mm short of the well's walls
def knee(a, b, l1, l2, sg):                                  # of two links in the y-z plane
    d = b - a; s = d.length; u = d/s; k = (l1*l1 - l2*l2 + s*s)/(2*s); return a + u*k + X_.cross(u)*sg*math.sqrt(max(0, l1*l1 - k*k))
def nose_swing(t): return about(NP, X_, 90*t)
NLK0, NLK1 = NK - Y_*.072, NCR + Vector((0, -.055, .03)); NLL = (NK.z - NCR.z - .03 + NDROOP)/2 + .010     # torque links behind the strut
def nose_link_knee(k1): return min((knee(NLK0, k1, NLL, NLL, s) for s in (1, -1)), key=lambda p: p.y)
NLE = nose_link_knee(NLK1)
def ringed(rows):                                            # a closed solid through equal rings of points
    n = len(rows[0]); return [p for r in rows for p in r], [(k*n + i, k*n + (i+1) % n, k*n + n + (i+1) % n, k*n + n + i) for k in range(len(rows) - 1) for i in range(n)] + [tuple(range(n)), tuple(range((len(rows)-1)*n, len(rows)*n))]
def nose_part(kind, lumps, m=METAL, fix=True):
    v, f = [], []
    for lv, lf in lumps: f += [[i + len(v) for i in g] for g in lf]; v += [Vector(p) for p in lv]
    n = f"nose_{kind}"; o = core[n] = mesh(n, [tuple(p) for p in v], f, m); NOSE.append(n); GEAR.append(n)
    if fix: bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
def pin(p, half, r=.017): return solid_tube(p - X_*half, p + X_*half, r, 12)

nose_part("leg", [solid_tube(NP - X_*NWALL_X, NP + X_*NWALL_X, .045), solid_tube(NP, NK, .058), solid_tube(NK + Z_*.05, NK - Z_*.025, .070), pin(NATT, .046), pin(NLK0, .042, .014)]
          + [bar(Vector((g*.035, NP.y + .035, NATT.z)), NATT + Vector((g*.035, .024, 0)), Z_, .050, .026, .008) for g in (1, -1)])
_l = Vector((0, NP.y, -1.150)); nose_part("light", [solid_tube(_l + Y_*.060, _l + Y_*.120, .040)])
_a = lambda deg: Vector((0, math.cos(math.radians(deg)), math.sin(math.radians(deg)))); _h = NWW/2 + .012
_guard = ringed([[NHUB + _a(106 + 94*i/16)*(NWR + e) + X_*x for e, x in ((-.015, -_h - .012), (.038, -_h - .006), (.038, _h + .006), (-.015, _h + .012), (-.015, _h + .004), (.028, _h - .002), (.028, -_h + .002), (-.015, -_h - .004))] for i in range(17)])
_shell = [bar(NCR - X_*(NAX + .007), NCR + X_*(NAX + .007), Y_, .050, .050, .0275), _guard]
_shell += [bar(NCR + X_*g*NAX + Z_*.01, NHUB + X_*g*NAX - Z_*.03, Y_, .049, .031, .011) for g in (1, -1)]
_shell += [solid_tube(NHUB + X_*g*(NWW/2 + .018), NHUB + X_*g*(NWW/2 + .018) + _a(d)*(NWR + .02), .008, 8, .002) for g in (1, -1) for d in (150, 185)]
nose_part("strut", [solid_tube(NK + Z_*.22, NCR, .043), solid_tube(NHUB - X_*(NAX + .017), NHUB + X_*(NAX + .017), .026), pin(NLK1, .042, .014)] + _shell)
nose_part("wheel", [([NHUB + (Vector(q) - _c)*NSCALE for q in _w["v"]], _w["f"])], fix=False)
me = core["nose_wheel"].data; me.materials.append(RUBBER)    # the tyre is rubber, the rim metal
for p in me.polygons: p.material_index = int(min(math.hypot(me.vertices[i].co.y - NHUB.y, me.vertices[i].co.z - NHUB.z) for i in p.vertices) > NWR*.73)
nose_part("link_up", [bar(NLK0, NLE, X_, .0375, .016, .012), pin(NLE, .021, .014)])
nose_part("link_low", [bar(NLK1, NLE, X_, .0375, .016, .012)])
_u = (NATT - NB).normalized()
nose_part("brace_up", [solid_tube(NATT + X_*g*NBX, NATT + X_*g*NBX - _u*NBL, .016) for g in (1, -1)] + [pin(NATT, NBX + .022)])
nose_part("brace_low", [solid_tube(NB + X_*g*NBX, NB + X_*g*NBX + _u*NBL, .022) for g in (1, -1)] + [pin(NB, NBX + .03)])
_v, _f = [], []                                              # the tyre turns between the fork's blades and under the guard
for lv, lf in _shell: _f += [[i + len(_v) for i in g] for g in lf]; _v += lv
_t = BVHTree.FromPolygons(_v, _f); print("GEAR nose tyre %.1f x %.1f cm, nearest to fork and guard %.1f mm%s" % (NWR*200, NWW*100,
    1000*min(_t.find_nearest(v.co)[3] for v in me.vertices), ", TOUCHING" if _t.overlap(tree(core["nose_wheel"])) else ""))

def aim_x(old, new, a, b):                                   # as aim(), for directions in the y-z plane
    return Matrix.Translation(b) @ Matrix.Rotation(math.atan2(new.z, new.y) - math.atan2(old.z, old.y), 4, "X") @ Matrix.Translation(-a)
def nose_leg_pose(q, ext=None, steer=0):                     # the main legs' timeline. ext: strut length over standing height; steer: degrees
    t = main_step(q, "leg swings"); m = nose_swing(t); e = -Z_*(NDROOP - (NDROOP + NSHRINK)*main_step(q, "strut shortens") if ext is None else ext)
    k1 = NLK1 + e; k = nose_link_knee(k1); a = m @ NATT; s = m @ about(NP, Z_, steer); slide = s @ Matrix.Translation(e)
    s = m @ about(NP, Z_, steer + 90*t); slide = s @ Matrix.Translation(e)        # the wheel turns flat as it goes up, under the cockpit floor
    for name, w in dict(leg=m, light=m, strut=slide, wheel=slide, link_up=s @ aim_x(NLE - NLK0, k - NLK0, NLK0, NLK0), link_low=s @ aim_x(NLE - NLK1, k - k1, NLK1, k1),
                        brace_up=aim_x(NB - NATT, NB - a, NATT, a), brace_low=aim_x(NATT - NB, a - NB, NB, NB)).items(): core[f"nose_{name}"].matrix_world = w
