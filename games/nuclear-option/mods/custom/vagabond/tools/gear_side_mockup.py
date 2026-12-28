# Mockup: main gear hinged and braced in the BODY, folding straight out to the side, on the v83 belly. An L-shaped leg (level twin arm, thick
# post) comes out through the belly side; two flat doors: one on the belly side between its two creases, one on the wing underside.
# Reads a COPY of out/vagabond.blend and saves nothing.   MODE=check|solid|wire TMPD=/some/tmp blender -b <copy>.blend --python tools/gear_side_mockup.py
import bpy, bmesh, math, os, sys, subprocess
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mockup", "gear"); TMPD = os.environ["TMPD"]; MODE = os.environ.get("MODE", "check")
O = bpy.data.objects; X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); GROUND = -1.97
SEQ = {"big": (0, .20), "short": (0, .20), "swing": (.20, .75), "shut": (.77, 1), "side": (.76, .87), "wing": (.86, 1)}
def step(q, k): a, b = SEQ[k]; u = max(0, min(1, (q - a)/(b - a))); return u*u*(3 - 2*u)
def about(p, a, r): return Matrix.Translation(p) @ Matrix.Rotation(r, 4, a) @ Matrix.Translation(-p)
def geo(o, m=None): m = o.matrix_world if m is None else m; return ([m @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
def raw(o): return geo(o, Matrix())
def move(g, m): return ([m @ p for p in g[0]], g[1])
def join(*gs):
    v, f = [], []
    for gv, gf in gs: f += [[i + len(v) for i in p] for p in gf]; v += gv
    return v, f
def tree(g): return BVHTree.FromPolygons(*g)
def tube(a, b, r, n=16, r2=None):
    d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); r2 = r2 or r
    v = [p + (u*math.cos(math.tau*i/n) + w*math.sin(math.tau*i/n))*q for p, q in ((a, r), (b, r2)) for i in range(n)]
    return v, [[i, (i+1) % n, n + (i+1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], list(range(n, 2*n))]
# ---- the closed outer shell under the wing root as a height field along (-1, 0, 1), which sees belly side and wing underside once each
small, legp, big = O["well_door_small1"], O["well_door_leg1"], O["well_door1"]
def nocap(g): return g[0], [f for f in g[1] if not all(2.185 < g[0][i].x < 2.215 for i in f) or max(g[0][i].z for i in f) - min(g[0][i].z for i in f) < .05]   # the wing joint's inner end caps, which the bay cuts through
BODY, WING = nocap(geo(O["body"])), nocap(geo(O["wingR"])); D = V((-1, 0, 1)).normalized(); H = .02
SH, DOORS = tree(join(BODY, WING)), tree(join(raw(small), raw(legp), raw(big)))
U0, U1, Y0, Y1 = -.30, 2.62, -5.4, -1.8; NU, NY = round((U1 - U0)/H), round((Y1 - Y0)/H)
def shell(u, y):                            # x + z = u; returns height along D, and whether today's fixed skin is there
    o = V((u + 1.5, y, -1.5)); a, b = SH.ray_cast(o, D), DOORS.ray_cast(o, D); z = lambda h: h[0].z if h[0] and h[0].z < -.15 else None
    za, zb = z(a), z(b); return (za, True) if za is not None and (zb is None or za < zb + .006) else (zb, False)
F = [[shell(U0 + i*H, Y0 + j*H) for i in range(NU + 1)] for j in range(NY + 1)]
Zs = [[c[0] for c in r] for r in F]
def bad(j, i):                              # a ray that slipped through a door gap
    z = Zs[j][i]
    if z is None: return True
    n = [Zs[j + b][i + a] for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3)) if 0 <= i + a <= NU and 0 <= j + b <= NY]; n = sorted(k for k in n if k is not None)
    return len(n) > 1 and z - n[len(n)//2] > .06 and z - n[0] > .06 and all(z - k > .03 for k in n[:len(n)//2 + 1])
BAD = {(j, i) for j in range(NY + 1) for i in range(NU + 1) if bad(j, i)}
for j, i in BAD:
    best = None
    for dj, di in ((1, 0), (0, 1)):
        e = []
        for s in (1, -1):
            k = 1
            while k < 9:
                a, b = j + s*k*dj, i + s*k*di
                if not (0 <= a <= NY and 0 <= b <= NU): break
                if (a, b) not in BAD: e.append((k, Zs[a][b])); break
                k += 1
        if len(e) == 2 and (best is None or e[0][0] + e[1][0] < best[0]): best = (e[0][0] + e[1][0], (e[0][1]*e[1][0] + e[1][1]*e[0][0])/(e[0][0] + e[1][0]))
    F[j][i] = (best[1] if best else None, False)
for _ in range(3):                                            # the wing underside is smooth: drop stray hits on door rims
    W_ = {}
    for j in range(4, NY - 3):
        for i in range(round((.95 - U0)/H), NU - 3):
            if (not F[j][i][1] or -4.2 < Y0 + j*H < -2.85) and F[j][i][0] is not None and U0 + i*H > .95:
                n = sorted(F[j+b][i+a][0] for a in range(-4, 5) for b in range(-4, 5) if F[j+b][i+a][0] is not None); m = n[len(n)//2]
                if abs(F[j][i][0] - m) > .010: W_[j, i] = m
    for (j, i), m in W_.items(): F[j][i] = (m, False)
ja, jb = round((-3.94 - Y0)/H), round((-2.96 - Y0)/H)         # today's arm and brace openings: solid skin again, straight from frame to frame
for i in range(round((-.2 - U0)/H), round((.56 - U0)/H)):
    for j in range(ja + 1, jb): F[j][i] = (F[ja][i][0] + (F[jb][i][0] - F[ja][i][0])*(j - ja)/(jb - ja), False)
def gp(j, i): z = F[j][i][0]; return None if z is None else V((U0 + i*H - z, Y0 + j*H, z))
def grid(keep):
    ids, v, f = {}, [], []
    for j in range(NY):
        for i in range(NU):
            c = [(j, i), (j, i+1), (j+1, i+1), (j+1, i)]
            if any(F[a][b][0] is None for a, b in c) or not keep(c): continue
            for k in c:
                if k not in ids: ids[k] = len(v); v.append(gp(*k))
            f.append([ids[k] for k in c])
    return v, f
GRID = grid(lambda c: True); PATCH = grid(lambda c: any(not F[a][b][1] for a, b in c)); PATCH = ([p + V((-.0004, 0, .0004)) for p in PATCH[0]], PATCH[1])
print("SHELL gaps filled", len(BAD), "unfilled", sum(F[j][i][0] is None for j, i in BAD))
# ---- cutting by a convex plan outline given as half planes (n, k): inside where n.p < k
def grow(hp, d): return [(n, k + d) for n, k in hp]
def clip(g, hp, keep_in, zmax=-.15):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in g[0]]
    for f in g[1]:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    near = lambda f: any(p.co.z < zmax and p.co.x > .5 for p in f.verts) and all(min(n.dot(p.co) - k for p in f.verts) < .001 for n, k in hp)
    for n, k in hp:
        fs = [f for f in bm.faces if near(f)]
        bmesh.ops.bisect_plane(bm, geom=list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs, plane_co=n*k, plane_no=n, dist=1e-6)
    inside = lambda f: all(n.dot(f.calc_center_median()) < k for n, k in hp) and f.calc_center_median().z < zmax and f.calc_center_median().x > .5
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f) != keep_in], context="FACES"); bm.verts.index_update()
    r = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return r
