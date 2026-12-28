# Wires and clip check of the gear going up, main and nose, on the shell as built (v83 on). Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_retract_mockup.py       (NODRAW=1: checks only)
# Layout from tools/gear_legpanel_mockup.py (outward fold, panel on the leg). New here: struts that slide, doors with real thickness and
# a 4 mm gap round them, and one timeline that moves everything together. DROOP, NDROOP: how far the struts hang longer in the air;
# SHORT, NSHORT: strut length when folded, against standing on the ground. FWD: the front corner between leg panel and small door sits this
# much further forward than in the legpanel wires, or the panel's thickness catches the skin there. Writes out/mockup/gear_retract_{1_main,2_nose,3_whole,4_timing}.png.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
env = lambda k, d: float(os.environ.get(k, d)); NODRAW = os.environ.get("NODRAW"); os.environ["NOW"] = "1"
DROOP, SHORT, NDROOP, NSHORT = env("DROOP", .12), env("SHORT", 0), env("NDROOP", .10), env("NSHORT", 0); STEPS = int(env("STEPS", 200)); GAP, BEVEL, FWD = env("GAP", .004), env("BEVEL", .02), env("FWD", .03)
# the approved layout, cut from the belly as it stands: belly_blend_mockup.py's own loader, without its checks
s = open(os.path.join(HERE, "belly_blend_mockup.py")).read(); i, j, k = (s.index(q) for q in ("# ---- checks", "# ---- the new gear with", "GEAR = {}"))
B = dict(__file__=os.path.join(HERE, "belly_blend_mockup.py")); exec(compile(s[:i] + s[j:k].replace("'if os.environ.get(\"NODRAW\")'", "'# ---- checks', [('.34*(CUT - .885)/.33;', '.34*(CUT - .885)/.33 + %r;')]" % FWD), "belly_blend_mockup.py", "exec"), B)
N = B["geared"](B["ALL"][0]); G = N["G"]; M = N["N"]
PINK, FOLD, GREEN, DOORC, TAN, SLATE = "#c2185b", "#1565c0", "#2e7d32", "#d9730d", "#c79a3a", "#6b7a99"
SKIN, BELLY, sides, STORES, MISS, NOPEN = (M[k] for k in ("SKIN", "BELLY", "sides", "STORES", "MISS", "NOPEN")); Pm, E, R, W, ST, HX, HUB, WHEEL = (M[k] for k in ("P", "E", "R", "W", "ST", "HX", "HUB", "WHEEL"))
NP, NR, NW = G["NP"], G["NR"], G["NW"]; NHUB = Vector((0, NP.y, GROUND + NR))

# ---- doors: a gap all round, 25 mm thick inwards, the inner face cut back by a bevel so the edges swing free
def solid_door(p, o, col, gap=GAP, thick=.025, bevel=BEVEL):
    c = sum((Vector(q) for q in o), Vector((0, 0)))/len(o); segs = []
    for a, b in zip(o, o[1:] + o[:1]):
        a, b = Vector(a), Vector(b); n = Vector((a.y - b.y, b.x - a.x)).normalized(); segs.append((a, b, n if (c - a).dot(n) > 0 else -n))
    t = tree([p]); V, edge, cut = [], set(), {}
    for i, v in enumerate(p.v):
        q = Vector((v.x, v.y)); ns = []
        for a, b, n in segs:
            d = b - a; h = max(0, min(1, (q - a).dot(d)/d.length_squared))
            if (q - a - d*h).length < .003: ns.append(n)
        if not ns: V.append(v.copy()); continue
        edge.add(i); m = (ns[0] + ns[1])/(1 + ns[0].dot(ns[1])) if len(ns) > 1 else ns[0]; q += m*gap; cut[i] = Vector((m.x, m.y, 0))*bevel; h = t.ray_cast(Vector((q.x, q.y, -3)), Z)[0]; V.append(Vector((q.x, q.y, h.z if h else v.z)))
    ns = [Vector() for _ in V]
    for f in p.f:
        n = Vector()
        for i in range(1, len(f) - 1): n += (V[f[i]] - V[f[0]]).cross(V[f[i+1]] - V[f[0]])
        n = n if n.z > 0 else -n
        for i in f: ns[i] += n
    ne = {}
    for f in p.f:
        for a, b in zip(f, f[1:] + f[:1]): ne[min(a, b), max(a, b)] = ne.get((min(a, b), max(a, b)), 0) + 1
    m = len(V); F = [list(f) for f in p.f] + [[i + m for i in f] for f in p.f] + [[a, b, b + m, a + m] for (a, b), k in ne.items() if k == 1 and a in edge and b in edge]
    
    inner = []
    for i, (v, n) in enumerate(zip(V, ns)):
        n = n.normalized() if n.length else Z; b = cut.get(i, Vector()); inner.append(v + n*thick + b - n*b.dot(n))      # the bevel runs along the surface
    return Part(V + inner, F, col, 2.0)
