# Wires that blend belly A2 (v82) into the trunks and the hover vents, in two strengths beside v82. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/belly_blend_mockup.py            (NODRAW=1: checks only, NOGEAR=1: no gear checks)
# B2 is built since v83, so the options only draw right on a v82 model. NOW=1 NODRAW=1 checks the model as it stands (v83 on) instead.
# Rails across the belly: centre, crest (forks in two at the bays' joint and runs into the vent doors' seams), hinge, one new line per trunk, body corner.
# Writes out/mockup/belly_blend_{1_below,2_low_front,3_low_rear,4_slices,5_vents,6_new_gear}.png and prints CHECK, TOUCH, PANEL lines.
import sys, os, io, builtins, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
from bisect import bisect_right
PINK, BLUE, GREEN, TAN, FAN, GREY, SLATE, DARK = "#c2185b", "#5c8fc4", "#2e7d32", "#c79a3a", "#7048e8", "#9aa0a8", "#6b7a99", "#111"
def load(name, stop, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = dict(__file__=os.path.join(HERE, name)); exec(compile(s, name, "exec"), ns); return ns
P = load("belly_mockup.py", "SHAPES = [("); corner, NAMES, under = P["corner"], P["NAMES"], P["under"]
opened = load("gear_layout_mockup.py", "SKIN, (wd")["opened"]
def old(x, y, T=((0, .045), (.36, -.05), (.63, 0))):         # v82's bulge, as src/build.py had it
    x = abs(x); k = max(0.0, (4.95 - y)/3.35) if y > 1.6 else P["ease"]((y + 6.33)/1.90)
    if x >= .63: return 0.0
    (a, u), (b, v) = next(q for q in zip(T, T[1:]) if x <= q[1][0]); return k*(u + (v - u)*(x - a)/(b - a))
def lin(keys, q):                                           # keys: (y, value), y falling
    if q >= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if q >= b: return u + (v - u)*(a - q)/(a - b)
    return keys[-1][1]

# ---- v82's shut underside as a height table
VX = (.18, .353, .527, .70, .97); VENTN = [n for n in OBJ if n.startswith("vent_door")]
_shut = tree([part("body")] + [part(n, shut=True) for n in NAMES + VENTN + ["well_door1", "well_door-1"]])
GX, GY = [.01*i for i in range(166)], [-8.14 + .04*i for i in range(343)]
def _probe(x, y):                                           # the lowest of a few rays, so a 3 mm door gap is not read as a hole
    h = [q.z for dx, dy in ((0, 0), (.005, 0), (-.005, 0), (0, .006), (0, -.006)) if (q := under(_shut, max(.004, x + dx + 2e-4), y + dy + 1e-4))]
    if not h: return None
    c = under(_shut, max(.004, x + 2e-4), y + 1e-4); return c.z if c and c.z - min(h) < .009 else min(h)
_g = [[_probe(x, y) for x in GX] for y in GY]
for r in _g:
    last = -1.0
    for i, z in enumerate(r): r[i] = last = last if z is None else z
def B(x, y):
    x = min(max(abs(x), 0), 1.6499); y = min(max(y, GY[0]), GY[-1] - 1e-4); i, j = int(x/.01), int((y - GY[0])/.04); a, b = x/.01 - i, (y - GY[0])/.04 - j; j2 = min(j + 1, len(GY) - 1)
    return (_g[j][i]*(1 - a) + _g[j][i+1]*a)*(1 - b) + (_g[j2][i]*(1 - a) + _g[j2][i+1]*a)*b

# ---- the shapes
FORK, VF = -2.35, -6.47                                     # where the crest forks (the bays' joint); the vents' front points
LINE = lambda y: .70 + .053*(y - VF)                        # the new line on the trunk: parallel to the body's edge, ending on the vents' corner crease
class Shape:
    def __init__(s, ttl, crest, mid, fill, slopes): s.ttl, s.crest, s.mid, s.fill, s.slopes = ttl, crest, mid, fill, slopes
    def vent(s, y):                                         # heights at the vent doors' seams
        a = min(1, max(0, (VF - y)/1.2)); s2, s1, s0 = (p + (q - p)*a for p, q in s.slopes); z3 = B(.70, y); z2 = z3 - .173*s2; z1 = z2 - .174*s1; return z1 - .173*s0, z1, z2, z3
    def rails(s, y):                                        # [(x, z)] across, aft of the fork
        h = B(.63, y); c = h + lin(s.mid, y) if y > -7.1 else B(0, y) + (h + lin(s.mid, y) - B(0, y))
        if y <= VF: z0, z1, z2, z3 = s.vent(y); return [(0, c), (.18, z0), (.353, z1), (.527, z2), (.70, z3)]
        k = (FORK - y)/(FORK - VF); hv, V = B(.63, VF), s.vent(VF); f = lin(s.crest, FORK); u = lin(s.mid, FORK)
        z0, z1, z2 = (h + a + (b - hv - a)*k for a, b in ((u + (f - u)*.5, V[0]), (f, V[1]), (f, V[2]))); e = max(0, (-6.04 - y)/(-6.04 - VF))
        end = V[2] + (V[3] - V[2])*(.63 - .527)/.173 - hv; hh = h + end*e; r = [(0, c), (.18, z0), (.36 - .007*k, z1), (.36 + .167*k + 1e-6, z2), (.63, hh)]
        return r
    def shoulder(s, y):                                     # the new line's height, and how much of it is there
        xl = LINE(y); d = -lin(s.crest, 1.2)/.27; zl = B(LINE(1.2), 1.2); z1 = zl - s.fill*(zl - (B(.63, 1.2) + d*(LINE(1.2) - .63))); return xl, z1 + (B(.70, VF) - z1)*(1.2 - y)/(1.2 - VF), min(1, max(0, (3.05 - y)/1.75))
    def __call__(s, x, y):                                  # the change against v82
        x = abs(x)
        if y > 5.3 or y < -8.05 or x > 1.5: return 0.0
        if x <= .63 or y <= VF and x <= .70:
            front = lambda: (lambda c, m: (m + (c - m)*x/.36 if x < .36 else c*(.63 - x)/.27) - old(x, y))(lin(s.crest, y), lin(s.mid, y)) if x <= .63 else 0.0
            if y >= FORK: return front()
            r = s.rails(y); i = max(1, min(len(r) - 1, bisect_right([p[0] for p in r], x))); (a, u), (b, v) = r[i-1], r[i]; d = u + (v - u)*(x - a)/(b - a) - B(x, y)
            k = min(1, (FORK - y)/.5); d = d*k + front()*(1 - k) if k < 1 else d
            return d*(1 - min(1, max(0, (-7.6 - y)/.42)))
        if y <= VF: return 0.0
        xc = corner(y); xl, zl, k = s.shoulder(y); hh = s.rails(y)[-1][1] if y < -6.04 else B(.63, y)
        if x >= xc or k <= 0: return 0.0
        zt = hh + (zl - hh)*(x - .63)/(xl - .63) if x < xl else zl + (B(xc, y) - zl)*(x - xl)/(xc - xl); return k*(zt - B(x, y))
SUBTLE = Shape("B1 SUBTLE", [(4.95, 0), (1.55, -.05), (FORK, -.05)], [(4.95, 0), (1.55, .045), (-4.43, .047), (VF, .066), (-7.1, .095), (-7.6, .080), (-8.1, .078)], .15, ((.17, .17), (-.01, -.01), (-.19, -.19)))
STRONG = Shape("B2 STRONGER", [(5.2, 0), (3.07, -.045), (1.55, -.065), (FORK, -.065)], [(4.95, 0), (1.55, .045), (FORK, .055), (-4.43, .062), (VF, .090), (-7.1, .115), (-7.6, .095), (-8.1, .078)], .60, ((.28, .20), (.0, .0), (-.26, -.22)))

# ---- vent outlines: v82's, drawn by eye, and the new one with every end parallel to a wing edge
LEAD, TRAIL = 2.90/3.70, 1.35/3.90                          # src/wing.py: leading 38.1 degrees, trailing 19.1 degrees
OLDV = (lambda x: -6.47 - .23*abs(x - .527)/(.443 if x > .527 else .347), lambda x: -7.95 + .23*abs(x - .527)/(.443 if x > .527 else .347))
NEWV = (lambda x: -6.47 - LEAD*abs(x - .527), lambda x: -7.95 + TRAIL*abs(x - .527))
outline = lambda e: [(.18, e[1](.18)), (.527, e[1](.527)), (.97, e[1](.97)), (.97, e[0](.97)), (.527, e[0](.527)), (.18, e[0](.18))]
area = lambda e: sum((b - a)*((e[0](a) - e[1](a)) + (e[0](b) - e[1](b)))/2 for a, b in zip(VX, VX[1:]))
class Vent:                                                 # one door: skin outside, 11 mm thick, hinged as in src/vents.py
    def __init__(s, g, k, e, fn):
        xa, xb = VX[k] + .0015, VX[k+1] - .0015; z = lambda x, y: B(x, y) + (fn(x, y) if fn else 0); v = []; n = 24
        for i in range(n + 1):
            r = [];
            for x in (xa, xb): y0, y1 = e[1](x) + .0015, e[0](x) - .0015; y = y0 + (y1 - y0)*i/n; r.append(Vector((g*x, y, z(x, y))))
            sl = (r[1].z - r[0].z)/(xb - xa); up = Vector((-g*sl, 0, 1)).normalized()*.011; ins = X*g*.003*(1 if k < 2 else 1); v += [r[0], r[1], r[1] + up - ins, r[0] + up + ins]
        f = [(4*i + j, 4*i + (j+1) % 4, 4*i + 4 + (j+1) % 4, 4*i + 4 + j) for i in range(n) for j in range(4)] + [(3, 2, 1, 0), tuple(4*n + j for j in range(4))]
        s.p = Part(v, f, FAN, 1.6); s.k, s.g = k, g; j = 1 if k > 1 else 0; dz = Z*(.025 if e is NEWV and k == 0 else .015); p, q = v[j] - dz, v[4*n + j] - dz; c = sum(v, Vector())/len(v); w = (q - p).normalized()
        s.a, s.w, s.turn, s.late = p, w, ((78 if e is NEWV else 88), 88, 80, 70)[k]*min((1, -1), key=lambda u: (about(p, w, u*30) @ c).z), (.02, .06, 0, .02)[k]
    def at(s, h): return s.p.at(about(s.a, s.w, s.turn*P["ease"]((h - s.late)/.34)))
def bend_deg(z): sl = [math.degrees(math.atan2(b - a, xb - xa)) for (xa, a), (xb, b) in zip(z, z[1:])]; return [round(b - a, 1) for a, b in zip(sl, sl[1:])]

# ---- skins
def split(p, lines):                                        # points along the new creases, both sides
    bm = bmesh.new(); vs = [bm.verts.new(q) for q in p.v]
    for f in p.f:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    for (x0, y0), (x1, y1) in lines:
        lo, hi = min(y0, y1), max(y0, y1); d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        for g in (1, -1):
            no = Vector((d.y, -g*d.x, 0)); co = Vector((g*x0, y0, 0)); fs = [f for f in bm.faces if (c := f.calc_center_median()).z < -.4 and lo - .02 < c.y < hi + .02 and abs(c.x) < 1.45]
            fs = [f for f in fs if min(q := [(v.co - co).dot(no) for v in f.verts]) < -1e-5 and max(q) > 1e-5]
            bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-5, plane_co=co, plane_no=no)
    bm.verts.index_update(); return Part([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], p.col, p.wide, p.sharp, p.hide)