def thick(g, t=.018, up=Z):                       # a panel: outer skin, inner skin, rim
    n = len(g[0]); E = {}
    for f in g[1]:
        for a, b in zip(f, f[1:] + f[:1]): E[tuple(sorted((a, b)))] = None if tuple(sorted((a, b))) in E else (a, b)
    rim = {i for e in E.values() if e for i in e}; c = sum((g[0][i] for i in rim), V((0, 0, 0)))/len(rim)       # the inner skin is a little smaller: bevelled edges clear the frame
    return g[0] + [p + up*t + (V((0, 0, 0)) if i not in rim else V((c.x - p.x, c.y - p.y, 0)).normalized()*.010) for i, p in enumerate(g[0])], g[1] + [[i + n for i in f[::-1]] for f in g[1]] + [[b, a, a + n, b + n] for e in E.values() if e for a, b in [e]]
def poly(hp):                               # corner points of the outline
    P = []
    for a in range(len(hp)):
        for b in range(a):
            (n, k), (m, l) = hp[a], hp[b]; det = n.x*m.y - n.y*m.x
            if abs(det) > 1e-6:
                p = V(((k*m.y - l*n.y)/det, (n.x*l - m.x*k)/det, 0))
                if all(n_.dot(p) < k_ + 1e-6 for n_, k_ in hp): P.append(p)
    c = sum(P, V((0, 0, 0)))/len(P); return sorted(P, key=lambda p: math.atan2(p.y - c.y, p.x - c.x))
