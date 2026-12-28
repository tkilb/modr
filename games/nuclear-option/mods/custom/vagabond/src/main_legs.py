# Main legs: a STAND-IN with the approved sizes of tools/gear_side_mockup.py, plain bars only, so that the doors and wells can be checked. Part 2
# of the side-fold build replaces the shapes. They fold straight out to the side, 90 degrees about MP. Built for the right side standing on the
# ground (strut at 0), mirrored for the left. Every part is one rigid object: main_leg (hinge, arm, cylinder), main_strut (slides), main_wheel
# (the FS-12 Revoker's main at 87 %, slides too), main_link_up / _low (torque links), main_ram_cyl / _rod.
X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
MP = Vector((.84, -3.6, -.70)); ME = MP + X_*.48 - Z_*.36; MK = MP + Vector((.27, 0, -.03))     # hinge, top of the post, knee of the arm
MHUB = Vector((ME.x, -3.6, GROUND + .368)); MWHEEL = MHUB + X_*.213; MD = -Z_
DROOP = .12                                                  # the strut hangs this much longer in the air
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
MAIN_PARTS = ("leg", "strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod")
def main_part(kind, lumps, m=METAL):
    v, f = [], []
    for lv, lf in lumps: f += [[i + len(v) for i in g] for g in lf]; v += [Vector(p) for p in lv]
    for s, side in ((1, "R"), (-1, "L")):
        n = f"main_{kind}{s}"; core[n] = mesh(n, [(p.x*s, p.y, p.z) for p in v], f if s > 0 else [g[::-1] for g in f], m); MAIN[side].append(n); GEAR.append(n)
def main_swing(t): return about(MP, Y_, -90*t)
LK0, LK1, LN, LLEN = ME - Z_*.11 + Y_*.12, MHUB + Y_*.085, Y_, .30       # torque links ahead of the strut
def link_knee(k1):
    u = (k1 - LK0).normalized(); n = (LN - u*LN.dot(u)).normalized(); return (LK0 + k1)/2 + n*math.sqrt(max(0, LLEN**2 - ((k1 - LK0).length/2)**2))
LE = link_knee(LK1)
# the ram: its lengths over the swing decide the cylinder and rod
RAM_L = [(main_swing(t/60) @ RAM_B - RAM_A).length for t in range(61)]
RAM_CYL = min(RAM_L) - .05; RAM_ROD = max(RAM_L) - RAM_CYL + .03; RAM_U = (RAM_B - RAM_A).normalized()

main_part("leg", [solid_tube(MP - Y_*.40, MP + Y_*.40, .062), solid_tube(MP, MK, .062), solid_tube(MK - Y_*.14, MK + Y_*.14, .068), solid_tube(ME + Z_*.095, ME - Z_*.10, .090),
                  solid_tube(ME - Z_*.08, ME - Z_*.15, .102), solid_tube(MP + X_*.17, RAM_B, .04), solid_tube(RAM_B - Y_*.05, RAM_B + Y_*.05, .035)]
          + [solid_tube(*p, r) for i in (1, -1) for p, r in (((MP + Y_*i*.33, MK + Y_*i*.10), .062), ((MK + Y_*i*.10, ME + Y_*i*.03 + Z_*.02), .070), ((MP + Y_*i*.27, MP + Y_*i*.38), .082))])
main_part("strut", [solid_tube(ME + Z_*.08, MHUB - Z_*.075, .066), solid_tube(MHUB - X_*.075, MWHEEL - X_*.02, .058)])
_w = next(p for p in stock("fighter1") if p["name"] == "wheel_R"); _c = Vector([(min(q[i] for q in _w["v"]) + max(q[i] for q in _w["v"]))/2 for i in range(3)])
main_part("wheel", [([MWHEEL + (Vector(q) - _c)*.87 for q in _w["v"]], _w["f"])])
for s in (1, -1):                                            # the tyre is rubber, the rim metal
    me = core[f"main_wheel{s}"].data; me.materials.append(RUBBER)
    for p in me.polygons: p.material_index = int(min(math.hypot(me.vertices[i].co.y - MWHEEL.y, me.vertices[i].co.z - MWHEEL.z) for i in p.vertices) > .27)
main_part("link_up", [solid_tube(LK0, LE, .022, 10)])
main_part("link_low", [solid_tube(LK1, LE, .022, 10)])
main_part("ram_cyl", [solid_tube(RAM_A, RAM_A + RAM_U*RAM_CYL, .045)])
main_part("ram_rod", [solid_tube(RAM_B - RAM_U*RAM_ROD, RAM_B, .028, 14)])
_FLIP = Matrix.Diagonal((-1, 1, 1, 1))
def aim(old, new, a, b):                                     # carries point a to b and turns direction old to new
    return Matrix.Translation(b) @ old.rotation_difference(new).to_matrix().to_4x4() @ Matrix.Translation(-a)
def main_legs_pose(q, ext=None):                             # q as in MAIN_SEQ. ext: strut length over standing height, if not the timeline's
    t = main_step(q, "leg swings"); m = main_swing(t); e = MD*(DROOP*(1 - main_step(q, "strut shortens")) if ext is None else ext)
    k1 = LK1 + e; knee = link_knee(k1); b = m @ RAM_B; u = (b - RAM_A).normalized(); slide = m @ Matrix.Translation(e)
    at = dict(leg=m, strut=slide, wheel=slide, link_up=m @ aim(LE - LK0, knee - LK0, LK0, LK0), link_low=m @ aim(LE - LK1, knee - k1, LK1, k1),
              ram_cyl=aim(RAM_U, u, RAM_A, RAM_A), ram_rod=aim(RAM_U, u, RAM_B, b))
    for s in (1, -1):
        for k, w in at.items(): core[f"main_{k}{s}"].matrix_world = w if s > 0 else _FLIP @ w @ _FLIP