def off(p, o): q = Vector((abs(p.x), p.y)); return min((q - (A := Vector(a)) - (D := Vector(b) - A)*max(0, min(1, (q - A).dot(D)/D.length_squared))).length for a, b in zip(o, o[1:] + o[:1]))
O_OLD, O_NEW = outline(OLDV), outline(NEWV)
def ghost(a, b):                                            # v82's vent openings, now closed skin
    m = (a + b)/2; return -8.02 < m.y < -6.4 and m.z < -.4 and .17 < abs(m.x) < .99 and off(m, O_NEW) > .0025
def plug():                                                 # v82's vent openings closed again, before the new ones are cut
    v, f = [], []; n, m = 26, 52
    for g in (1, -1):
        for i in range(n):
            for j in range(m):
                xs = (.18 + .79*i/n, .18 + .79*(i+1)/n); q = [(x, OLDV[1](x) + (OLDV[0](x) - OLDV[1](x))*t) for x, t in ((xs[0], j/m), (xs[1], j/m), (xs[1], (j+1)/m), (xs[0], (j+1)/m))]
                if g > 0: q = q[::-1]
                f.append(tuple(range(len(v), len(v) + 4))); v += [Vector((g*x, y, B(x, y))) for x, y in q]
    return Part(v, f, GREY)