W0 = geo(O["main_wheel1"]); WC = V((1.53, -3.6, -1.722)); WR, WW = .368, .115
def crease(y, u0, u1):                      # the sharpest bend of the shell between two u, at station y
    j = round((y - Y0)/H); P = [gp(j, i) for i in range(NU + 1)]; best = max((i for i in range(3, NU - 2) if u0 < U0 + i*H < u1 and P[i-3] and P[i+3]), key=lambda i: (P[i] - P[i-3]).angle(P[i+3] - P[i])); return P[best], math.degrees((P[best] - P[best-3]).angle(P[best+3] - P[best]))
class Gear:
    def __init__(s, name, px=.84, pz=-.70, arm=.48, r=.090, off=.213, stroke=.12, hx=2.335, drop=.36, open=100, half=.41, base=.33, seam=.002, side=155, **k):
        s.name = name; P = s.P = V((px, -3.6, pz)); s.stroke = stroke; s.open = open; s.side = side; s.hx = hx
        E = s.E = P + X*arm - Z*drop; K = P + V((.27, 0, -.03)); s.hub = V((E.x, -3.6, -1.602 - .12)); s.wc = s.hub + X*off; s.stow = s.M(1) @ (s.wc + Z*stroke)
        ya, yb = -3.6 - half, -3.6 + half; s.lo = [crease(y, .0, .5) for y in (ya, yb)]; s.up = [crease(y, .5, 1.1) for y in (ya, yb)]
        def line(p, q, side): n = V((q.y - p.y, p.x - q.x, 0)).normalized()*side; return n, n.dot(p)
        lo, up = [p for p, _ in s.lo], [p for p, _ in s.up]
        s.panel = [line(lo[0], lo[1], -1), line(up[0], up[1], 1), (-Y, -ya), (Y, yb)]; ct = V((k.get("cx", .5), 1, 0)).normalized()
        s.door = [line(up[0], up[1], -1), (X, hx), (-Y, -ya), (Y, yb), (ct, ct.dot(V((hx, -3.6 + half*.55, 0)))), (V((ct.x, -ct.y, 0)), V((ct.x, -ct.y, 0)).dot(V((hx, -3.6 - half*.55, 0))))]
        d = up[0] - lo[0]; s.inn = V((-d.z, 0, d.x)).normalized()
        s.PANEL = thick(clip(GRID, grow(s.panel, -seam), True), up=s.inn); s.DOOR = thick(clip(GRID, grow(s.door, -seam), True))
        g, w_, p_ = BODY, WING, PATCH
        for hp in (s.panel, s.door): g, w_, p_ = (clip(t, grow(hp, seam), False) for t in (g, w_, p_))
        s.SKIN = join(g, p_); s.WING = w_
        e = sorted((p for p in s.DOOR[0] if p.x > hx - .004), key=lambda p: p.y); s.HP, s.HA = e[0] - Z*.012, V((0, 1, 0))
        s.HP.z = min(p.z for p in e) - .004; s.AP = lo[0] - s.inn*.006; s.AA = (lo[1] - lo[0]).normalized()
        s.lug = P + V((.17, 0, r + .035)); s.ram_a = V((.71, -3.6, .02)); s.CYL = s.ram_len(); D_ = E - Z*.03
        s.LEG = join(tube(P - Y*(base + .07), P + Y*(base + .07), .062, 14), *[tube(P + Y*i*base, K + Y*i*.10, .058, 14, .066) for i in (1, -1)], *[tube(K + Y*i*.10, E + Y*i*.03 + Z*.02, .066, 14, .075) for i in (1, -1)],
                     tube(P, K, .062, 14), tube(K - Y*.14, K + Y*.14, .068, 14), *[tube(P + Y*i*(base - .06), P + Y*i*(base + .05), .082, 14) for i in (1, -1)],
                     tube(E + Z*(r + .005), E - Z*.10, r, 14), tube(E - Z*.08, E - Z*.15, r + .012, 14), tube(s.lug - Y*.05, s.lug + Y*.05, .035, 12), tube(P + X*.17, s.lug, .04, 12))
        s.STRUT = join(tube(E - Z*.02, s.hub, .066, 14), tube(s.hub - X*.075, s.wc, .058, 14), tube(s.hub + Z*.06, s.hub - Z*.075, .069, 14)); s.WHEEL = move(W0, Matrix.Translation(s.wc - WC))
    def M(s, t): return about(s.P, Y, -math.pi/2*t)
    def ram_len(s): r = [(s.M(t/40) @ s.lug - s.ram_a).length for t in range(41)]; s.ram_rng = min(r), max(r); return min(r) - .04
    def bigdoor(s, q): return move(s.DOOR, about(s.HP, s.HA, -math.radians(s.open)*step(q, "big")*(1 - step(q, "wing"))))
    def sidedoor(s, q): return move(s.PANEL, about(s.AP, s.AA, math.radians(s.side)*(1 - step(q, "side"))))
    def pose(s, q):
        t = step(q, "swing"); m = s.M(t); sl = m @ Matrix.Translation(Z*s.stroke*step(q, "short")); b = m @ s.lug; u = (b - s.ram_a).normalized()
        k0 = m @ (s.E - Z*.11 + Y*.12); k1 = sl @ (s.hub + Y*.085); n = m.to_3x3() @ Y; h = (k1 - k0).length/2; kn = (k0 + k1)/2 + n*math.sqrt(max(0, h*h if h > .30 else .30**2 - h*h))
        return {"leg": move(s.LEG, m), "strut": move(s.STRUT, sl), "wheel": move(s.WHEEL, sl), "links": join(tube(k0, kn, .022, 10), tube(kn, k1, .022, 10)), "ram": join(tube(s.ram_a, s.ram_a + u*s.CYL, .045, 14), tube(s.ram_a + u*(s.CYL - .02), b, .028, 12)),
                "FLAP": s.sidedoor(q), "BIG": s.bigdoor(q)}
