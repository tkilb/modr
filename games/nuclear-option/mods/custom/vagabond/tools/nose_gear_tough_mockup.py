# Wires and fold check of three tougher nose legs beside today's plan and the main leg. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/nose_gear_tough_mockup.py       (NODRAW=1: checks only; NOCHECK=1: drawings only)
# Uses the leg, doors, timeline and shell of tools/gear_retract_mockup.py; hinge, fold angle and main gear are untouched.
# T is option B trimmed: single brace, no part thicker than its match on the main leg. ONLY=T: check that one; TRIM=1: draw its sheet only.
# Writes out/mockup/nose_tough_{1_down,2_folded,3_jet,4_trim}.png.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
NOCHK, NODR = os.environ.get("NOCHECK"), os.environ.get("NODRAW"); T = os.path.join(HERE, "gear_retract_mockup.py"); s = open(T).read()
L = dict(__name__="lib", __file__=T); exec(compile(s[:s.index("if NODRAW or __name__")], T, "exec"), L); globals().update({k: v for k, v in L.items() if not k.startswith("__")})
STEPS = int(os.environ.get("STEPS", 100)); wheel = G["wheel"]; BR = (.653, .212)      # the Brawler nose wheel, full size
V3 = lambda x, y, z: Vector((x, y, z))

# ---- shapes
def slab(a, b, side, w0, t0, w1, t1, col, wide=1.3):         # flat forging from a to b; w along side, t across it
    d = (b - a).normalized(); s_ = (side - d*side.dot(d)).normalized(); n = d.cross(s_)
    q = lambda c, w, t: [c + s_*i*w/2 + n*j*t/2 for i, j in ((1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6), (-.6, -1), (.6, -1), (1, -.6))]
    return loft([q(a, w0, t0), q(b, w1, t1)], col, wide, sharp=40)
def elbow(a, b, l1, l2, sg):                                 # the knee of two links in the y-z plane; sg keeps it on one side of the line a-b
    d = Vector((0, b.y - a.y, b.z - a.z)); s_ = d.length; u = d/s_; k = (l1*l1 - l2*l2 + s_*s_)/(2*s_); return a + u*k + X.cross(u)*sg*math.sqrt(max(0, l1*l1 - k*k))
def scissors(a, b, half, col, slim=False):                               # torque links behind the strut
    e = elbow(a, b, half, half, 1); e = e if e.y < min(a.y, b.y) else elbow(a, b, half, half, -1)
    if slim: return [slab(a, e, X, .075, .026, .032, .020, col), slab(b, e, X, .075, .026, .032, .020, col), tube(e - X*.021, e + X*.021, .014, col, 1.1, n=8)]
    return [slab(a, e, X, .10, .034, .05, .026, col), slab(b, e, X, .10, .034, .05, .026, col), tube(e - X*.035, e + X*.035, .018, col, 1.1, n=8)]
def brace(o, col, t):                                        # twin folding drag brace, one link each side of the strut
    a, b = nturn(t) @ o["att"], o["B"]; e = elbow(a, b, o["l1"], o["l2"], o["sg"]); bx, r = o["bx"], o["br"]; ps = []
    if o.get("trim"): return [tube(a, e, r, col, 1.3, n=10), tube(e, b, r, col, 1.3, n=10)], [tube(q - X*w, q + X*w, .017, col, 1.1, n=8) for q, w in ((e, .038), (b, .06), (a, .038))]
    for g in (1, -1): ps += [tube(a + X*g*bx, e + X*g*bx, r, col, 1.3, n=8), tube(e + X*g*bx, b + X*g*bx, r, col, 1.3, n=8)]
    return ps, [tube(e - X*(bx + r), e + X*(bx + r), .020, col, 1.1, n=8), tube(b - X*(bx + r), b + X*(bx + r), .024, col, 1.1, n=8)]