def hinge(p, x):                                            # as hung() in gear_outward_mockup.py: the true line of the hinge edge, pins 6 mm below the skin
    e = sorted((v for v in p.v if abs(v.x - x) < .004), key=lambda v: v.y); a, b = e[0] - Z*.006, e[-1] - Z*.006; return a, (b - a).normalized()
BIG0, PAN0, SML0 = (solid_door(p, G[o], c) for p, o, c in ((G["wd"], "WHEEL_D", DOORC), (N["PANEL"], "LEG_D", GREEN), (N["SD"], "SMALL_D", DOORC)))
Hb, Hs = hinge(G["wd"], HX), hinge(N["SD"], .885); BOPEN_, SOPEN = env("BOPEN", 95), env("SOPEN", 168)
big = lambda w: BIG0.at(about(*Hb, -BOPEN_*w)) if w else BIG0
small = lambda w: SML0.at(about(*Hs, SOPEN*w)) if w else SML0
turn = lambda t: about(Pm, Y, -90*t); _back = turn(1).inverted(); panel = lambda t: PAN0.at(turn(t) @ _back)
NSH = [part(f"well_door_nose{g}", DOORC, 2.0, shut=True) for g in ("1", "-1")]
def nose_doors(w):                                          # the built doors about their built hinge: matrix_world is the 98 degree pose
    if not w: return NSH
    r = []
    for p, g in zip(NSH, ("1", "-1")): ax, an = OBJ[f"well_door_nose{g}"].matrix_world.to_quaternion().to_axis_angle(); m = OBJ[f"well_door_nose{g}"].matrix_world; q = Matrix.Rotation(an, 3, ax); c = pin(m, ax); r.append(p.at(about(c, ax, math.degrees(an)*w)))
    return r
def pin(m, ax):                                             # a point that the open pose leaves where it is
    A = Matrix.Identity(3) - m.to_3x3(); u = ax.orthogonal().normalized(); v = ax.cross(u); t = m.translation
    a, b, c, d, e, f = u.dot(A @ u), u.dot(A @ v), v.dot(A @ u), v.dot(A @ v), u.dot(t), v.dot(t); k = a*d - b*c; return u*((e*d - b*f)/k) + v*((a*f - e*c)/k)

class Clean(Part):                                          # draws the outline and real folds, not the seams of today's doors inside it
    def __init__(s, p, keep): super().__init__(p.v, p.f, p.col, p.wide, p.sharp); s.keep = keep
    def at(s, m): return Clean(super().at(m), s.keep)
    def edges(s): return {k: n for k, n in super().edges().items() if k in s.keep}
def clean(p, o):
    m = len(p.v)//2; e = Part.edges(p)
    def rim(i, j):
        q = [Vector((p.v[k].x, p.v[k].y)) for k in (i % m, j % m)]; q.append((q[0] + q[1])/2)
        return any(all(((u - a) - (b - a)*max(0, min(1, (u - a).dot(b - a)/(b - a).length_squared))).length < .009 for u in q) for a, b in ((Vector(a), Vector(b)) for a, b in zip(o, o[1:] + o[:1])))
    return Clean(p, {k for k, n in e.items() if (k[0] < m) == (k[1] < m) and rim(*k) or len(n) == 2 and k[1] < m and n[0].angle(n[1], 0) > .3 and not rim(*k)})