FIX = {n: geo(o) for n, o in ((o.name, o) for o in O) if n.endswith("1") and n.startswith(("fan_duct_bay_rear", "fan_duct_bay_front", "fan_duct_bay_side", "bay_door", "nacelle", "fan_duct_roll")) or n in ("fan_duct_bay_roof_front",)}
STORES = join(*[geo(o) for o in O if o.name.startswith(("store_inner1", "pylon_inner1", "missile_side1"))])
MECH = ("leg", "strut", "wheel", "links", "ram")
def pts(g, h=.03):
    v = g[0]
    for p in g[1]:
        for i in range(1, len(p) - 1):
            a, b, c = v[p[0]], v[p[i]], v[p[i+1]]; n = max(1, int(max((b-a).length, (c-a).length, (c-b).length)/h))
            for j in range(n + 1):
                for k in range(n + 1 - j): yield a + (b-a)*(j/n) + (c-a)*(k/n)
def check(G, N=100):
    T = {n: tree(g) for n, g in FIX.items()}; T["skin"] = tree(G.SKIN); T["wing"] = tree(G.WING); T["stores"] = tree(STORES); hit = {}; low = 9; dist = {}; LB = {"BIG": "wing door", "FLAP": "side door"}
    for k in range(N + 1):
        q = k/N; P = G.pose(q); tr = {n: tree(g) for n, g in P.items()}; low = min(low, min(p.z for g in P.values() for p in g[0]))
        pairs = [(m, n, tr[m], t) for m in P for n, t in T.items()] + [(m, d, tr[m], tr[d]) for m in MECH for d in ("BIG", "FLAP")] + [("FLAP", "BIG", tr["FLAP"], tr["BIG"]), ("wheel", "leg", tr["wheel"], tr["leg"]), ("ram", "wheel", tr["ram"], tr["wheel"])]
        S_ = {m: list(pts(P[m], .04)) for m in P} if k % 4 == 0 or k in (18, 19, 21, 22, 74, 75) else {}
        for m, n, a, b in pairs:
            if a.overlap(b): h = hit.setdefault(f"{LB.get(m, m)} x {LB.get(n, n)}", [q, q]); h[1] = q
            if S_ and not (m in LB and n in ("skin", "wing")):
                d = min(b.find_nearest(p)[3] or 0 for p in S_[m]); dist[m, n] = min(dist.get((m, n), (9, 0)), (d, q))
    print("CHECK", G.name, "hinge", [round(x, 3) for x in G.P], "post x %.2f" % G.E.x, "wheel x %.2f" % G.wc.x, "stowed wheel", [round(x, 3) for x in G.stow], "ram %.2f-%.2f" % G.ram_rng, "lowest z %.2f" % low, "creases", [([round(x, 3) for x in p], round(a)) for p, a in G.lo + G.up])
    dd = min((min(t.find_nearest(p)[3] for p in pts(G.sidedoor(k/100), .04)), k/100) for k in range(0, 97) for t in [tree(G.bigdoor(k/100))]); print("  DOORS apart until 5% before shut: mm", round(1000*dd[0]), dd[1])
    tl = tree(G.LEG); ts_ = tree(G.STRUT); tp = tree(G.pose(0)["FLAP"]); print("  SUSPENSION tyre to cylinder mm by compression past standing", {c: ("HIT" if tree(w).overlap(tl) else round(1000*min(tl.find_nearest(p)[3] for p in w[0]))) for c in (0, .02, .05, .08, .12, .16, .20) for w in [move(G.WHEEL, Matrix.Translation(Z*(.12 + c)))]}, "tyre to side door", round(1000*min(tp.find_nearest(p)[3] for p in G.WHEEL[0])))
    n_ = Now(); tn = tree(n_.g["leg"]); print("  same, today's gear", {c: ("HIT" if tree(w).overlap(tn) else round(1000*min(tn.find_nearest(p)[3] for p in w[0]))) for c in (0, .05, .12, .20) for w in [move(n_.g["wheel"], Matrix.Translation(Z*(.12 + c)))]})
    print("  HITS", {a: "%.2f-%.2f" % tuple(b) for a, b in hit.items()} or "none"); print("  NEAR mm", {f"{LB.get(a, a)}-{LB.get(b, b)}": (round(1000*d), q) for (a, b), (d, q) in sorted(dist.items(), key=lambda t: t[1]) if d < .06}, flush=True)