CUTS = [((.36, 5.3), (.36, FORK)), ((.36, FORK), (.353, VF)), ((.36, FORK), (.527, VF)), ((LINE(3.05), 3.05), (LINE(VF), VF)), ((.18, FORK), (.18, VF)), ((.63, -6.0), (.63, VF)), ((.18, VF), (.18, -8.05)), ((.353, VF), (.353, -8.05)), ((.527, VF), (.527, -8.05)), ((.70, VF), (.70, -8.05))]
CUTS += [((-1.4, y), (1.4, y)) for y in (3.05, 1.55, 1.3, FORK, -4.43, -6.04, VF, -7.1, -7.6)]
def ycuts(p):                                               # the stations where a rail bends: split() keeps a strip in y, so these go one by one
    return split(p, [c for c in CUTS])
RAW0 = {n: part(n, FAN if "fan" in n else TAN, 1.5, shut=True) for n in NAMES}; BODY0 = part("body", GREY)
def skin_new():
    n = plug(); s, _ = opened([BODY0, n], [O_NEW]); q = s.f; s = Part(s.v, q, GREY, 1.0, hide=ghost); return ycuts(s)
class Belly:
    def __init__(s, fn, ends, body, raw):
        s.fn, s.ends, s.ttl = fn, ends, fn.ttl if fn else "v82 (now)"; s.mask = [abs(v.x) < 1.5 and v.z < -.4 and abs(v.z - B(v.x, v.y)) < .012 for v in body.v]; s.raw, s.flat = raw, body
        up = lambda v: v + Z*(fn(v.x, v.y) if fn else 0); s.body = Part([up(v) if k else v for v, k in zip(body.v, s.mask)], body.f, GREY, 1.0, hide=body.hide)
        s.door = {n: Part([up(v) for v in p.v], p.f, p.col, p.wide) for n, p in raw.items()}; s.vents = [Vent(g, k, ends, fn) for g in (1, -1) for k in range(4)]; s.shut = [v.p for v in s.vents]; s.all = [s.body] + list(s.door.values()) + s.shut
    z = lambda s, x, y: B(x, y) + (s.fn(x, y) if s.fn else 0)
    def swung(s, n, deg):
        p = s.door[n]; g = 1 if max(v.x for v in p.v) > .3 else -1; e = [v for v in p.v if abs(abs(v.x) - .63) < .02]; ya, yb = min(v.y for v in e), max(v.y for v in e)
        at = lambda y: Vector((g*.63, y, min(v.z for v in e if abs(v.y - y) < .12))); a, b = at(ya + .05), at(yb - .05); return p.at(about(a, (b - a).normalized(), -g*deg))