BIG0, PAN0, SML0 = (clean(p, G[o]) for p, o in ((BIG0, "WHEEL_D"), (PAN0, "LEG_D"), (SML0, "SMALL_D")))
# ---- legs. ext: how much longer the strut is than standing on the ground
D = (HUB - E).normalized(); KN = E.lerp(HUB, .52); RA = Vector((.70, ST - .22, -.05)); RB = Pm.lerp(E, .5) - Y*.09       # the ram, moved up: the old one had to stretch 2.4 times its length
RLEN = [(turn(t/60) @ RB - RA).length for t in range(61)]; RCYL = min(RLEN) - .05
def main_leg(col, t, ext=0):
    m = turn(t); hub, wh = HUB + D*ext, WHEEL + D*ext; k0, k1 = KN + Y*.08, hub + Y*.045 - D*.04; h = .5*((HUB + Y*.045 - D*.04) - k0).length; mid = (k0 + k1)/2
    e = mid + Y*(math.sqrt(max(0, (h*h + .02) - ((k1 - k0).length/2)**2)))                       # torque links of fixed length: the knee goes out as the strut shortens
    ps = [tube(Pm - Y*.14, Pm + Y*.14, .058, col), tube(Pm, E, .068, col), tube(E - D*.055, KN, .068, col), tube(KN - D*.05, KN + D*.03, .080, col), tube(KN, hub, .046, col), tube(hub - X*.045, wh - X*.02, .045, col),
          tube(k0, e, .02, col, 1.2, n=6), tube(e, k1, .02, col, 1.2, n=6), tube(E, Pm + Y*.60, .032, col, 1.2, n=8), tube(Pm + Y*.55, Pm + Y*.65, .045, col, 1.2)] + G["wheel"](wh, X, R, W, col)
    b = m @ RB; u = (b - RA).normalized(); return [p.at(m) for p in ps] + [tube(RA, RA + u*RCYL, .036, col, 1.2, n=8), tube(RA + u*(RCYL - .03), b, .022, col, 1.2, n=8)]
BRK = N["mounts"](PINK, 0); brackets = lambda col, t: [style(p.at(turn(t)), col, 1.2) for p in BRK]
NK = NP.lerp(NHUB, .5); NATT = NP + (NHUB - NP)*.42; NB = Vector((0, 4.05, -.42)); NHALF = (NATT - NB).length/2 + .003
nturn = lambda t: about(NP, X, 90*t); NSPAN = max((nturn(t/60) @ NATT - NB).length for t in range(61))
def nose_leg(col, t, ext=0):
    m = nturn(t); hub = NHUB - Z*ext; fork = hub + Z*(NR + .05)
    ps = [tube(NP, NK, .062, col), tube(NK, fork, .043, col), tube(NP - X*.15, NP + X*.15, .045, col), tube(NK + Z*.05, NK - Z*.03, .075, col)] + [tube(fork + X*g*.02, hub + X*g*(NW/2 + .025), .024, col, 1.2, n=8) for g in (1, -1)]
    ps += G["wheel"](hub, X, NR, NW, col) + [tube(NK + Vector((g*.10, .07, .12)), NK + Vector((g*.10, .11, .12)), .045, col, 1.1) for g in (1, -1)]
    a = m @ NATT; c = (a + NB)/2; ax = (NB - a).normalized(); u = Vector((0, .2, 1)); u = (u - ax*u.dot(ax)).normalized(); e = c + u*math.sqrt(max(0, NHALF**2 - ((NB - a).length/2)**2))
    return [p.at(m) for p in ps] + [tube(a, e, .028, col, 1.2, n=8), tube(e, NB, .028, col, 1.2, n=8)]