def holes(shellg, inner, y0=-5.4, y1=-1.8):
    ts, tin = tree(shellg), tree(inner); r = {}; g = .005
    for name, d in (("below", (0, 0, 1)), ("outboard 45", (-1, 0, 1)), ("outboard 20", (-1, 0, .36)), ("front", (-.4, -1, .8)), ("rear", (-.4, 1, .8))):
        d = V(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); n = 0; at = {}; mid = V((1.7, (y0 + y1)/2, -.4))
        for i in range(-420, 421):
            for j in range(-420, 421):
                o = mid + (u*i + w*j)*g - d*3; a = tin.ray_cast(o, d)
                if a[0]:
                    b = ts.ray_cast(o, d)
                    if not b[0] or b[3] > a[3] + .001: n += 1; k = (round(a[0].x, 1), round(a[0].y, 1)); at[k] = at.get(k, 0) + 1
        r[name] = round(n*g*g*1e4, 1), sorted(at.items(), key=lambda t: -t[1])[:2]
    return r
def lining(G):                              # dark well: end walls, roof, inner and outer wall
    top = lambda x: min((SH.ray_cast(V((x, y, -.12)), Z)[0] or V((0, 0, .25))).z for y in (-4, -3.6, -3.2)) - .025
    o = G.hx + .012; lx, ux = G.lo[0][0], G.up[0][0]; S_ = [(.66, lx.z - .05), (lx.x - .04, lx.z + .015), (ux.x - .05, ux.z + .02), (1.6, -.325), (2.0, -.31), (o, -.24)] + [(x, top(x)) for x in (o, 2.0, 1.6, 1.2, .66)]; n = len(S_); v = []; h = .425
    for y in (-3.6 - h, -3.6 + h): v += [V((x, y, z)) for x, z in S_]
    return v, [list(range(n)), list(range(n, 2*n))] + [[i, (i+1) % n, n + (i+1) % n, n + i] for i in range(n) if i not in (1, 2, 3, 4)]
# ---- today's gear, posed as src/main_legs.py does (links only roughly)
class Now:
    name = "NOW"; P = V((.82, -3.6, -.78)); A, B = V((.70, -3.82, -.05)), V((.82, -3.6, -.78)).lerp(V((1.31, -3.6, -.99)), .5) - V((0, .09, 0))
    e = sorted((v.co.copy() for v in big.data.vertices if abs(v.co.x - 2.29) < .012), key=lambda p: p.y); HP, HA = e[0] - V((0, 0, .006)), (e[-1] - e[0]).normalized()
    g = {p: geo(O[f"main_{p}1"]) for p in ("leg", "bracket", "strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod")}; SKIN, WING, FIXED = BODY, WING, geo(small, Matrix())
    def pose(s, q):
        t = step(q, "swing"); m = about(s.P, Y, -math.pi/2*t); sl = m @ Matrix.Translation(Z*.12*step(q, "short")); b = m @ s.B; R = (s.B - s.A).normalized().rotation_difference((b - s.A).normalized()).to_matrix().to_4x4()
        r = {"leg": join(move(s.g["leg"], m), move(s.g["bracket"], m)), "strut": move(s.g["strut"], sl), "wheel": move(s.g["wheel"], sl), "links": join(move(s.g["link_up"], m), move(s.g["link_low"], sl)),
             "ram": join(move(s.g["ram_cyl"], Matrix.Translation(s.A) @ R @ Matrix.Translation(-s.A)), move(s.g["ram_rod"], Matrix.Translation(b) @ R @ Matrix.Translation(-s.B)))}
        r["FLAP"] = move(raw(legp), about(s.P, Y, math.pi/2*(1 - t))); r["BIG"] = move(raw(big), about(s.HP, s.HA, -math.radians(95)*step(q, "big")*(1 - step(q, "shut")))); r["FIXED"] = s.FIXED; return r