def guard(hub, r, w, a0, a1, col):                           # mud and stone guard: a curved plate behind the tyre with turned-down edges
    n = 12; rows = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0)*i/n); d = V3(0, math.cos(a), math.sin(a)); h = w/2 + .012
        rows.append([hub + d*(r + e) + X*x for e, x in ((-.015, -h - .012), (.038, -h - .006), (.038, h + .006), (-.015, h + .012), (-.015, h + .004), (.028, h - .002), (.028, -h + .002), (-.015, -h - .004))])
    return loft(rows, col, 1.5, sharp=25)

def fork_leg(o, col, t, ext):                                # straight oleo leg with a two-sided fork (A, B)
    r, w = o["r"], o["w"]; hub = V3(0, NP.y, GROUND + r - ext); nk = V3(0, NP.y, -1.17); cr = hub + Z*(r + .055); p = {}
    if o.get("trim"): return trim_leg(o, col, t, hub, nk, cr)
    p["trunnion"] = [tube(NP - X*.165, NP + X*.165, .055, col)]
    p["sleeve"] = [tube(NP + Z*.02, nk, .082, col), tube(nk + Z*.07, nk - Z*.025, .098, col), tube(o["att"].copy() + Z*.04 - Y*(o["att"].y - NP.y), o["att"] - Z*.04 - Y*(o["att"].y - NP.y), .094, col, 1.2)] + [tube(NP + X*g*.14, V3(g*.05, NP.y, -.98), .026, col, 1.2, n=8) for g in (1, -1)]
    p["piston"] = [tube(nk, cr, .058, col)]
    p["fork"] = [slab(cr - X*(w/2 + .032), cr + X*(w/2 + .032), Y, .13, .07, .13, .07, col)] + [slab(cr + X*g*(w/2 + .024) + Z*.02, hub + X*g*(w/2 + .024) - Z*.03, Y, .125, .026, .075, .026, col, 1.5) for g in (1, -1)]
    p["axle"] = [tube(hub - X*(w/2 + .042), hub + X*(w/2 + .042), .030, col, 1.2)]
    p["links"] = scissors(nk + V3(0, -.10, .03), cr + V3(0, -.07, .03), o["half"], col); p["wheel"] = wheel(hub, X, r, w, col)
    p["lights"] = [tube(V3(g*.062, NP.y + .10, -1.10), V3(g*.062, NP.y + .15, -1.10), .042, col, 1.2) for g in (1, -1)]
    if o.get("guard"): p["guard"] = [guard(hub, r, w, 106, 200, col)] + [tube(hub + X*g*(w/2 + .018), hub + V3(g*(w/2 + .018), (r + .02)*math.cos(math.radians(a)), (r + .02)*math.sin(math.radians(a))), .008, col, 1.0, n=6) for g in (1, -1) for a in (150, 185)]
    return finish(o, p, col, t)
def trim_leg(o, col, t, hub, nk, cr):                        # B trimmed: no part of the leg thicker than its match on the main leg (.068 leg, .080 collar, .046 piston, .058 pivot, .032 stay)
    r, w = o["r"], o["w"]; p = {}; ax = w/2 + .023
    p["trunnion"] = [tube(NP - X*.15, NP + X*.15, .045, col)]; p["sleeve"] = [tube(NP, nk, .058, col), tube(nk + Z*.05, nk - Z*.025, .070, col)]; p["piston"] = [tube(nk, cr, .043, col)]
    p["eye"] = [slab(V3(0, NP.y + .04, o["att"].z), o["att"] + Y*.012, Z, .10, .05, .05, .04, col, 1.2)]
    p["fork"] = [slab(cr - X*(w/2 + .030), cr + X*(w/2 + .030), Y, .10, .055, .10, .055, col)] + [slab(cr + X*g*ax + Z*.01, hub + X*g*ax - Z*.03, Y, .098, .022, .062, .022, col, 1.5) for g in (1, -1)]
    p["axle"] = [tube(hub - X*(ax + .017), hub + X*(ax + .017), .026, col, 1.2)]; p["wheel"] = wheel(hub, X, r, w, col)
    if o.get("links", True): p["links"] = scissors(nk + V3(0, -.072, .0), cr + V3(0, -.055, .03), o["half"], col, True)
    p["lights"] = [tube(V3(0, NP.y + .070, -1.150), V3(0, NP.y + .120, -1.150), .040, col, 1.2)]
    p["guard"] = [guard(hub, r, w, o["g0"], 200, col)] + [tube(hub + X*g*(w/2 + .018), hub + V3(g*(w/2 + .018), (r + .02)*math.cos(math.radians(a)), (r + .02)*math.sin(math.radians(a))), .008, col, 1.0, n=6) for g in (1, -1) for a in (150, 185)]
    return finish(o, p, col, t)