# ---- the timeline, raising; lowering runs it backwards. q: 0 = down in the air, 1 = up and shut
SEQ = {"Big door opens": (0, .20), "Struts shorten": (0, .20), "Main leg and panel swing up": (.20, .75), "Nose leg swings up": (.20, .75), "Big and small doors shut": (.77, 1), "Nose doors shut": (.77, 1)}
def ramp(q, k): a, b = SEQ[k]; u = max(0, min(1, (q - a)/(b - a))); return u*u*(3 - 2*u)
def state(q):
    s, c = ramp(q, "Struts shorten"), 1 - ramp(q, "Big and small doors shut"); return dict(t=ramp(q, "Main leg and panel swing up"), n=ramp(q, "Nose leg swings up"), ext=DROOP + (SHORT - DROOP)*s, next=NDROOP + (NSHORT - NDROOP)*s, big=min(ramp(q, "Big door opens"), c), small=c, nd=1 - ramp(q, "Nose doors shut"))
def movers(q): a = state(q); return {"main leg": main_leg(PINK, a["t"], a["ext"]) + brackets(PINK, a["t"]), "leg panel": [panel(a["t"])], "big door": [big(a["big"])], "small door": [small(a["small"])], "nose leg": nose_leg(PINK, a["n"], a["next"]), "nose doors": nose_doors(a["nd"])}

# ---- checks
def pts(p, n=12): return [p.v[i] for i in {i for f in p.f for i in f}] + [p.v[a].lerp(p.v[b], i/n) for a, b in Part.edges(p) for i in range(1, n)]
b_ = B["ALL"][0]; bay = lambda d: [b_.swung(n, d) for n in M["BAYN"]]
FIXED = {"skin and wings": [SKIN], "belly bay doors shut, fan doors": BELLY, "side bay doors shut": sides(0), "side bay doors half": sides(.5), "side bay doors open": sides(1), "belly bay doors 30": bay(30), "belly bay doors 60": bay(60), "belly bay doors open": bay(92),
         "wing pylons and missiles": STORES, "bay missiles": MISS, "nose well": [part(n) for n in OBJ if "wellnose" in n], "intakes": [part(n) for n in OBJ if re.match("lip-?1|throat", n)], "lift fan and duct": [part(n) for n in OBJ if re.match("fan_duct$|liftFan|fan_vane|fan_duct_rim", n)],
         "bay walls": [part(n) for n in OBJ if re.match("fan_duct_bay_(front|rear|roof|side)", n)], "engines, vents, tail": [part(n) for n in OBJ if re.match("nacelle|engine_duct|vent_|fan_duct_vent|fan_duct__seal_vent|vfin|roll|fan_duct_roll", n)]}
FT = {k: tree(v) for k, v in FIXED.items()}; FP = {k: [v for p in ps for v in pts(p, 6) if (.3 < v.x < 2.7 and -5 < v.y < -2.2) or (abs(v.x) < .5 and 2.6 < v.y < 5.3)] for k, ps in FIXED.items()}
OUTDOOR = {"big door", "small door", "nose doors"}
def dist(ps, k, t):                                         # both ways, points along every edge against the other's faces
    m = min(FT[k].find_nearest(v)[3] for p in ps for v in pts(p, 5)); lo = [min(v[i] for p in ps for v in p.v) - m for i in range(3)]; hi = [max(v[i] for p in ps for v in p.v) + m for i in range(3)]
    return min([m] + [t.find_nearest(v)[3] for v in FP[k] if all(lo[i] < v[i] < hi[i] for i in range(3))])