if os.environ.get("NOW"): ALL = [V82 := Belly(None, NEWV, BODY0, RAW0)]; V82.ttl = "the model now"
else: _nb = skin_new(); _nr = {n: ycuts(p) for n, p in RAW0.items()}; V82, SUB, STR = ALL = [Belly(None, OLDV, BODY0, RAW0), Belly(SUBTLE, NEWV, _nb, _nr), Belly(STRONG, NEWV, _nb, _nr)]
print("CHECK wing edges: leading %.1f, trailing %.1f degrees | vent ends v82 fore %.1f / %.1f degrees (inner / outer half)" % (math.degrees(math.atan(LEAD)), math.degrees(math.atan(TRAIL)), math.degrees(math.atan(.23/.347)), math.degrees(math.atan(.23/.443))), "| vent area a side: v82 %.3f, new %.3f m2" % (area(OLDV), area(NEWV)))

# ---- checks
BAYN = [n for n in NAMES if n.startswith("bay_door")]; MBAY = [part(n) for n in OBJ if re.match("missile_(front|rear)", n)]; pts = lambda p: list(p.v) + [p.v[a].lerp(p.v[b], i/8) for a, b in p.edges() for i in range(1, 8)]
SHELL = re.compile(r"body$|bay_door_(front|rear)|fan_door_[LR]|well_door|vent_door|.*seal|fan_duct_rim|vent_vane|fan_duct_vent|.*__seal|fan_duct_bay_(front|rear)|fan_duct_bay_well"); REBUILT = re.compile(r"vent_vane|fan_duct_vent|.*seal|fan_duct_rim|fan_duct_bay_(front|rear)|fan_duct_bay_well")
FIXO = {n: tree([part(n, shut=n.startswith("bay_door_side"))]) for n in OBJ if not SHELL.match(n)}
def side_door(n):
    p = part(n, TAN, 1.6, shut=True); zs = [v.z for v in p.v]; z = min(zs) if "_low" in n else max(zs); e = sorted((v for v in p.v if abs(v.z - z) < .012), key=lambda v: v.y); a, c = e[0], sum(p.v, Vector())/len(p.v)
    ax = (e[-1] - a).normalized(); sg = max((1, -1), key=lambda g: abs((about(a, ax, g*30) @ c).x)); return lambda t: p.at(about(a, ax, sg*95*t))