PV, AH = V3(0, 3.60, -1.45), V3(0, 3.33, 0)                  # C: arm pivot at the foot of the leg; where the axle stands
def arm_leg(o, col, t, ext):                                 # leg raked forward, wheel on an arm that trails behind its foot (C)
    r, w = o["r"], o["w"]; h0 = V3(0, AH.y, GROUND + r); l = (h0 - PV).length; dz = PV.z - (h0.z - ext); hub = V3(0, PV.y - math.sqrt(l*l - dz*dz), h0.z - ext); d = (PV - NP).normalized(); at = lambda k: NP + d*k; p = {}
    p["trunnion"] = [tube(NP - X*.165, NP + X*.165, .055, col)]; f = Y - d*Y.dot(d)
    p["sleeve"] = [tube(NP - d*.02, at(.62), .082, col), tube(at(.56), at(.64), .098, col), tube(at(.62), PV - d*.03, .066, col, r2=.060), tube(at(o["k"] - .04), at(o["k"] + .04), .094, col, 1.2)] + [tube(NP + X*g*.14, at(.36) + X*g*.05, .026, col, 1.2, n=8) for g in (1, -1)]
    ax = w/2 + .026; p["axle"] = [tube(hub - X*(ax + .022), hub + X*(ax + .022), .030, col, 1.2)]; p["pivot"] = [tube(PV - X*(ax + .018), PV + X*(ax + .018), .048, col, 1.3)]
    u = (hub - PV).normalized(); n = u.cross(X)
    p["arm"] = [slab(PV + X*g*ax - u*.04, hub + X*g*ax + u*.035, n, .115, .026, .075, .026, col, 1.5) for g in (1, -1)]
    lo, up = PV.lerp(hub, .62), at(.50) - f.normalized()*.07; p["shock"] = []
    for g in (1, -1): a, b = up + X*g*.113, lo + X*g*(ax + .004) + Z*.055; m = a.lerp(b, .55); p["shock"] += [tube(a, m, .030, col, 1.3, n=10), tube(m, b, .017, col, 1.2, n=8)]
    p["lug"] = [tube(up - X*.135, up + X*.135, .020, col, 1.1, n=8), slab(at(.50), up, X, .10, .05, .08, .04, col)]
    p["wheel"] = wheel(hub, X, r, w, col); q = at(.68) + f.normalized()*.09; p["lights"] = [tube(q + X*g*.062, q + X*g*.062 + Y*.05, .042, col, 1.2) for g in (1, -1)]
    return finish(o, p, col, t)
def finish(o, p, col, t):
    p = {k: [q.at(nturn(t)) for q in v] for k, v in p.items()}; p["brace"], p["brace pins"] = brace(o, col, t); p["brace pins"] += [] if o.get("trim") else [tube(o["att"] - X*(o["bx"] + .03), o["att"] + X*(o["bx"] + .03), .024, col, 1.1, n=8).at(nturn(t))]; return p
def option(name, fn, scale, att, B_, ratio, sg, doors=98, **k):
    o = dict(name=name, fn=fn, r=BR[0]*scale/2, w=BR[1]*scale, scale=scale, att=att, B=B_, sg=sg, doors=doors, br=.024, **{"bx": .122, **k})
    sp = [(nturn(i/200) @ att - B_).length for i in range(201)]; o["span"] = (min(sp), max(sp)); m = max(sp) + .004; o["l1"], o["l2"] = m*ratio, m*(1 - ratio); assert min(sp) > abs(o["l1"] - o["l2"]) + .005, (name, min(sp), o["l1"], o["l2"]); return o