def gap(a, b): ta, tb = tree(a), tree(b); return 0.0 if ta.overlap(tb) else min(min(tb.find_nearest(v)[3] for p in a for v in pts(p, 6)), min(ta.find_nearest(v)[3] for p in b for v in pts(p, 6)))
def sweep(n):
    hit, near = {}, {}
    for i in range(n + 1):
        q = i/n; mv = movers(q); ts = {k: tree(p) for k, p in mv.items()}
        for k, ps in mv.items():
            left = tree([mirror(p) for p in ps]) if not k.startswith("nose") else None
            for f, ft in FT.items():
                if ts[k].overlap(ft): hit.setdefault((k, f), []).append(round(q, 3))
                if left and left.overlap(ft): hit.setdefault((k + " (left)", f), []).append(round(q, 3))
                if i % 4 == 0: m = dist(ps, f, ts[k]); near[k, f] = min(near.get((k, f), (9, 0)), (m, q))
        ks = list(mv)
        for x, a in enumerate(ks):
            for c in ks[x+1:]:
                if a.startswith("nose") != c.startswith("nose"): continue
                pa = mv[a][:-len(BRK)] if (a, c) == ("main leg", "leg panel") else mv[a]              # the brackets hold the panel, so they touch it
                if tree(pa).overlap(ts[c]): hit.setdefault((a, c), []).append(round(q, 3))
                if i % 4 == 0: near[a, c] = min(near.get((a, c), (9, 0)), (gap(pa, mv[c]), q))
    return hit, near
if __name__ == "__main__" and not os.environ.get("NOCHECK"):
    span = lambda v: f"{v[0]:.0%} to {v[-1]:.0%} ({len(v)} steps)"
    print("RETRACT track %.2f m | main hinge" % (2*WHEEL.x), tuple(round(v, 3) for v in Pm), "axis along the jet, 90 deg out | nose hinge", tuple(round(v, 3) for v in NP), "axis across, 90 deg forward | main droop %.0f cm, nose %.0f cm" % (100*DROOP, 100*NDROOP))
    print("RETRACT main ram length %.3f to %.3f m, cylinder %.3f | nose brace longest span %.3f of %.3f m" % (min(RLEN), max(RLEN), RCYL, NSPAN, 2*NHALF))
    hit, near = sweep(STEPS); print("RETRACT whole timeline, hits:", {k: span(v) for k, v in hit.items()} or "none")
    for (a, c), (m, q) in sorted(near.items(), key=lambda z: z[1][0]):
        if m < .30: print(f"RETRACT   {a} / {c}: {m*100:.1f} cm at {q:.0%}")
    # how long a strut may still be, along the swing: nearest anything that must stay clear
    KEEP = {"main": [FT[k] for k in ("skin and wings", "wing pylons and missiles")] + [tree([big(1)])], "nose": [FT["skin and wings"], FT["nose well"], tree(nose_doors(1))]}
    def tight(g, t, e):
        ps = (main_leg(PINK, t, e)[4:12] if g == "main" else nose_leg(PINK, t, e)[1:]); tr = tree(ps)
        return 0.0 if any(k.overlap(tr) for k in KEEP[g]) else min(k.find_nearest(v)[3] for k in KEEP[g] for p in ps for v in pts(p, 4))
    for g in ("main", "nose"):
        print(f"RETRACT {g} strut, nearest cm by length against standing height:")
        for e in (-.08, -.04, 0, .04, .08, .10, .12, .16): r = min((tight(g, i/40, e), i/40) for i in range(41)); print(f"RETRACT   {e*100:+.0f} cm: {r[0]*100:.1f} at {r[1]:.0%} of the swing")
    # shut doors over the folded gear, and rear bay doors swinging past the small door with the gear down
    UPT = tree([big(0), small(0), panel(1)] + BELLY + [SKIN]); up = main_leg(FOLD, 1, SHORT); print("RETRACT folded: wheel to skin and doors %.1f cm, wheel x to %.2f" % (100*min(UPT.find_nearest(v)[3] for p in up[10:12] for v in pts(p)), max(v.x for p in up for v in p.v)))
    r = [(gap([small(1)] + [panel(0)], bay(i*92/23)), i/23) for i in range(24)]; print("RETRACT rear bay doors opening with the gear down: %.1f cm to the small door or panel at %.0f%%" % (100*min(r)[0], 100*min(r)[1]))