CASES = [dict(name="PROPOSED: SIDE FOLD, HINGED IN BODY")]
if os.environ.get("TRY"): CASES = eval(os.environ["TRY"])
if MODE == "check":
    for a in CASES:
        G = Gear(**a); check(G)
        for sm in ((.002, 1e-5) if not os.environ.get('QUICK') else ()):
            H_ = Gear(**{**a, "seam": sm}); P = H_.pose(1)
            print("  HOLES cm2, seams %.2f mm:" % (2000*sm), holes(join(H_.SKIN, H_.WING, P["FLAP"], P["BIG"], *FIX.values()), join(*[P[m] for m in MECH], lining(H_))), flush=True)
    sys.stdout.flush(); os._exit(0)
GS = [Now()] + [Gear(**a) for a in CASES]
FONT = "/usr/share/fonts/gsfonts/NimbusSans-Regular.otf"
if MODE == "solid":
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_object_outline = True; sh.show_cavity = True
    sc.view_settings.view_transform = "Standard"; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.color = (.45, .5, .58); GREY, STEEL, DARK = (.36, .39, .43, 1), (.04, .04, .045, 1), (.02, .025, .025, 1)
    for o in O:
        if o.type != "MESH": continue
        o.color = STEEL if o.name.startswith("nose_") else DARK if o.name.startswith("fan_duct") else GREY
        if o.name.startswith(("missile", "store", "pylon", "main_")) or o.name in ("well_door1", "well_door-1", "well_door_leg1", "well_door_leg-1", "well_door_small1", "well_door_small-1") or "well_seal_well_door" in o.name and "nose" not in o.name: o.hide_render = True
    COL = {"BIG": (.03, .09, .5, 1), "FLAP": (.55, .03, .03, 1), "FIXED": (.42, .3, .05, 1), "SKIN": GREY, "WING": GREY, "LINING": DARK, "wheel": (.02, .02, .02, 1), "leg": (.16, .17, .18, 1), "strut": (.4, .41, .42, 1)}
    cam = O.new("c2", bpy.data.cameras.new("c2")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = 820, 640
    SHOTS = {"side_1_front_down": (0, (0, 9, -1.5), (0, -3.6, -.95), 95, "FRONT, gear down"), "side_2_below_up": (1, (0, -3.6, -12), None, 88, "BELOW, gear up (nose at top)"),
             "side_3_quarter_down": (0, (5.8, 1.6, -3.3), (1.35, -3.55, -.95), 80, "THREE-QUARTER, gear down"), "side_4_quarter_up": (1, (5.8, 1.6, -3.3), (1.35, -3.55, -.75), 80, "THREE-QUARTER, gear up"), "side_6_quarter_mid": (.47, (5.8, 1.6, -3.3), (1.45, -3.55, -.85), 74, "THREE-QUARTER, half way")}
    files = {k: [] for k in SHOTS}
    def add(n, g, c, s):
        g = g if s > 0 else ([V((-p.x, p.y, p.z)) for p in g[0]], [f[::-1] for f in g[1]]); me = bpy.data.meshes.new(n); me.from_pydata(g[0], [], g[1]); o = O.new("tmp " + n, me); sc.collection.objects.link(o); o.color = c; return o
    half = lambda g: (g[0], [f for f in g[1] if min(g[0][i].x for i in f) > -.001])
    for G in GS:
        new = G.name != "NOW"; st = []
        for n in ("body", "wingR", "wingL", "fan_duct_bay_well1", "fan_duct_bay_well-1", "fan_duct_bay_wellroof1", "fan_duct_bay_wellroof-1"):
            if n in O: O[n].hide_render = new
        if new:
            left = (BODY[0], [f for f in BODY[1] if min(BODY[0][i].x for i in f) < -.001 and max(BODY[0][i].x for i in f) <= .001]); del left
            st = [add(n, g, COL[n], s) for n, g in (("SKIN", (G.SKIN[0], [f for f in G.SKIN[1] if sum(G.SKIN[0][i].x for i in f) > -1e-6])), ("WING", G.WING), ("LINING", lining(G))) for s in (1, -1)]
        for k, (q, pos, at, lens, lab) in SHOTS.items():
            for o in O:
                if o.name.startswith(("nose_", "well_door_nose")): o.hide_render = True
            made = [add(n, g, COL.get(n, STEEL), s) for n, g in G.pose(q).items() for s in (1, -1)]
            cam.location = pos; cam.rotation_euler = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, -1))).to_euler() if at is None else (V(at) - V(pos)).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lens; f = os.path.join(TMPD, f"{k}{len(files[k])}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files[k].append((G.name, f, lab))
            for o in made: O.remove(o)
        for o in st: O.remove(o)
    for k, fs in files.items():
        cmd = ["magick", "montage", "-font", FONT, "-pointsize", "26"]
        for t, f, lab in fs: cmd += ["-label", f"{t}\n{lab}", f]
        subprocess.run(cmd + ["-tile", f"{len(GS)}x1", "-geometry", "+6+6", os.path.join(OUT, k + ".png")], check=True)
    print("DONE solid", flush=True); os._exit(0)
# ---- wires
def outline(g, deg=21):
    E = {}; v = g[0]; key = lambda p: (round(p.x, 4), round(p.y, 4), round(p.z, 4))
    for f in g[1]:
        n = V((0, 0, 0))
        for a, b in zip(f, f[1:] + f[:1]): n += v[a].cross(v[b])
        if n.length > 1e-10:
            for a, b in zip(f, f[1:] + f[:1]): E.setdefault(tuple(sorted((key(v[a]), key(v[b])))), []).append(n.normalized())
    return [(V(a), V(b)) for (a, b), n in E.items() if len(n) == 1 or n[0].angle(n[1], 0) > math.radians(deg)]
def slice_(g, y):
    v, r = g[0], []
    for f in g[1]:
        h = [v[a].lerp(v[b], (y - v[a].y)/(v[b].y - v[a].y)) for a, b in zip(f, f[1:] + f[:1]) if (v[a].y - y)*(v[b].y - y) < 0]; r += list(zip(h[::2], h[1::2]))
    return [(a, b) for a, b in r if .3 < a.x < 3.1]
CW, CH = 640, 500; cd = (V((1.45, -3.55, -.85)) - V((5.8, 1.6, -3.3))).normalized(); cr = cd.cross(Z).normalized(); cu = cr.cross(cd)
FRONT = lambda p: (CW*.5 - (p.x - 1.35)*265, 40 + (.2 - p.z)*190 if False else 60 + (.2 - p.z)*(190))
FRONT = lambda p: (CW*.52 - (p.x - 1.35)*185, 45 + (.25 - p.z)*185)
QUART = lambda p: (CW*.5 + cr.dot(p - V((1.5, -3.6, -.8)))*165, CH*.53 - cu.dot(p - V((1.5, -3.6, -.8)))*165)
PC = {"leg": ("#111", "LEG"), "strut": ("#7a3fb0", "SLIDING STRUT"), "wheel": ("#777", "WHEEL"), "links": ("#999", None), "ram": ("#0a8a3a", "RAM"), "FLAP": ("#d62424", "SIDE DOOR"), "BIG": ("#2456d6", "WING DOOR"), "FIXED": ("#8a6d1d", "FIXED PLATE")}
STAT = {}
def static(G):
    if G.name not in STAT:
        ys = (-2.4, -3.0, -3.6, -4.2, -4.8); sl = [slice_(join(G.SKIN, G.WING), y) for y in ys]; E = []
        if G.name != "NOW":
            for hp in (G.panel, G.door):
                P = poly(hp)
                for a, b in zip(P, P[1:] + P[:1]):
                    pr = [SH.ray_cast(a.lerp(b, i/12) - Z*.6, Z)[0] or DOORS.ray_cast(a.lerp(b, i/12) - Z*.6, Z)[0] for i in range(13)]; E += [(p, r) for p, r in zip(pr, pr[1:]) if p and r and abs(p.z - r.z) < .1]
        STAT[G.name] = sl, E
    return STAT[G.name]
PCACHE = {}
def cell(svg, G, q, view, x0, y0, title, idx):
    T = FRONT if view == "f" else QUART; at = lambda p: (T(p)[0] + x0, T(p)[1] + y0)
    line = lambda es, col, w: svg.append(f'<path fill="none" stroke="{col}" stroke-width="{w}" d="' + "".join("M%.1f %.1fL%.1f %.1f" % (*at(a), *at(b)) for a, b in es) + '"/>')
    svg.append(f'<clipPath id="k{idx}"><rect x="{x0}" y="{y0}" width="{CW}" height="{CH}"/></clipPath><g clip-path="url(#k{idx})">'); sl, E = static(G)
    for i, s in enumerate(sl): line(s, "#222" if i == 2 else "#c8c8c8", 2 if i == 2 else 1.2)
    line(E, "#b0b0b0", 1.2)
    if (G.name, q) not in PCACHE: P = G.pose(q); PCACHE[G.name, q] = P, {n: outline(g) for n, g in P.items()}
    P, OL = PCACHE[G.name, q]
    for n in ("BIG", "FLAP", "FIXED"):
        if n in P: svg.append(f'<path fill="{PC[n][0]}" fill-opacity=".16" d="' + "".join("M" + "L".join("%.1f %.1f" % at(P[n][0][i]) for i in f) + "Z" for f in P[n][1]) + '"/>')
    for n in ("links", "wheel", "ram", "strut", "leg", "FIXED", "BIG", "FLAP"):
        if n in P: line(OL[n], PC[n][0], {"FLAP": 2.4, "BIG": 2.4, "FIXED": 2.2, "leg": 1.4}.get(n, 1))
    hx, hy = at(G.P); svg.append(f'<circle cx="{hx}" cy="{hy}" r="6" fill="white" stroke="#e0009a" stroke-width="3"/>')
    if view == "f": svg.append(f'<path stroke="#999" stroke-dasharray="6 5" d="M{x0} {at(V((0,0,GROUND)))[1]}h{CW}"/>')
    items = [('LEG PANEL' if n == 'FLAP' and G.name == 'NOW' else PC[n][1], PC[n][0], at(sum(P[n][0], V((0, 0, 0)))/len(P[n][0]))) for n in ("BIG", "wheel", "strut", "FLAP", "ram", "leg", "FIXED") if n in P] + [("HINGE", "#e0009a", (hx, hy))]
    L = items[:4]; R = items[4:]
    for side, it in ((0, L), (1, R)):
        for k, (s, c, p) in enumerate(it):
            tx, ty = (x0 + 10, y0 + 250 + 34*k) if not side else (x0 + CW - 10, y0 + 250 + 34*k)
            if view == "q": ty += 80
            ex = tx + (len(s)*10.6 if not side else -len(s)*10.6)
            svg.append(f'<path stroke="{c}" stroke-width="1" d="M{ex:.0f} {ty-6}L{p[0]:.1f} {p[1]:.1f}"/><circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="3" fill="{c}"/><text x="{tx}" y="{ty}" font-size="16" font-weight="bold" fill="{c}" text-anchor="{"end" if side else "start"}" stroke="white" stroke-width="4" paint-order="stroke">{s}</text>')
    svg.append(f'</g><rect x="{x0}" y="{y0}" width="{CW}" height="{CH}" fill="none" stroke="#888"/><text x="{x0+10}" y="{y0+24}" font-size="19" font-weight="bold" stroke="white" stroke-width="4" paint-order="stroke">{title}</text>')
def sheet(f, cells, rows, head):
    W, H_ = len(GS)*CW, rows*CH + 44; svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H_}" font-family="DejaVu Sans"><rect width="100%" height="100%" fill="white"/><text x="12" y="30" font-size="22" font-weight="bold">{head}</text>']
    for i, (G, q, v, c, r, t) in enumerate(cells): cell(svg, G, q, v, c*CW, 44 + r*CH, t, i)
    open(f + ".svg", "w").write("".join(svg) + "</svg>"); subprocess.run(["rsvg-convert", f + ".svg", "-o", f + ".png"], check=True)
