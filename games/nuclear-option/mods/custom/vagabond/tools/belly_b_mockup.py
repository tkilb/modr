# Wires of belly option B (flat bay tray, separate intake trunks) on its own: against today, step heights, how the step ends, and with
# the F-22 style gear. Never saves the model. Builds on tools/belly_mockup.py and tools/gear_layout_mockup.py.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/belly_b_mockup.py
# Writes out/mockup/belly_b_{1_below,2_low_front,3_low_rear,4_front_side,5_slices,6_step,7_ends,8_gear}.png and prints CHECK lines.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wire_lib import *
def load(name, stop, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = {"__file__": os.path.join(HERE, name)}; exec(compile(s, name, "exec"), ns); return ns
P = load("belly_mockup.py", "EYE, UP")
BODY, FLAT, GUT, corner, ease, under, SKIN_V = (P[k] for k in ("BODY", "FLAT", "GUT", "corner", "ease", "under", "_skin"))
PINK, BLUE, GREEN, TAN, GREY = "#c2185b", "#5c8fc4", "#2e7d32", "#c79a3a", "#9aa0a8"
LE, TE = -1.28, .34                                         # the wing edges' slopes in plan
ramp = lambda t: max(0.0, min(1.0, t))
FRONT = {"fade": lambda x, y: ease((3.0 - y)/1.5), "cut": lambda x, y: ramp((2.55 + LE*(x - FLAT) - y)/.40)}
REAR = {"fade": lambda x, y: ease((y + 6.4)/1.5), "cut": lambda x, y: ramp((y + 6.35 - TE*(x - FLAT))/.50)}
def tray(cut=.085, front="fade", rear="fade"):              # cut: how much deeper than today's slope the gutter is
    def fn(x, y):
        if x <= FLAT: return 0.0
        return cut*FRONT[front](x, y)*REAR[rear](x, y)*((x - FLAT)/(GUT - FLAT) if x < GUT else max(0.0, 1 - (x - GUT)/(corner(y) - GUT)))
    return fn
def bent(fn): return Part([v + Z*fn(abs(v.x), v.y) if s else v for v, s in zip(BODY.v, SKIN_V)], BODY.f, GREY)
DOORS = P["SHAPES"][0][3][1:]; FIXED = P["SIDE"] + P["WELL"] + P["VENTS"] + P["REST"]
B = tray(); TODAY, BB = BODY, bent(B)

# ---- checks
base = P["touching"]([TODAY] + DOORS)
def swing(o, deg, x):                                       # a belly bay door about its outer edge
    z = min(v.z for v in o.v if abs(abs(v.x) - .63) < .02); return o.at(about((x, 0, z), Y, deg))
BAY = [(n, p) for n, p in zip(P["NAMES"], DOORS) if "bay_door" in n]
def sweep(b):
    t = tree([b]); return sum(len(t.overlap(tree([swing(p, (-92 if max(v.x for v in p.v) > .3 else 92)*k/8, .63 if max(v.x for v in p.v) > .3 else -.63)]))) for n, p in BAY for k in range(1, 9))
swept0 = sweep(TODAY)
def measure(b, y):
    t = tree([b]); a, g, c = (under(t, x, y) for x in (FLAT + .001, GUT, corner(y) - .01)); ang = lambda p, q: math.degrees(math.atan2(q.z - p.z, q.x - p.x))
    return (g.z - a.z)*100, ang(a, g), ang(g, c)
VARIANTS = [(c, bent(tray(c))) for c in (.05, .085, .12)]
for lab, b in [("today", TODAY)] + [(f"cut {c*100:.1f} cm", b) for c, b in VARIANTS] + [("cut ends front and rear", bent(tray(.085, "cut", "cut")))]:
    hit = {k: v for k, v in P["touching"]([b] + DOORS).items() if v > base[k]}
    print("CHECK", lab, "| new contacts inside:", hit or "none", "| belly bay doors swinging, extra contacts:", max(0, sweep(b) - swept0),
          "| step, wall angle, trunk angle:", {y: "%.1f cm %.0f %.0f" % measure(b, y) for y in (1.0, -.5, -2.0, -4.0)})

# ---- drawing
def slices(v, b, fn, t, step=.5):
    s = tree([b] + DOORS + P["WELL"] + P["VENTS"])
    for i in range(int(11.6/step)):
        y = 4.75 - step*i; run = [h for x in [-1.62 + .03*j for j in range(109)] if (h := under(s, x, y)) and h.z < -.42]
        for p, q in zip(run, run[1:]):
            if (q - p).length > .12: continue
            new = fn and max(fn(abs(k.x), y) for k in (p, q)) > .006; v.seg(p, q, PINK if new else BLUE, 2.4 if new else 1.3, t, step=.03)
def crease(v, b, fn, t, front="fade", rear="fade", wide=2.4):
    s = tree([b] + DOORS)
    for g in (1, -1):
        for x in (FLAT, GUT):
            v.poly([h for j in range(200) if fn(GUT, y := 3.0 - .048*j) > .004 and (h := under(s, g*(x + 1e-3), y))], PINK, wide, t)
        ends = ([2.55, 2.15] if front == "cut" else [], [-6.35, -5.85] if rear == "cut" else [])
        for ys, m in zip(ends, (LE, TE)):
            for y0 in ys: v.poly([h for k in range(15) if (x := FLAT + (corner(y0) - FLAT)*k/14) and (h := under(s, g*x, y0 + m*(x - FLAT)))], PINK, wide, t)
def hatches(v, b, t):
    s = tree([b])
    for y1, y0 in ((1.75, .75), (.45, -.55), (-.85, -1.95), (-3.95, -5.05)):
        a = GUT + .045; e = corner((y0 + y1)/2) - .05; w = e - a; o = [(a, y1), (e, y1 + LE*w*.5), (e, y0 + TE*w), (a, y0)]
        for g in (1, -1): v.poly([h for (ax, ay), (bx, by) in zip(o, o[1:] + o[:1]) for k in range(13) if (h := under(s, g*(ax + (bx - ax)*k/12), ay + (by - ay)*k/12))], GREEN, 1.8, t)
def scene(v, b, fn, cuts=True, hatch=True, front="fade", rear="fade"):
    solid = [b] + DOORS + FIXED; t = tree(solid); v.draw(solid, solid)
    if cuts: slices(v, b, fn, t)
    if fn:
        crease(v, b, fn, t, front, rear)
        if hatch: hatches(v, b, t)
PAIR = ((TODAY, None, "Today (v81)"), (BB, B, "Option B"))
KEY = "Pink = the step.  Blue = slices every 50 cm.  Green = trunk hatches.  Tan = bay and nose gear doors.  Purple = lift fan and hover vents."
S = Sheet(2400, 1960, "Belly option B: from straight below", KEY.replace("  Blue = slices every 50 cm.", ""))
for i, (b, fn, ttl) in enumerate(PAIR):
    y0 = 130 + 910*i; v = View(S, -Z, X, (0, -.6, 0), (1200, y0 + 460), 150, (20, y0 + 45, 2380, y0 + 890)); scene(v, b, fn, cuts=False); S.text(40, y0 + 32, ttl, bold=True, size=32)
S.save("belly_b_1_below")
for name, ttl, eye, mid, k in (("belly_b_2_low_front", "from low in front", (.36, .86, -.36), (0, -.2, -.95), 330), ("belly_b_3_low_rear", "from low behind", (.42, -.82, -.40), (0, -3.7, -.95), 290)):
    S = Sheet(2400, 2060, f"Belly option B: {ttl}", KEY)
    for i, (b, fn, t) in enumerate(PAIR):
        y0 = 130 + 960*i; v = View(S, eye, Z, mid, (1200, y0 + 490), k, (20, y0 + 45, 2380, y0 + 940)); scene(v, b, fn); S.text(40, y0 + 32, t, bold=True, size=32)
    S.save(name)
S = Sheet(2400, 2160, "Belly option B: front and side", "Pink = the step.  Tan = bay and nose gear doors.  Side view: the step shows as a second line above the flat floor.")
for i, (b, fn, ttl) in enumerate(PAIR):
    x0 = 20 + 1185*i; v = View(S, Y, Z, (0, 0, -.35), (x0 + 585, 520), 350, (x0, 175, x0 + 1170, 880)); scene(v, b, fn, cuts=False, hatch=False); S.text(x0 + 20, 165, ttl + ", front", bold=True, size=32)
    y0 = 950 + 600*i; v = View(S, X, Z, (0, -1.1, -.55), (1200, y0 + 330), 215, (20, y0 + 45, 2380, y0 + 580)); scene(v, b, fn, cuts=False); S.text(40, y0 + 32, ttl + ", side (nose right)", bold=True, size=32)
S.text(1225, 905, "From dead ahead the nose and intakes hide nearly all of the step.", "#444", 25)
S.save("belly_b_4_front_side")

MISS = [part(n, "#6b7a99") for n in OBJ if n.startswith("missile")]
def slice_(v, b, y, ghost=None):
    if ghost:
        for q in cut_lines([ghost], (0, y, 0), Y):
            if max(p.z for p in q) < -.4: v.seg(*q, "#999", 1.8, dash="6 6")
    for q in cut_lines([b] + P["SIDE"] + P["WELL"], (0, y, 0), Y): v.seg(*q, "#111", 3)
    for q in cut_lines(DOORS + P["VENTS"], (0, y, 0), Y): v.seg(*q, "#c98a12", 3)
    for q in cut_lines(MISS, (0, y, 0), Y): v.seg(*q, "#6b7a99", 1.6)
def step_dim(S, v, b, y):
    h = measure(b, y)[0]; s = tree([b]); a, g = under(s, FLAT + .001, y), under(s, GUT, y); sg = 1 if v.r.x > 0 else -1
    x = 1.02; p, q = v.px(Vector((sg*x, y, a.z))), v.px(Vector((sg*x, y, g.z))); S.line(v.px(Vector((sg*FLAT, y, a.z))), (p[0] + 12, p[1]), PINK, 1.2); S.line(v.px(Vector((sg*GUT, y, g.z))), (q[0] + 12, q[1]), PINK, 1.2)
    S.line(p, q, PINK, 2.4); S.text(p[0] + 18, p[1] + 4, f"{h:.0f} cm", PINK, 26, bold=True)
S = Sheet(2400, 2420, "Belly option B: slices across the jet (from the front)", "Left = today.  Right = option B, with today dashed.  Pink = step height, floor to gutter.  Tan = doors.  Slate = missiles.  True proportions.")
for j, (y, lab) in enumerate(((2.2, "Lift fan"), (.8, "Front bay, fore part"), (-.5, "Front bay, middle"), (-4.0, "Rear bay"), (-5.8, "Rear bay, aft end: step fading out"))):
    y0 = 140 + 450*j; S.text(40, y0 + 34, lab, bold=True, size=28)
    for i, (b, fn, _) in enumerate(PAIR):
        x0 = 20 + 1185*i; v = View(S, Y, Z, (0, y, -.80), (x0 + 585, y0 + 225), 390, (x0, y0 + 48, x0 + 1170, y0 + 430)); slice_(v, b, y, TODAY if i else None)
        if i: step_dim(S, v, b, y)
S.save("belly_b_5_slices")

S = Sheet(2400, 2300, "Belly option B: how high the step is", "Three heights, measured from the bay floor up to the gutter at the front bay.  Dashed = today.")
for i, (c, b) in enumerate(VARIANTS):
    y0 = 130 + 720*i; h, wa, ta = measure(b, -.5); S.text(40, y0 + 34, f"B{i+1}: {h:.0f} cm step" + ("  (the one drawn so far)" if c == .085 else ""), bold=True, size=32)
    S.text(40, y0 + 74, f"wall {wa:.0f}\u00b0, trunk {ta:.0f}\u00b0, inside corner {180 - wa + ta:.0f}\u00b0", "#444", 25)
    v = View(S, Y, Z, (0, -.5, -.80), (600, y0 + 390), 370, (20, y0 + 90, 1180, y0 + 700)); slice_(v, b, -.5, TODAY); step_dim(S, v, b, -.5)
    v = View(S, (.36, .86, -.36), Z, (0, -.3, -.95), (1790, y0 + 370), 215, (1210, y0 + 45, 2380, y0 + 700)); scene(v, b, tray(c), hatch=False)
S.save("belly_b_6_step")

S = Sheet(2400, 1960, "Belly option B: how the step ends", "Fade = it dies out smoothly.  Cut = a flat ramp whose edges run parallel to the wing's edges.  Blue = slices every 25 cm.  Both stop short of the intake mouth and the vents.")
for i, (kind, note) in enumerate((("fade", "fade"), ("cut", "cut"))):
    fn = tray(.085, kind, kind); b = bent(fn)
    for j, (ttl, eye, mid) in enumerate((("Front end", (.42, .62, -.66), (.55, 2.0, -1.0)), ("Rear end", (.42, -.62, -.66), (.55, -5.7, -1.0)))):
        x0, y0 = 20 + 1185*i, 130 + 910*j; v = View(S, eye, Z, mid, (x0 + 585, y0 + 470), 400, (x0, y0 + 45, x0 + 1165, y0 + 890)); scene(v, b, fn, cuts=False, hatch=False, front=kind, rear=kind); slices(v, b, None, tree([b] + DOORS + FIXED), .25)
        S.text(x0 + 20, y0 + 32, f"{ttl}: {note}", bold=True, size=32)
S.save("belly_b_7_ends")

# ---- with the F-22 style gear: the openings are cut from B's skin
_s = open(os.path.join(HERE, "gear_layout_mockup.py")).read(); _s = _s[:_s.index("print(\"NEAR\"")].replace('[part("body")]', "[SKIN_B]")
_i = _s.index("near, hits, openskin"); _s = _s[:_i]
G = {"__file__": os.path.join(HERE, "gear_layout_mockup.py"), "SKIN_B": Part(BB.v, BB.f, GREY)}; exec(compile(_s, "gear_layout_mockup.py", "exec"), G)
def side_door(n):                                           # swings outwards about its lower or upper edge, 95 degrees
    p = part(n, TAN, 1.6, shut=True); low = "_low" in n; zs = [v.z for v in p.v]; z = min(zs) if low else max(zs)
    e = sorted((v for v in p.v if abs(v.z - z) < .012), key=lambda v: v.y); a, b = e[0], e[-1]; ax = (b - a).normalized(); c = sum(p.v, Vector())/len(p.v)
    sg = max((1, -1), key=lambda g: abs((about(a, ax, g*30) @ c).x)); return lambda t: p.at(about(a, ax, sg*95*t))
SDOOR = [side_door(n) for n in OBJ if n.startswith("bay_door_side")]
def sides(t): return [d(t) for d in SDOOR]
skin_g = tree([G["SKIN"]] + G["WINGS"]); hits, near = {}, {}
for lab, so in (("shut", 0), ("half open", .5), ("open", 1)):
    ds = tree(sides(so))
    for i in range(41):
        ps = both(G["main_leg"](PINK, i/40)); t = tree(ps); m = min(ds.find_nearest(v)[3] for p in ps for v in p.v[::2]); near[lab] = min(near.get(lab, 9), m)
        if ds.overlap(t): hits.setdefault(f"gear vs side bay doors {lab}", []).append(i/40)
        if so == 0 and skin_g.overlap(t): hits.setdefault("gear vs B's skin", []).append(i/40)
        if so == 0 and i < 40 and tree(G["doors"](1)).overlap(t): hits.setdefault("gear vs its open doors", []).append(i/40)
    for k in (.1, .25, .5, .75, 1):
        if ds.overlap(tree(G["doors"](k))): hits.setdefault(f"gear doors vs side bay doors {lab}", []).append(k)
print("CHECK gear with B:", hits or "0 hits", "| gear to side bay doors, cm:", {k: round(v*100) for k, v in near.items()}, "| folded main gear to B's skin %.0f mm" % (1000*min(G["room"](v) for p in G["main_leg"](PINK, 1) for v in p.v)))
stores = tree([part(n) for n in OBJ if n.startswith(("store", "pylon"))])
print("CHECK side bay doors open vs wing stores:", len(tree(sides(1)).overlap(stores)), "| vs B's skin more than vs today's:", len(tree(sides(1)).overlap(tree([BB]))) - len(tree(sides(1)).overlap(tree([TODAY]))))

S = Sheet(2400, 2260, "Belly option B with the F-22 style gear", "Pink = gear down and the step.  Blue = gear folded, seen through the skin.  Orange = gear doors.  Tan = weapon bay doors.  Slate = side bay missiles.")
belly = [b for b in G["BAYS"] if True]; names = [n for n in OBJ if n.startswith("bay_door")]
BELLY = [part(n, TAN, 1.4, shut=True) for n in names if "side" not in n] + [part(n, "#7048e8", 1.2, shut=True) for n in ("fan_door_L", "fan_door_R")] + P["VENTS"]
REST = [q for q in P["REST"]]; SM = [part(n, "#6b7a99", 1.2) for n in OBJ if n.startswith("missile_side")] + [part(n, GREY, .8) for n in OBJ if n.startswith("fan_duct_bay_side")]
for i, down in enumerate((True, False)):
    for j, so in enumerate((0, 1)):
        x0, y0 = 20 + 1185*j, 130 + 700*i; v = View(S, (.52, .56, -.62), Z, (.1, .1, -.95), (x0 + 585, y0 + 370), 128, (x0, y0 + 45, x0 + 1165, y0 + 680))
        gd = both(G["main_leg"](PINK if down else "#1565c0", 0 if down else 1)) + G["nose_leg"](PINK if down else "#1565c0", 0 if down else 1)
        dd = G["doors"](1) + G["NDOOR"](1) if down else [G[k] for k in ("wd", "ld", "wd_l", "ld_l")] + G["NDOOR"](0)
        solid = [G["SKIN"]] + REST + BELLY + sides(so) + dd + (SM if so else []) + (gd if down else []); t = tree(solid); v.draw(solid, solid); crease(v, G["SKIN"], B, t, wide=2.0)
        if not down: v.draw(gd, None)
        S.text(x0 + 20, y0 + 32, f"Gear {'down' if down else 'folded'}, side bay doors {'open' if so else 'shut'}", bold=True, size=30)
yc = (G["main_m"](1) @ G["WHEEL"]).y; S.text(40, 1590, "Slice through the folded wheel, from the front (dashed = today)", bold=True, size=30)
v = View(S, Y, Z, (0, 0, -.42), (1200, 1900), 410, (20, 1610, 2380, 2240))
for q in cut_lines([TODAY], (0, yc, 0), Y):
    if max(p.z for p in q) < -.4: v.seg(*q, "#999", 1.8, dash="6 6")
for q in cut_lines([G["SKIN"]] + G["WINGS"], (0, yc, 0), Y): v.seg(*q, "#111", 3)
for q in cut_lines([G[k] for k in ("wd", "ld", "wd_l", "ld_l")], (0, yc, 0), Y): v.seg(*q, "#d9730d", 5)
for q in cut_lines(BELLY, (0, yc, 0), Y): v.seg(*q, "#c98a12", 3)
v.draw(both(G["main_leg"]("#1565c0", 1)), None)
S.save("belly_b_8_gear")