SDOOR = [side_door(n) for n in OBJ if n.startswith("bay_door_side")]
def touch(ps, wy, r):                                       # degrees nose up until a point meets the ground, rolling on the wheels
    lo, hi = 0.0, math.radians(40)
    for _ in range(40):
        t = (lo + hi)/2; ok = min(r - ((GROUND + r - p.z)*math.cos(t) + (wy - p.y)*math.sin(t)) for p in ps) > 0; lo, hi = (t, hi) if ok else (lo, t)
    return math.degrees(lo)
def check(b):
    r = {}; bt, vt = tree([b.body]), tree(b.shut); shell = tree(b.all); r["fixed parts"] = {n: len(shell.overlap(t)) for n, t in FIXO.items() if shell.overlap(t)}
    mt = tree(MBAY); fixed = tree(b.shut + [d(1) for d in SDOOR]); c = dict(body=0, missiles=0, side_vent=0); near = 9; lo = 9; pair = 0
    for k in range(1, 13):
        for n in BAYN:
            p = b.swung(n, 92*k/12); t = tree([p]); c["body"] += len(t.overlap(bt)); c["missiles"] += len(t.overlap(mt)); c["side_vent"] += len(t.overlap(fixed))
            if not n.endswith("-1"): pair = max(pair, -min(v.x for v in p.v))
            if k == 12: lo = min(lo, min(v.z for v in p.v))
    dt = tree([b.door[n] for n in BAYN]); r["bay doors hit"] = c; r["bay door past centre mm"] = round(pair*1000, 1); r["open bay door over ground cm"] = round((lo - GROUND)*100, 1); r["shut doors to bay missiles cm"] = round(min(dt.find_nearest(v)[3] for p in MBAY for v in p.v)*100, 1)
    r["side doors half/open vs body"] = [sum(len(tree([d(h)]).overlap(bt)) for d in SDOOR) for h in (.3, .6, 1)]; r["lowest belly over ground cm"] = round((min(v.z for p in b.all for v in p.v) - GROUND)*100, 1)
    v = {}; ob = {"nozzles": tree([part(n) for n in OBJ if re.match(r"keel|lip_hinge_low|hood|lip-?1|lip_plate", n)]), "open rear bay doors": tree([b.swung(n, 92) for n in BAYN if "rear" in n]), "shut rear bay doors": tree([b.door[n] for n in BAYN if "rear" in n]), "ramps": tree([part(n) for n in OBJ if n.startswith("vent_ramp")]), "gear": tree([part(n) for n in OBJ if re.match("VTOL|gear_", n)])}
    for i in range(1, 21):
        h = .4*i/20; ts = [(d, tree([d.at(h)])) for d in b.vents]
        for j, (d, t) in enumerate(ts):
            for e, u in ts[j+1:]:
                if (m := len(t.overlap(u))): v.setdefault(f"door {d.k} / {e.k}", []).append((i, m))
            if i in (6, 13, 20) and d.g > 0 and d.k < 2 and os.environ.get("WHERE"): print("WHERE", b.ttl, i, [tuple(round(q, 3) for q in sum((b.body.v[w] for w in b.body.f[f]), Vector())/len(b.body.f[f])) for _, f in t.overlap(bt)][:14])
            if i > 3 and (m := len(t.overlap(bt))): v.setdefault(f"door {d.k} / skin", []).append((i, m))
            for q, u in ob.items():
                if (m := len(t.overlap(u))): v.setdefault(f"door {d.k} / {q}", []).append((i, m))
    r["vent door swing (step of 20, faces)"] = {k: (len(q), max(m for _, m in q), q[0][0]) for k, q in v.items()} or "no hits"
    op = [q for d in b.vents for q in pts(d.at(1))]; r["TOUCH deg"] = {"in-game wheels": round(touch(op, -3.5, .34), 2), "new gear": round(touch(op, -3.6, .368), 2), "skin only": round(touch([q for q in b.body.v if q.y < -5], -3.5, .34), 2)}
    r["skin to duct floor cm"] = round(100*min(-.465 - b.z(x, y) for x in (.25, .353, .527, .70, .9) for y in (-6.75, -6.9, -7.1, -7.3, -7.5, -7.7)), 1)
    r["door creases .353/.527/.70 deg"] = {y: bend_deg([(x, b.z(x, y)) for x in (.18, .353, .527, .70, .93)]) for y in (-6.85, -7.4)}
    r["valley cm"] = {y: round(100*(b.z(0, y) - min(b.z(.01*i, y) for i in range(63))), 1) for y in (3.5, 2.2, -.5, -4, -5.5, -6.2, -6.6, -7.2)}
    if b.fn:
        r["new line: lower than v82 cm"] = {y: round(-100*b.fn(LINE(y), y), 1) for y in (2.5, 1.5, 0, -2, -3.5, -5, -6)}
        w = [(y, b.z(LINE(y), y)) for y in [1.2 - .1*i for i in range(73)]]; m = [abs(z - (w[0][1] + (w[-1][1] - w[0][1])*(y - w[0][0])/(w[-1][0] - w[0][0]))) for y, z in w]; r["new line: off a straight line in height, mm"] = round(max(m)*1000)
        q = [abs(b.fn(.6301, y)) for y in [2.9 - .05*i for i in range(178)]]; r["hinge edges moved mm"] = round(max(q)*1000, 1)
    r["section bends deg: ridge, hinge strip, line"] = {y: bend_deg([(x, b.z(x, y)) for x in (0, .36, .63, .665 if not b.fn else LINE(y), corner(y))]) for y in (0, -3.5)}; r["max move cm"] = b.fn and [round(100*f(b.fn(.02*i, -.05*j + 5) for i in range(70) for j in range(262)), 1) for f in (min, max)]; return r