for v, nm in (("f", "front"), ("q", "quarter")):
    f = os.path.join(TMPD, "wires_" + nm); sheet(f, [(G, q, v, c, r, f"{G.name}, {l}") for c, G in enumerate(GS) for r, (q, l) in enumerate(((0, "DOWN"), (.47, "MID-SWING"), (1, "UP")))], 3, f"Right main gear, {nm} view. Black line: skin at the leg. Grey: skin ahead and behind")
    subprocess.run(["cp", f + ".png", os.path.join(OUT, f"side_5_wires_{nm}.png")], check=True)
N = 30; phase = lambda q: "wing door opens" if q < .2 else "leg swings out and up" if q <= .76 else "side door, then wing door shut" if q < 1 else "UP"
for i in range(N + 1):
    q = i/N; sheet(os.path.join(TMPD, f"an{i:03d}"), [(G, q, v, c, r, f"{G.name}, {'front' if v == 'f' else 'three-quarter'}") for c, G in enumerate(GS) for r, v in enumerate("fq")], 2, f"Right main gear: {'DOWN' if q == 0 else phase(q)}   (raise, hold, lower)"); PCACHE.clear()
seq = [0]*10 + list(range(1, N)) + [N]*12 + list(range(N - 1, 0, -1)); lst = os.path.join(TMPD, "an.txt")
open(lst, "w").write("".join(f"file '{os.path.join(TMPD, f'an{i:03d}.png')}'\nduration 0.0833\n" for i in seq))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "fps=12,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none", "-loop", "0", os.path.join(OUT, "side_anim.gif")], check=True)
print("DONE wire", flush=True); os._exit(0)