if NODRAW or __name__ != "__main__": sys.exit(0) if __name__ == "__main__" else None

# ---- drawing
def ground(v, a, b): v.poly([Vector(a), Vector(b)], "#222", 1.6, dash="12 9")
def slice_(v, co, no, lots):
    for c, w, q in lots:
        for a in cut_lines(q, co, no): v.seg(*a, c, w)
NWALL = [part(n) for n in OBJ if re.match(r"fan_duct_bay_wellnose(roof)?-?1$", n)]; FANP = FIXED["lift fan and duct"]; DUCT = [part("fan_duct")]
STAGE = (("1  Down, in the air", 0), ("2  Big door open, struts short", .20), ("3  Swinging, 30%", None), ("4  Swinging, 70%", None), ("5  Up, doors still open", .76), ("6  Up and shut", 1))
def at_t(x):                                                # timeline point where the leg has swung x
    a, b = SEQ["Main leg and panel swing up"]; lo, hi = a, b
    for _ in range(40): m = (lo + hi)/2; lo, hi = (m, hi) if ramp(m, "Main leg and panel swing up") < x else (lo, m)
    return lo
STAGE = [(n, {2: at_t(.3), 3: at_t(.7)}.get(i, q)) for i, (n, q) in enumerate(STAGE)]
def recol(ps, a, b): return [style(p, b, p.wide) if p.col == a else p for p in ps]
def grid(name, ttl, sub, views, keys):
    S = Sheet(3720, 330 + sum(h for _, h, _ in views), ttl, sub)
    for i, (n, q) in enumerate(STAGE): S.text(30 + 615*i, 165, n.replace("Big door open, struts", "Strut") if "nose" in name else n, bold=True, size=30)
    y0 = 200
    for lab, h, fn in views:
        S.text(30, y0 + 28, lab, "#444", 26, bold=True)
        for i, (n, q) in enumerate(STAGE): mv = movers(q); fn(S, (20 + 615*i, y0 + 40, 620 + 615*i, y0 + h - 10), recol([p for k in keys for p in mv[k]], PINK, FOLD if q == 1 else PINK), q)
        y0 += h
        S.line((20, y0), (3700, y0), "#ddd", 2)
    S.save(name)
mid = lambda b: ((b[0] + b[2])/2, (b[1] + b[3])/2)
RIGHT = [p for p in STORES if min(k.x for k in p.v) > 0]
def m_front(S, b, ps, q):
    v = View(S, Y, Z, (1.75, 0, -.9), mid(b), 195, b); slice_(v, (0, ST, 0), Y, [("#333", 2.4, [SKIN]), (TAN, 3, BELLY)]); v.draw(RIGHT, None); v.draw(ps, ps); ground(v, (.3, 0, GROUND), (3.3, 0, GROUND))
def m_side(S, b, ps, q):
    v = View(S, X, Z, (0, -3.55, -.9), mid(b), 215, b); slice_(v, (1.65, 0, 0), X, [("#333", 2.4, [SKIN])]); slice_(v, (.75, 0, 0), X, [("#aaa", 1.6, [SKIN])]); v.draw(ps, ps); ground(v, (0, -4.9, GROUND), (0, -2.2, GROUND))
def m_below(S, b, ps, q):
    v = View(S, -Z, Y, (1.45, -3.55, 0), mid(b), 235, b); al = [SKIN] + BELLY + ps; gs = [p for p in ps if p.col in (PINK, FOLD)]; v.draw(al, al)
    if q >= .7: v.draw([style(p, FOLD if q == 1 else PINK, .8) for p in gs], None)
grid("gear_retract_1_main", "Main gear going up, right leg", "Lowering runs backwards.  Pink = gear, blue = folded and shut.  Green = panel on the leg.  Orange = doors on the body.  Black = skin, cut at the gear.  Grey = belly further in.  Slate = wing missiles.  Tan = weapon bay doors.",
     [("Front (it folds towards the wing tip)", 560, m_front), ("Side (nose right)", 560, m_side), ("From below (nose up)", 680, m_below)], ("main leg", "leg panel", "big door", "small door"))
