# Wires of belly option A (twin bulges, F-35) on its own: against today, three ways to sculpt the bay doors, doors open over the ground,
# and with the F-22 style gear. Never saves the model. Builds on tools/belly_mockup.py and tools/gear_layout_mockup.py.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/belly_a_mockup.py
# Writes out/mockup/belly_a_{1_below,2_low_front,3_low_rear,4_front_side,5_slices,6_variants,7_doors_open,8_gear}.png and prints CHECK lines.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
def load(name, stop, ns=None, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = dict(ns or {}, __file__=os.path.join(HERE, name)); exec(compile(s, name, "exec"), ns); return ns
P = load("belly_mockup.py", "EYE, UP"); corner, ease, lin, under, NAMES = (P[k] for k in ("corner", "ease", "lin", "under", "NAMES"))
PINK, BLUE, GREEN, TAN, FAN, GREY, SLATE = "#c2185b", "#5c8fc4", "#2e7d32", "#c79a3a", "#7048e8", "#9aa0a8", "#6b7a99"
FLAT, LE, TE = .665, -1.28, .34

# ---- shapes. A1: one V per door pair, outer edges lowered. A2, A3: each door is a bulge of its own and its hinge edge stays where it is
along = lambda y: lin([(4.95, 0), (1.6, 1)], y) if y > 1.6 else ease((y + 6.33)/1.9)      # straight over the nose doors, so their hinges stay straight
def lobes(*keys):                                           # keys: (x, height change), x rising, ending at 0 by the hinge
    f = lambda x: lin([(-a, b) for a, b in keys], -x); return lambda x, y: along(y)*f(x) if x < .63 else 0.0
SHAPES = [("Today (v81)", None, ()), ("A1: plain V", P["bulges"], (0, .63)), ("A2: creased bulges", lobes((0, .045), (.36, -.05), (.63, 0)), (0, .36, .63)),
          ("A3: chiselled bulges", lobes((0, .06), (.25, -.08), (.45, -.08), (.63, 0)), (0, .25, .45, .63))]
XS = (.25, .36, .45, FLAT)
def creased(p): q = P["bisected"](p, [g*x for x in XS for g in (1, -1)]); return style(q, p.col, p.wide)
BODY = creased(part("body")); RAW = {n: creased(part(n, FAN if "fan" in n else TAN, 1.5, shut=True)) for n in NAMES}
_low = tree([BODY] + list(RAW.values())); SKIN_V = [abs(v.x) < 1.6 and v.z < -.4 and (h := under(_low, v.x, v.y)) is not None and abs(h.z - v.z) < .012 for v in BODY.v]
lift = lambda fn, v: v + Z*fn(abs(v.x), v.y) if fn else v
class Belly:
    def __init__(s, ttl, fn, xs):
        s.ttl, s.fn, s.xs = ttl, fn, xs; s.body = Part([lift(fn, v) if k else v for v, k in zip(BODY.v, SKIN_V)], BODY.f, GREY)
        s.door = {n: Part([lift(fn, v) for v in p.v], p.f, p.col, p.wide) for n, p in RAW.items()}; s.doors = list(s.door.values()); s.all = [s.body] + s.doors
    def hinge(s, n):                                        # the line along a door's lower outer edge
        p = s.door[n]; g = 1 if max(v.x for v in p.v) > .3 else -1; e = [v for v in p.v if abs(abs(v.x) - .63) < .02]; ya, yb = min(v.y for v in e), max(v.y for v in e)
        at = lambda y: Vector((g*.63, y, min(v.z for v in e if abs(v.y - y) < .12))); a, b = at(ya + .05), at(yb - .05); return a, (b - a).normalized(), g
    def swung(s, n, deg): a, ax, g = s.hinge(n); return s.door[n].at(about(a, ax, -g*deg))
ALL = [Belly(*q) for q in SHAPES]; T0, A1, A2, A3 = ALL
FIXED = P["SIDE"] + P["WELL"] + P["VENTS"] + P["REST"]; BAYN = [n for n in NAMES if n.startswith("bay_door")]; RIGHT = [n for n in BAYN if not n.endswith("-1")]
MISS = [part(n, SLATE) for n in OBJ if n.startswith("missile")]; MBAY = [part(n) for n in OBJ if re.match("missile_(front|rear)", n)]
other = lambda n: n[:-1] + "-1"

# ---- checks
def height(b, x, y): return under(tree(b.all), max(x, .03) + 1e-3, y).z      # .03: beside the seam between the doors
def deep(b, y): h = [height(b, .02*i, y) for i in range(34)]; return h[0] - min(h)
def check(b):
    r = {"inside": P["touching"](b.all)}; bt, mt, ft = tree([b.body]), tree(MBAY), tree(P["SIDE"] + P["VENTS"] + P["WELL"]); r["doors in body"] = r["doors in missiles"] = r["doors in side doors, vents"] = 0; pair = 0
    for k in range(1, 13):
        d = {n: b.swung(n, 92*k/12) for n in BAYN}
        for p in d.values(): t = tree([p]); r["doors in body"] += len(t.overlap(bt)); r["doors in missiles"] += len(t.overlap(mt)); r["doors in side doors, vents"] += len(t.overlap(ft))
        for n in RIGHT: pair = max(pair, -min(v.x for v in d[n].v))
    r["past centre line mm"] = pair*1000
    dt = tree(b.doors); r["missile room cm"] = min(dt.find_nearest(v)[3] for p in MBAY for v in p.v)*100
    r["open door above ground cm"] = min((min(v.z for v in b.swung(n, 92).v) - GROUND)*100 for n in BAYN); r["lowest point above ground cm"] = (min(v.z for p in b.all for v in p.v) - GROUND)*100
    r["valley cm"] = {y: round(deep(b, y)*100, 1) for y in (2.2, -.5, -2.0, -4.0, -5.5)}; return r
CH = [check(b) for b in ALL]; c0 = CH[0]
for b, r in zip(ALL, CH):
    q = {k: (v if not isinstance(v, float) else round(v, 1)) for k, v in r.items() if k != "inside"}
    print("CHECK", b.ttl, "| new contacts inside:", {k: (c0["inside"][k], v) for k, v in r["inside"].items() if v > c0["inside"][k]} or "none", "|", q)

# ---- drawing
def slices(v, b, t, step=.5):
    s = tree(b.all + P["WELL"] + P["VENTS"])
    for i in range(int(11.6/step)):
        y = 4.75 - step*i; run = [h for j in range(163) if (h := under(s, -1.62 + .02*j, y)) and h.z < -.42]
        for p, q in zip(run, run[1:]):
            if (q - p).length > .10: continue
            new = b.fn and max(abs(b.fn(abs(k.x), y)) for k in (p, q)) > .006; v.seg(p, q, PINK if new else BLUE, 2.4 if new else 1.3, t, step=.02)
def creases(v, b, t, wide=2.4):
    s = tree(b.all)
    for x in b.xs if b.fn else ():
        for g in (1, -1) if x else (1,): v.poly([h for j in range(240) if abs(b.fn(x if x < .6 else .36, y := 5.3 - .049*j)) > .004 and (h := under(s, g*(x if x < .6 else .655) + 1e-3, y))], PINK, wide, t)
def hatches(v, b, t):
    s = tree([b.body])
    for y1, y0 in ((1.75, .75), (.45, -.55), (-.85, -1.95), (-3.95, -5.05)):
        a = .795; e = corner((y0 + y1)/2) - .05; w = e - a; o = [(a, y1), (e, y1 + LE*w*.5), (e, y0 + TE*w), (a, y0)]
        for g in (1, -1): v.poly([h for (ax, ay), (bx, by) in zip(o, o[1:] + o[:1]) for k in range(13) if (h := under(s, g*(ax + (bx - ax)*k/12), ay + (by - ay)*k/12))], GREEN, 1.8, t)
def scene(v, b, cuts=.5, hatch=True):
    solid = b.all + FIXED; t = tree(solid); v.draw(solid, solid)
    if cuts: slices(v, b, t, cuts)
    creases(v, b, t)
    if hatch and b.fn: hatches(v, b, t)
KEY = "Pink = the bulges' creases and changed slices.  Blue = slices.  Green = trunk hatches.  Tan = bay and nose gear doors.  Purple = lift fan and vents."
PAIR = (T0, A1); name = lambda b: "Option A (A1, as first shown)" if b is A1 else b.ttl
S = Sheet(2400, 1960, "Belly option A: from straight below", "Pink = the valley and the bulges' outer edges.  Green = trunk hatches.  Tan = bay and nose gear doors.  Purple = lift fan and hover vents.")
for i, b in enumerate(PAIR):
    y0 = 130 + 910*i; v = View(S, -Z, X, (0, -.6, 0), (1200, y0 + 460), 150, (20, y0 + 45, 2380, y0 + 890)); scene(v, b, 0); S.text(40, y0 + 32, name(b), bold=True, size=32)
S.save("belly_a_1_below")
for f, ttl, eye, mid, k in (("belly_a_2_low_front", "from low in front", (.30, .90, -.30), (0, .2, -.95), 330), ("belly_a_3_low_rear", "from low behind", (.36, -.86, -.34), (0, -3.5, -.95), 300)):
    row = PAIR if "front" in f else PAIR + (A2,); S = Sheet(2400, 140 + 960*len(row), f"Belly option A: {ttl}", KEY)
    for i, b in enumerate(row):
        y0 = 130 + 960*i; v = View(S, eye, Z, mid, (1200, y0 + 490), k, (20, y0 + 45, 2380, y0 + 940)); scene(v, b); S.text(40, y0 + 32, name(b), bold=True, size=32)
    S.save(f)
S = Sheet(2400, 2160, "Belly option A: front and side", "Pink = the bulges.  Tan = bay and nose gear doors.  Purple = lift fan doors and hover vents.")
for i, b in enumerate(PAIR):
    x0 = 20 + 1185*i; v = View(S, Y, Z, (0, 0, -.35), (x0 + 585, 520), 350, (x0, 175, x0 + 1170, 880)); scene(v, b, 0, False); S.text(x0 + 20, 165, name(b) + ", front", bold=True, size=32)
    y0 = 950 + 600*i; v = View(S, X, Z, (0, -1.1, -.55), (1200, y0 + 330), 215, (20, y0 + 45, 2380, y0 + 580)); scene(v, b, 0); S.text(40, y0 + 32, name(b) + ", side (nose right)", bold=True, size=32)
S.save("belly_a_4_front_side")
def slice_(v, b, y, ghost=True, doors=True):
    if ghost:
        for q in cut_lines(T0.all, (0, y, 0), Y):
            if max(p.z for p in q) < -.4: v.seg(*q, "#999", 1.8, dash="6 6")
    for q in cut_lines([b.body] + P["SIDE"] + P["WELL"], (0, y, 0), Y): v.seg(*q, "#111", 3)
    for q in cut_lines((b.doors if doors else []) + P["VENTS"], (0, y, 0), Y): v.seg(*q, "#c98a12", 3)
    for q in cut_lines(MISS, (0, y, 0), Y): v.seg(*q, SLATE, 1.6)
def depth(S, v, b, y):                                      # valley above the bulges, marked left of the slice's middle
    h = [height(b, .02*i, y) for i in range(34)]; hi, lo = h[0], min(h)
    if hi - lo < .012: return
    p, q = v.px(Vector((0, y, hi))), v.px(Vector((0, y, lo))); S.line((p[0] - 260, q[1]), (p[0] + 260, q[1]), PINK, 1.2, "4 5"); S.line(p, q, PINK, 2.6); S.text(p[0], q[1] + 34, f"{(hi - lo)*100:.0f} cm", PINK, 26, bold=True, anchor="middle")
S = Sheet(2400, 2420, "Belly option A: slices across the jet (from the front)", "Left = today.  Right = option A1, with today dashed.  Pink = depth of the valley.  Tan = doors.  Slate = missiles.  True proportions.")
for j, (y, lab) in enumerate(((2.2, "Lift fan"), (.8, "Front bay, fore part"), (-2.0, "Front bay, aft part"), (-4.0, "Rear bay, middle"), (-5.5, "Rear bay, aft end: fading out"))):
    y0 = 140 + 450*j; S.text(40, y0 + 34, lab, bold=True, size=28)
    for i, b in enumerate(PAIR):
        x0 = 20 + 1185*i; v = View(S, Y, Z, (0, y, -.80), (x0 + 585, y0 + 215), 390, (x0, y0 + 48, x0 + 1170, y0 + 430)); slice_(v, b, y, bool(i))
        if i: depth(S, v, b, y)
S.save("belly_a_5_slices")
S = Sheet(2400, 2900, "Belly option A: how far to sculpt the doors", "Left = slice at the front bay, today dashed.  Right = from low in front, slices every 33 cm.  Pink = changed.")
for i, (b, r) in enumerate(list(zip(ALL, CH))[1:]):
    y0 = 130 + 920*i; S.text(40, y0 + 34, b.ttl + ("  (as first shown)" if b is A1 else ""), bold=True, size=34)
    for k, l in enumerate((f"valley {r['valley cm'][-.5]:.0f} cm deep at the front bay, {r['valley cm'][-4.0]:.0f} cm at the rear bay", f"open bay doors {r['open door above ground cm']:.0f} cm off the ground (today {c0['open door above ground cm']:.0f})")): S.text(40, y0 + 76 + 34*k, l, "#444", 25)
    v = View(S, Y, Z, (0, -.5, -.80), (540, y0 + 440), 340, (20, y0 + 130, 1060, y0 + 890)); slice_(v, b, -.5); depth(S, v, b, -.5)
    v = View(S, (.30, .88, -.36), Z, (0, .3, -.98), (1730, y0 + 470), 300, (1080, y0 + 45, 2380, y0 + 890)); scene(v, b, .33, hatch=False)
S.save("belly_a_6_variants")
S = Sheet(2400, 1560, "Belly option A: bay doors open, on the ground", "Slice at the front bay, from the front.  Brown = ground.  Tan = doors open 92 degrees.  Slate = missiles.  Pink = the least gap along either bay.")
for i, (b, r) in enumerate(zip(ALL, CH)):
    x0, y0, y = 20 + 1185*(i % 2), 130 + 710*(i//2), -.5; S.text(x0 + 20, y0 + 34, b.ttl, bold=True, size=32); v = View(S, Y, Z, (0, y, -1.15), (x0 + 585, y0 + 350), 340, (x0, y0 + 50, x0 + 1170, y0 + 690)); slice_(v, b, y, False, False)
    op = [b.swung(n, 92) for n in BAYN if "front" in n]
    for q in cut_lines(op, (0, y, 0), Y): v.seg(*q, "#c98a12", 3)
    gz = v.px(Vector((0, y, GROUND)))[1]; S.line((x0 + 60, gz), (x0 + 1110, gz), "#8d6e63", 3)
    lo = min((min(p, q, key=lambda w: w.z) for p, q in cut_lines(op, (0, y, 0), Y)), key=lambda w: w.z); g = v.px(Vector((lo.x, y, lo.z))); S.dim((g[0], g[1] + 2), (g[0], gz), "", PINK); S.text(g[0] + 22, (g[1] + gz)/2 + 9, f"{r['open door above ground cm']:.0f} cm", PINK, 26, bold=True)
S.save("belly_a_7_doors_open")

# ---- with the F-22 style gear, whose openings are cut from A's skin
def geared(b): return load("gear_layout_mockup.py", "near, hits, openskin", {"SKIN_B": b.body}, [('[part("body")]', "[SKIN_B]")])
def side_door(n):                                           # swings outwards about its lower or upper edge, 95 degrees
    p = part(n, TAN, 1.6, shut=True); zs = [v.z for v in p.v]; z = min(zs) if "_low" in n else max(zs); e = sorted((v for v in p.v if abs(v.z - z) < .012), key=lambda v: v.y); a, c = e[0], sum(p.v, Vector())/len(p.v)
    ax = (e[-1] - a).normalized(); sg = max((1, -1), key=lambda g: abs((about(a, ax, g*30) @ c).x)); return lambda t: p.at(about(a, ax, sg*95*t))
SDOOR = [side_door(n) for n in OBJ if n.startswith("bay_door_side")]; sides = lambda t: [d(t) for d in SDOOR]
def nose_open(b): return [Part([OBJ[n].matrix_world @ lift(b.fn, u) for u in p.v], p.f, "#d9730d", 2.0) for n, p in RAW.items() if n.startswith("well_door_nose")]
for b in (A1, A2, A3):
    G = geared(b); GA = G if b is A1 else GA; hits, near = {}, {}; bays = [b.swung(n, 92) for n in BAYN]
    solids = {"skin": [G["SKIN"]] + G["WINGS"], "gear doors": G["doors"](1), "open belly bay doors": bays, "shut belly doors": [p for n, p in b.door.items() if "nose" not in n], "side doors shut": sides(0), "side doors half open": sides(.5), "side doors open": sides(1), "missiles": MISS}
    trees = {k: tree(p) for k, p in solids.items()}; nt = {"open nose doors": tree(nose_open(b)), "lift fan duct": tree([part("fan_duct")]), "shut fan doors": tree([p for n, p in b.door.items() if "fan" in n])}
    for i in range(41):
        m, ps = tree(both(G["main_leg"](PINK, i/40))), both(G["main_leg"](PINK, i/40))
        for k, t in trees.items():
            if not (k == "gear doors" and i == 40) and t.overlap(m): hits[f"main gear vs {k}"] = hits.get(f"main gear vs {k}", 0) + 1
            near[k] = min(near.get(k, 9), min(t.find_nearest(u)[3] for p in ps for u in p.v[::2]))
        nl = tree(G["nose_leg"](PINK, i/40))
        for k, t in nt.items():
            if t.overlap(nl): hits[f"nose gear vs {k}"] = hits.get(f"nose gear vs {k}", 0) + 1
    gd = [tree(G["doors"](k)) for k in (.1, .25, .5, .75, 1)]
    for k in ("open belly bay doors", "shut belly doors", "side doors shut", "side doors open"):
        if any(trees[k].overlap(t) for t in gd): hits[f"gear doors vs {k}"] = 1
    if trees["open belly bay doors"].overlap(trees["side doors open"]): hits["belly bay doors vs side doors"] = 1
    print("CHECK gear with", b.ttl, "|", hits or "0 hits", "| nearest cm:", {k: round(v*100, 1) for k, v in near.items()}, "| folded main gear to skin %.0f mm" % (1000*min(G["room"](u) for p in G["main_leg"](PINK, 1) for u in p.v)))
G = GA; S = Sheet(2400, 2260, "Belly option A (A1) with the F-22 style gear", "Pink = gear down, and the bulges.  Blue = gear folded, seen through the skin.  Orange = gear doors.  Tan = weapon bay doors.  Slate = side bay missiles.")
SM = [part(n, SLATE, 1.2) for n in OBJ if n.startswith("missile_side")] + [part(n, GREY, .8) for n in OBJ if n.startswith("fan_duct_bay_side")]; BELLY = [p for n, p in A1.door.items() if "nose" not in n]
for i, down in enumerate((True, False)):
    for j, so in enumerate((0, 1)):
        x0, y0 = 20 + 1185*j, 130 + 700*i; v = View(S, (.40, .70, -.56), Z, (.0, .45, -1.05), (x0 + 585, y0 + 370), 118, (x0, y0 + 45, x0 + 1165, y0 + 680)); c = PINK if down else "#1565c0"
        gd = both(G["main_leg"](c, 0 if down else 1)) + G["nose_leg"](c, 0 if down else 1); nd = nose_open(A1) if down else [style(p, "#d9730d", 2.0) for n, p in A1.door.items() if "nose" in n]
        dd = nd + (G["doors"](1) if down else [G[k] for k in ("wd", "ld", "wd_l", "ld_l")])
        solid = [G["SKIN"]] + P["REST"] + P["VENTS"] + BELLY + sides(so) + dd + (SM if so else []) + (gd if down else []); t = tree(solid); v.draw(solid, solid); creases(v, A1, t, 2.0)
        if not down: v.draw(gd, None)
        S.text(x0 + 20, y0 + 32, f"Gear {'down' if down else 'folded'}, side bay doors {'open' if so else 'shut'}", bold=True, size=30)
yc = (G["main_m"](1) @ G["WHEEL"]).y; S.text(40, 1590, "Slice through the folded wheel, from the front (dashed = today)", bold=True, size=30); v = View(S, Y, Z, (0, 0, -.42), (1200, 1900), 410, (20, 1610, 2380, 2240))
for q in cut_lines(T0.all, (0, yc, 0), Y):
    if max(p.z for p in q) < -.4: v.seg(*q, "#999", 1.8, dash="6 6")
for ps, c, w in (([G["SKIN"]] + G["WINGS"], "#111", 3), ([G[k] for k in ("wd", "ld", "wd_l", "ld_l")], "#d9730d", 5), (BELLY, "#c98a12", 3)):
    for q in cut_lines(ps, (0, yc, 0), Y): v.seg(*q, c, w)
v.draw(both(G["main_leg"]("#1565c0", 1)), None)
S.save("belly_a_8_gear")