half = lambda r, dr=.10: ((-1.14) - (GROUND + r + r + .055 + .03) + dr)/2 + .012
E_ = lambda k, d: float(os.environ.get(k, d)); BA = V3(0, E_("BY", 3.95), E_("BZ", -.27)); RAT, SG = E_("RAT", .42), E_("SG", 1); u_ = (PV - NP).normalized()
OPT = [option("A", fork_leg, .77, V3(0, NP.y + .05, NP.z - .44), BA, RAT, SG, half=half(BR[0]*.77/2)),
       option("B", fork_leg, .85, V3(0, NP.y + .05, NP.z - .44), BA, RAT, SG, doors=125, half=half(BR[0]*.85/2), guard=True),
       option("C", arm_leg, .85, NP + u_*.46, BA, RAT, SG, doors=125, k=.46, bx=.130)]
half2 = lambda r: ((-1.17) - (GROUND + r + r + .055 + .03) + .10)/2 + .010
def trimmed(doors=E_("TDOOR", 115), g0=E_("G0", 106), links=os.environ.get("LINKS", "1") == "1"):
    return option("T", fork_leg, .85, V3(0, NP.y + .090, NP.z - E_("TA", .30)), V3(0, E_("TY", 4.00), E_("TZ", -.46)), E_("TR", .4), 1, doors=doors, trim=True, half=half2(BR[0]*.85/2), g0=g0, links=links)
OPT.append(trimmed())
def pose(o, q, col=PINK): a = state(q); return o["fn"](o, col, a["n"], a["next"]), nose_doors(a["nd"]*o["doors"]/98)
mid = lambda b: ((b[0] + b[2])/2, (b[1] + b[3])/2); NWALL = [part(n) for n in OBJ if re.match(r"fan_duct_bay_wellnose(roof)?-?1$", n)]; DUCT = [part("fan_duct")]
def slice_(v, co, no, lots):
    for c, w, q in lots:
        for a in cut_lines(q, co, no): v.seg(*a, c, w)
def at_t(x):                                                 # the timeline point where the nose leg has swung x
    lo, hi = SEQ["Nose leg swings up"]
    for _ in range(40): m = (lo + hi)/2; lo, hi = (m, hi) if ramp(m, "Nose leg swings up") < x else (lo, m)
    return lo
flat = lambda p: [q for v in p.values() for q in v]

# ---- checks
SELF = [("wheel", ("sleeve", "piston", "links", "brace", "brace pins", "guard", "lights", "fork", "arm", "shock", "lug", "pivot", "trunnion")), ("brace", ("sleeve", "piston", "lights", "links", "trunnion", "fork", "guard", "shock", "lug", "arm", "pivot")),
        ("brace pins", ("lights", "links", "trunnion", "fork", "guard", "shock", "arm")), ("guard", ("links", "sleeve", "piston", "lights")), ("links", ("lights", "trunnion")), ("shock", ("sleeve", "lights", "pivot"))]
def near2(a, b): ta, tb = tree(a), tree(b); return 0.0 if ta.overlap(tb) else min(min(tb.find_nearest(v)[3] for p in a for v in pts(p, 5)), min(ta.find_nearest(v)[3] for p in b for v in pts(p, 5)))
def low(d, k, m, q):
    if k not in d or m < d[k][0]: d[k] = (m, q)