def n_side(S, b, ps, q):
    v = View(S, X, Z, (0, 3.55, -.95), mid(b), 180, b); slice_(v, (.004, 0, 0), X, [("#333", 2.4, [SKIN]), (SLATE, 1.6, NWALL), ("#7048e8", 2, DUCT), (TAN, 3, BELLY)]); v.draw([p for p in ps if p.col != DOORC], [p for p in ps if p.col != DOORC]); v.draw([p for p in ps if p.col == DOORC], None, dash="7 6"); ground(v, (0, 2, GROUND), (0, 5.1, GROUND))
def n_front(S, b, ps, q):
    v = View(S, Y, Z, (0, 0, -.95), mid(b), 230, b); slice_(v, (0, 4.2, 0), Y, [("#333", 2.4, [SKIN]), (SLATE, 1.6, NWALL)]); v.draw(ps, ps); ground(v, (-1.2, 0, GROUND), (1.2, 0, GROUND))
def n_below(S, b, ps, q):
    v = View(S, -Z, Y, (0, 3.9, 0), mid(b), 240, b); al = [SKIN] + BELLY + ps; v.draw(al, al)
    if q >= .7: v.draw([style(p, FOLD if q == 1 else PINK, .8) for p in ps if p.col != DOORC], None)
grid("gear_retract_2_nose", "Nose gear going up", "Folds forward.  Lowering runs backwards.  Pink = gear, blue = folded and shut.  Orange = nose doors (dashed in the side view).  Black = skin.  Slate = today's nose well.  Purple = lift fan duct.  Tan = lift fan door.",
     [("Side (nose right)", 560, n_side), ("Front", 600, n_front), ("From below (nose up)", 680, n_below)], ("nose leg", "nose doors"))
S = Sheet(3000, 2300, "The whole gear going up", "Pink = gear, blue = folded.  Green = panel on the leg.  Orange = gear doors.  Tan = weapon bay doors (shut).  Slate = wing missiles.")
REST = [SKIN] + M["FIX"] + M["VENTS"] + BELLY + sides(0) + STORES
for i, (n, q) in enumerate(STAGE):
    x0, y0 = 20 + 1490*(i % 2), 130 + 720*(i//2); b = (x0, y0 + 40, x0 + 1470, y0 + 705); mv = movers(q); ps = both(mv["main leg"] + mv["leg panel"] + mv["big door"] + mv["small door"]) + mv["nose leg"] + mv["nose doors"]; S.text(x0 + 20, y0 + 32, n, bold=True, size=30)
    v = View(S, (.62, .62, -.45), Z, (0, -.45, -.85), mid(b), 112, b); al = REST + ps; v.draw(al, al)
    if q == 1: v.draw([style(p, FOLD, .9) for p in ps if p.col == PINK], None)
S.save("gear_retract_3_whole")
S = Sheet(2200, 760, "Order of the moves, raising the gear", "Left = down, right = up and shut.  Lowering runs right to left.  The whole length is a share of the total time; seconds are not chosen yet.")
for i, (k, (a, c)) in enumerate(SEQ.items()):
    y = 170 + 80*i; S.text(40, y + 32, k, size=28); f = lambda u: 560 + 1560*u; S.line((f(0), y + 22), (f(1), y + 22), "#e4e4e4", 2)
    col = DOORC if "door" in k else PINK; S.b.append(f'<rect x="{f(a):.0f}" y="{y}" width="{f(c) - f(a):.0f}" height="44" rx="4" fill="{col}"/>'); S.text((f(a) + f(c))/2, y + 32, f"{a:.0%} to {c:.0%}", "white", 24, True, "middle")
for i in range(6): S.text(560 + 312*i, 690, f"{20*i}%", "#444", 24, anchor="middle")
S.save("gear_retract_4_timing")