for b in ALL:
    r = check(b); F0 = r["fixed parts"] if b is V82 else F0; r["fixed parts"] = {k: (F0.get(k, 0), q) for k, q in r["fixed parts"].items() if q > F0.get(k, 0)} or "nothing new"
    print("CHECK ==", b.ttl); [print("CHECK   ", k, ":", q) for k, q in r.items()]

# ---- the new gear with its leg panel, its openings cut from each belly: runs tools/gear_legpanel_mockup.py with the belly swapped
_open = builtins.open
def geared(b):
    builtins.BLEND = (b.fn or (lambda x, y: 0.0), b.flat, b.raw, b.mask)
    def swap(f, *a, **k):
        if not str(f).endswith("belly_a_mockup.py"): return _open(f, *a, **k)
        s = _open(f).read()
        for x, y in (('XS = (.25, .36, .45, FLAT)', 'SHAPES = [("v82", None, ()), ("-", None, ()), ("A2", BLEND[0], ()), ("-", None, ())]; XS = (.25, .36, .45, FLAT)'), ('BODY = creased(part("body")); RAW = {n: creased(part(n, FAN if "fan" in n else TAN, 1.5, shut=True)) for n in NAMES}', 'BODY = BLEND[1]; RAW = BLEND[2]'), ('for v in BODY.v]\n', 'for v in ()] or BLEND[3]\n')):
            assert x in s, x; s = s.replace(x, y, 1)
        return io.StringIO(s)
    builtins.open = swap; print("PANEL ==", b.ttl)
    try: return load("gear_legpanel_mockup.py", 'if os.environ.get("NODRAW")')
    finally: builtins.open = _open