def check(o):
    fx, se, st, sq = {}, {}, {}, {}; show = lambda d, lim=.06: [f"{' / '.join(k)} {'HIT' if m == 0 else '%.1f cm' % (m*100)} at {q}" for k, (m, q) in sorted(d.items(), key=lambda z: z[1][0]) if m < lim]
    for i in range(STEPS + 1):
        q = i/STEPS; p, d = pose(o, q); td = tree(d); at = f"{q:.0%}"
        for g, ps in p.items():
            tg = tree(ps)
            for f, ft in FT.items():
                if ft.overlap(tg): low(fx, (g, f), 0.0, at)
                elif i % 2 == 0: low(fx, (g, f), dist(ps, f, tg), at)
            low(fx, (g, "nose doors"), near2(ps, d), at)
        if i % 2 == 0:
            for a, bs in SELF:
                for b in bs:
                    if a in p and b in p: low(se, (a, b), near2(p[a], p[b]), at)
        for f, ft in FT.items():
            if ft.overlap(td): low(fx, ("doors", f), 0.0, at)
    # on the ground: strut from standing to 8 cm squashed, and the wheel steered up to 60 degrees each way
    TURN = ("fork", "axle", "links", "wheel", "guard", "arm", "shock", "pivot"); axis = (PV - NP).normalized() if o["name"] == "C" else -Z; d = nose_doors(o["doors"]/98)
    for e in (.10, 0, -.04, -.08):
        p = o["fn"](o, PINK, 0, e)
        for a, bs in SELF:
            for b in bs:
                if a in p and b in p: low(sq, (a, b), near2(p[a], p[b]), f"{-e*100:.0f} cm squash")
        for ang in range(-60, 61, 10):
            m = about(NP, axis, ang)
            for g in TURN:
                if g not in p: continue
                ps = [x.at(m) for x in p[g]]; low(st, (g, "nose doors"), near2(ps, d), f"{ang} deg, {-e*100:.0f} cm")
                if tree(ps).overlap(FT["skin and wings"]) or tree(ps).overlap(FT["belly bay doors shut, fan doors"]): low(st, (g, "skin"), 0.0, f"{ang} deg")
    print(f"TOUGH {o['name']} tyre {o['r']*200:.1f} x {o['w']*100:.1f} cm | brace span {o['span'][0]:.2f} to {o['span'][1]:.2f}, links {o['l1']:.2f} + {o['l2']:.2f} m | doors open {o['doors']} deg")
    for lab, dd in (("fold, against the jet", fx), ("fold, leg against itself", se), ("squash, leg against itself", sq), ("steering on the ground", st)):
        print(f"TOUGH {o['name']}  {lab}: smallest {min(m for m, _ in dd.values())*100:.1f} cm")
        for x in show(dd)[:7]: print("TOUGH     ", x)
def steer(name, legs, axis, d):                              # first steering angle that touches a nose door or the skin, by strut position
    td = [tree(d), FT["skin and wings"], FT["belly bay doors shut, fan doors"]]; out = []
    for e in (0, -.04, -.08):
        ps = legs(e); bad = [a for a in range(0, 91, 3) if any(t.overlap(tree([x.at(about(NP, axis, g*a)) for x in ps])) for g in (1, -1) for t in td)]; out.append(f"{-e*100:.0f} cm squash: " + (f"clear to {bad[0] - 3} deg" if bad else "clear to 90 deg"))
    print("TOUGH", name, "steering each way,", ", ".join(out))
if not NOCHK:
    steer("today", lambda e: nose_leg(PINK, 0, e)[1:2] + nose_leg(PINK, 0, e)[4:8], -Z, nose_doors(1))
    for o in [o for o in OPT if o["name"] in os.environ.get("ONLY", "ABCT")]:
        for w in {98, o["doors"]}: steer(f"{o['name']}, doors {w}", lambda e: [x for g, v in o["fn"](o, PINK, 0, e).items() if g in ("fork", "axle", "links", "wheel", "guard", "arm", "shock", "pivot") for x in v], (PV - NP).normalized() if o["name"] == "C" else -Z, nose_doors(w/98))
    for o in OPT:
        if o["name"] in os.environ.get("ONLY", "ABCT"): check(o)
def shade(ps, ax, zmax, hide=()):                            # area seen along an axis, in square cm, below a height, less what the tyre hides; 5 mm grid
    t = tree(ps); th = tree(hide) if hide else None; w = Y if ax is X else X; a = [v.dot(w) for p in ps for v in p.v]; zs = [v.z for p in ps for v in p.v]; n = 0; st_ = .005; z = min(zs)
    while z < min(max(zs), zmax):
        u = min(a)
        while u < max(a): o_ = w*u + Z*z + ax*9; m = t.ray_cast(o_, -ax)[3]; n += m is not None and (th is None or (th.ray_cast(o_, -ax)[3] or 99) > m); u += st_
        z += st_
    return n*st_*st_*1e4