GEAR = {} if os.environ.get("NOGEAR") else {b.ttl: geared(b) for b in ALL}
if os.environ.get("NODRAW"): sys.exit(0)

# ---- drawing
SIDES, WELL, REST = P["SIDE"], P["WELL"], P["REST"]
def creases(v, b, t, wide=2.6):
    ln = lambda f, y0, y1, c: v.poly([Vector((g*f(y := y0 + (y1 - y0)*i/120), y, b.z(f(y), y) - .002)) for i in range(121)], c, wide, t)
    for g in (1, -1):
        if b.fn: ln(lambda y: .36, 4.9, FORK, PINK); ln(lambda y: .36 - .007*(FORK - y)/(FORK - VF), FORK, VF, PINK); ln(lambda y: .36 + .167*(FORK - y)/(FORK - VF), FORK, VF, PINK); ln(LINE, 2.9, VF, GREEN)
        else: ln(lambda y: .36, 4.9, -6.0, PINK); ln(lambda y: .667, 2.9, -6.45, GREEN)
def slices(v, b, t, step=.5):
    s = tree(b.all + WELL)
    for i in range(int(12.4/step)):
        y = 4.75 - step*i; run = [h for j in range(-81, 82) if (h := under(s, .02*j + 1e-3, y)) and h.z < -.42]
        for p, q in zip(run, run[1:]):
            if (q - p).length < .10: v.seg(p, q, BLUE, 1.5, t, step=.02)
def scene(v, b, cuts=.5): solid = b.all + SIDES + WELL + REST; t = tree(solid); v.draw(solid, solid); cuts and slices(v, b, t, cuts); creases(v, b, t)
KEY = "Pink = ridge.  Green = where the belly meets the trunk (new: one straight line a side).  Blue = slices.  Tan = bay and nose doors.  Purple = fan doors and hover vents."
S = Sheet(2400, 2360, "Belly blend: from straight below (nose right)", KEY)
for i, b in enumerate(ALL):
    y0 = 125 + 740*i; v = View(S, -Z, X, (0, -1.5, 0), (1200, y0 + 385), 172, (20, y0 + 45, 2380, y0 + 730)); scene(v, b, 0); S.text(40, y0 + 32, b.ttl, bold=True, size=32)
S.save("belly_blend_1_below")
for f, ttl, eye, mid, k in (("belly_blend_2_low_front", "from low in front", (.34, .86, -.42), (0, -.4, -.95), 300), ("belly_blend_3_low_rear", "from low behind", (.30, -.80, -.55), (0, -5.6, -.95), 290)):
    S = Sheet(2400, 2720, "Belly blend: " + ttl, KEY)
    for i, b in enumerate(ALL):
        y0 = 125 + 860*i; v = View(S, eye, Z, mid, (1200, y0 + 450), k, (20, y0 + 45, 2380, y0 + 850)); scene(v, b, .33); S.text(40, y0 + 32, b.ttl, bold=True, size=32)
    S.save(f)