if __name__ == "__main__":
    ml = main_leg(PINK, 0, 0)
    for n, wh, me in [(o["name"], q["wheel"], [x for k, v in q.items() if k != "wheel" for x in v]) for o in OPT for q in [o["fn"](o, PINK, 0, 0)]] + [("main", ml[10:12], ml[:10] + ml[12:])]:
        print("TOUGH size", n, "| metal seen, sq cm: front %.0f side %.0f | below the belly line: front %.0f side %.0f | tyre side %.0f" % (shade(me, Y, 9, wh), shade(me, X, 9, wh), shade(me, Y, -1.165, wh), shade(me, X, -1.165, wh), shade(wh, X, 9)))
if NODR: sys.exit(0)

# ---- drawing
class Fine(View):                                            # short steps, so small parts keep their lines
    def seg(self, a, b, col, wide, t=None, dash="", step=.012):
        n = max(1, int((b - a).length/step)) if t or self.box else 1; q = [a.lerp(b, i/n) for i in range(n + 1)]; run = None
        for c, d in zip(q, q[1:]):
            m = (c + d)/2; ok = self.inside(self.px(m)) and (t is None or t.ray_cast(m + self.e*.006, self.e)[0] is None)
            if ok: run = (run[0], d) if run else (c, d)
            elif run: self.s.line(self.px(run[0]), self.px(run[1]), col, wide, dash); run = None
        if run: self.s.line(self.px(run[0]), self.px(run[1]), col, wide, dash)