MISS = [part(n, SLATE) for n in OBJ if n.startswith("missile")]
S = Sheet(2700, 2560, "Belly blend: slices across the jet (from the front)", "Left = v82.  Middle = B1 subtle.  Right = B2 stronger; v82 dashed.  Black = skin.  Tan = doors.  Purple = vent doors.  Slate = missiles.  Green dot = the new line.  True proportions.")
for j, (y, lab) in enumerate(((2.2, "Lift fan"), (0, "Front bay"), (-3.5, "Rear bay, new main gear"), (-5.6, "Rear bay, aft part"), (-6.38, "Between bay and vents (the red patch)"), (-7.0, "Vents"))):
    y0 = 130 + 400*j; S.text(40, y0 + 34, lab, bold=True, size=28)
    for i, b in enumerate(ALL):
        x0 = 20 + 888*i; v = View(S, Y, Z, (0, y, -.86), (x0 + 444, y0 + 215), 300, (x0, y0 + 45, x0 + 880, y0 + 390))
        if b.fn:
            for q in cut_lines([V82.body] + list(V82.door.values()) + V82.shut, (0, y, 0), Y):
                if max(p.z for p in q) < -.4: v.seg(*q, "#e08a8a", 1.8, dash="6 5")
        for ps, c, w in (([b.body] + SIDES + WELL, DARK, 3), (list(b.door.values()), "#c98a12", 3), (b.shut, FAN, 3), (MISS, SLATE, 1.5)):
            for q in cut_lines(ps, (0, y, 0), Y): v.seg(*q, c, w)
        if b.fn and y > VF:
            for g in (1, -1): p = v.px(Vector((g*LINE(y), y, b.z(LINE(y), y)))); S.b.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="7" fill="{GREEN}"/>')
S.save("belly_blend_4_slices")
S = Sheet(2700, 2330, "Belly blend: hover vents", "Top = from below, doors shut; green = lines parallel to the wing's leading and trailing edges.  Bottom = doors open, from low behind.")
for i, b in enumerate(ALL):
    x0 = 20 + 888*i; S.text(x0 + 10, 160, b.ttl, bold=True, size=32); v = View(S, -Z, Y, (0, -6.95, 0), (x0 + 444, 640), 385, (x0, 180, x0 + 875, 1130)); solid = b.all + SIDES + WELL + REST; t = tree(solid); v.draw(solid, solid); creases(v, b, t)
    for g in (1, -1):
        for y0, s in ((-6.47, -LEAD), (-7.95, TRAIL)):
            for d in (-1, 1): L = .47 if d > 0 else .37; v.seg(Vector((g*.527, y0, -1.3)), Vector((g*(.527 + d*L), y0 + s*L, -1.3)), GREEN, 2.0, dash="9 6")
    v = View(S, (.45, -.72, -.50), Z, (0, -7.0, -1.0), (x0 + 444, 1730), 365, (x0, 1190, x0 + 875, 2310)); solid = [b.body] + list(b.door.values()) + [d.at(1) for d in b.vents] + REST + WELL; t = tree(solid); v.draw(solid, solid); creases(v, b, t)
S.save("belly_blend_5_vents")
if GEAR:
    S = Sheet(2700, 2160, "Belly blend with the new gear", "Top = gear folded, from below.  Bottom = gear down.  Pink = gear and ridge.  Green = leg panel and the belly's line.  Orange = body doors.")
    for i, b in enumerate(ALL):
        N = GEAR[b.ttl]; sk = N["SKIN"]; h0 = sk.hide; sk = Part(sk.v, sk.f, GREY, 1.0, hide=(lambda a, c, h=h0: h and h(a, c) or b.fn is not None and ghost(a, c))); x0 = 20 + 888*i; S.text(x0 + 10, 160, b.ttl, bold=True, size=32); d = list(b.door.values()) + b.shut
        for (eye, up, mid, at, k, box), down in ((((0, 0, -1), Y, (0, -4.1, 0), (x0 + 444, 640), 215, (x0, 180, x0 + 875, 1100)), 0), (((.5, .72, -.45), Z, (.3, -3.4, -1.0), (x0 + 444, 1640), 190, (x0, 1150, x0 + 875, 2140)), 1)):
            v = View(S, eye, up, mid, at, k, box); g = both([N["big"](0), N["small"](down), N["panel"](0) if down else style(N["PANEL"], GREEN, 2.2)] + (N["main_leg"](PINK, 0) if down else [])); solid = [sk] + d + SIDES + REST + g; t = tree(solid); v.draw(solid, solid); creases(v, b, t, 2.0)
    S.save("belly_blend_6_new_gear")