GREY = "#3b4252"; fat = lambda ps, k=1.6: [style(p, p.col, p.wide*k) for p in ps]
NAMES = ["Today's plan", "A  Heavy fork", "B  Heavy fork, bigger tyre, guard", "C  Trailing arm, bigger tyre", "Main gear (unchanged)"]
SUBS = ["tyre 50 x 16 cm, doors 98 degrees", "tyre 50 x 16 cm (same wheel), doors 98 degrees", "tyre 56 x 18 cm, doors 125 degrees", "tyre 56 x 18 cm, doors 125 degrees", "tyre 74 x 23 cm"]
def nose_set(i, q, col): return (nose_leg(col, state(q)["n"], state(q)["next"]), nose_doors(state(q)["nd"])) if i == 0 else (lambda r: (flat(r[0]), r[1]))(pose(OPT[i-1], q, col))
def nose_ground(i, col): return (nose_leg(col, 0, 0), nose_doors(1)) if i == 0 else (flat(OPT[i-1]["fn"](OPT[i-1], col, 0, 0)), nose_doors(OPT[i-1]["doors"]/98))
CW = 800; HT = (900, 900, 900)
if __name__ == "__main__" and not os.environ.get("TRIM"):
    S = Sheet(40 + 5*CW, 260 + sum(HT), "Tougher nose gear: standing on the ground, all to one scale", "Pink = nose gear.  Dark grey = main gear, for size.  Orange = nose doors (dashed: seen through).  Black = skin, cut at the gear.  Dashed = ground.")
    y = 220
    for i in range(5): S.text(30 + CW*i, 165, NAMES[i], bold=True, size=34); S.text(30 + CW*i, 200, SUBS[i], "#444", 26)
    for lab, h, eye in (("Front", HT[0], Y), ("Side (nose right)", HT[1], X), ("Three-quarter, from the front", HT[2], V3(.62, .75, .12))):
        S.text(30, y + 34, lab, "#444", 28, True)
        for i in range(5):
            b = (20 + CW*i, y + 45, 10 + CW*(i + 1), y + h - 10); c = ((b[0] + b[2])/2, (b[1] + b[3])/2)
            if i < 4: ps, ds = nose_ground(i, PINK); mid_ = V3(0, 3.52, -1.31)
            else: ps, ds = main_leg(GREY, 0, 0), []; mid_ = V3(1.42, -3.50, -1.31)
            v = Fine(S, eye, Z, mid_, c, 540, b)
            if eye is Y: slice_(v, (0, mid_.y - .1, 0), Y, [("#333", 2.4, [SKIN])])
            elif eye is X: slice_(v, (.004 if i < 4 else 1.65, 0, 0), X, [("#333", 2.4, [SKIN])])
            if eye is not Y: v.draw(fat(ds, .7), None, dash="7 6"); v.draw(fat(ps), ps)
            else: v.draw(fat(ps), ps + ds); v.draw(ds, ps + ds)
            g = V3(mid_.x, mid_.y, GROUND); w = eye.cross(Z).normalized(); v.poly([g - w*.62, g + w*.62], "#222", 1.8, dash="12 9")
        y += h; S.line((20, y), (20 + 5*CW, y), "#ddd", 2)
    S.save("nose_tough_1_down")
    S = Sheet(40 + 4*1000, 2620, "Tougher nose gear: swinging and folded in today's well", "Pink = gear.  Blue = folded, doors shut.  Orange = nose doors.  Slate = today's nose well.  Black = skin.  Purple = lift fan duct.  Tan = lift fan door.")
    for i in range(4):
        x0 = 20 + 1000*i; S.text(x0 + 10, 165, NAMES[i], bold=True, size=34); y = 190
        for lab, h, q, eye in (("Half way up, side", 640, None, X), ("Folded, side (nose right)", 560, 1, X), ("Folded, front", 560, 1, Y), ("Folded, from below, through the doors (nose up)", 660, 1, -Z)):
            q = at_t(.5) if q is None else q; b = (x0, y + 45, x0 + 980, y + h - 10); c = ((b[0] + b[2])/2, (b[1] + b[3])/2); S.text(x0 + 10, y + 34, lab, "#444", 26, True)
            ps, ds = nose_set(i, q, FOLD if q == 1 else PINK)
            if eye is X: v = Fine(S, X, Z, (0, 3.98, -.90 if q != 1 else -.68), c, 440, b); slice_(v, (.004, 0, 0), X, [("#333", 2.6, [SKIN]), (SLATE, 2, NWALL), ("#7048e8", 2.4, DUCT), (TAN, 3, BELLY)]); v.draw(fat(ps, 1.3), ps); v.draw(ds, None, dash="" if q == 1 else "7 6")
            elif eye is Y: v = Fine(S, Y, Z, (0, 0, -.68), c, 440, b); slice_(v, (0, 4.2, 0), Y, [("#333", 2.6, [SKIN]), (SLATE, 2, NWALL)]); v.draw(fat(ps, 1.3), ps); slice_(v, (0, 4.2, 0), Y, [(DOORC, 2.4, ds)])
            else: v = Fine(S, -Z, Y, (0, 3.97, 0), c, 315, b); v.draw(ds, None); v.draw(fat(ps, 1.2), ps)
            y += h
    S.save("nose_tough_2_folded")
    S = Sheet(3040, 1900, "Tougher nose gear on the jet, standing", "Pink = gear.  Orange = gear doors.  Main gear is the same in all four."); REST = [SKIN] + M["FIX"] + M["VENTS"] + BELLY + sides(0) + STORES
    MAIN = both(main_leg(PINK, 0, 0) + brackets(PINK, 0) + [panel(0), big(0), small(1)])
    for i in range(4):
        x0, y0 = 20 + 1510*(i % 2), 130 + 880*(i//2); b = (x0, y0 + 45, x0 + 1490, y0 + 870); ps, ds = nose_ground(i, PINK); al = REST + MAIN + ps + ds; S.text(x0 + 20, y0 + 34, NAMES[i], bold=True, size=32)
        v = View(S, V3(.55, .80, -.10), Z, (0, 1.2, -.75), mid(b), 165, b); v.draw(al, al)
    S.save("nose_tough_3_jet")
if __name__ == "__main__":
    OT = OPT[3]; CW, H = 1000, 1000; S = Sheet(40 + 3*CW, 220 + 3*H + 620 + 640, "Option B trimmed, beside B and the main gear: one scale", "Pink = nose gear.  Dark grey = main gear.  Blue = folded.  Orange = nose doors.  Slate = today's nose well.  Black = skin.  Dashed line = ground.")
    COL = [("B as drawn before", f"tyre 56 x 18 cm, doors {OPT[1]['doors']:.0f} degrees", 2), ("B trimmed", f"tyre 56 x 18 cm, doors {OT['doors']:.0f} degrees", 4), ("Main gear (unchanged)", "tyre 74 x 23 cm", 0)]
    for i, (a, b, _) in enumerate(COL): S.text(30 + CW*i, 165, a, bold=True, size=36); S.text(30 + CW*i, 200, b, "#444", 27)
    y = 215
    for lab, eye in (("Front", Y), ("Side (nose right)", X), ("Three-quarter, from the front", V3(.62, .75, .12))):
        S.text(30, y + 34, lab, "#444", 28, True)
        for i, (_, _, k) in enumerate(COL):
            b = (20 + CW*i, y + 45, 10 + CW*(i + 1), y + H - 10); ps, ds = nose_ground(k, PINK) if k else (main_leg(GREY, 0, 0), []); mid_ = V3(0, 3.62, -1.20) if k else V3(1.36, -3.45, -1.20); v = Fine(S, eye, Z, mid_, mid(b), 590, b)
            if eye is Y: slice_(v, (0, mid_.y - .1, 0), Y, [("#333", 2.4, [SKIN])])
            elif eye is X: slice_(v, (.004 if k else 1.65, 0, 0), X, [("#333", 2.4, [SKIN])])
            v.draw(fat(ds, .7), None, dash="" if eye is Y else "7 6"); v.draw(fat(ps), ps); g = V3(mid_.x, mid_.y, GROUND); w = eye.cross(Z).normalized(); v.poly([g - w*.62, g + w*.62], "#222", 1.8, dash="12 9")
        y += H; S.line((20, y), (20 + 3*CW, y), "#ddd", 2)
    for i, k in enumerate((2, 4)):
        ps, ds = nose_set(k, 1, FOLD); b = (20 + CW*i, y + 45, 10 + CW*(i + 1), y + 610); S.text(30 + CW*i, y + 34, "Folded, side", "#444", 28, True); v = Fine(S, X, Z, (0, 3.98, -.68), mid(b), 440, b)
        slice_(v, (.004, 0, 0), X, [("#333", 2.6, [SKIN]), (SLATE, 2, NWALL), ("#7048e8", 2.4, DUCT), (TAN, 3, BELLY)]); v.draw(fat(ps, 1.3), ps); v.draw(ds, None)
        b = (20 + CW*i, y + 665, 10 + CW*(i + 1), y + 1250); S.text(30 + CW*i, y + 654, "Folded, from below, through the doors (nose right)", "#444", 28, True); v = Fine(S, -Z, X, (0, 3.98, 0), mid(b), 440, b); v.draw(ds, None); v.draw(fat(ps, 1.2), ps)
    REST = [SKIN] + M["FIX"] + M["VENTS"] + BELLY + sides(0) + STORES; MAIN = both(main_leg(PINK, 0, 0) + brackets(PINK, 0) + [panel(0), big(0), small(1)])
    for k, n, yy in ((2, "On the jet: B", 0), (4, "On the jet: B trimmed", 620)):
        ps, ds = nose_ground(k, PINK); al = REST + MAIN + ps + ds; b = (30 + 2*CW, y + yy + 45, 20 + 3*CW, y + yy + 610); S.text(30 + 2*CW, y + yy + 34, n, "#444", 28, True); v = View(S, V3(.55, .80, -.10), Z, (0, .5, -1.05), mid(b), 150, b); v.draw(al, al)
    S.save("nose_tough_4_trim")
