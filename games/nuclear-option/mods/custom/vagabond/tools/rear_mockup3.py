# Round 3 wires: vent doors that do not scrape in a nose-up landing, and plates that fill the shut nozzles' corners. For the v80 model
# or later (the earlier rear_mockup scripts need v79). Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/rear_mockup3.py
# Writes out/mockup/rear_{doors,doors_below,plates}.svg and .png; prints the angle each idea touches the ground at, and CLIP lines.
import os
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rear_mockup.py")).read()
exec(_src[:_src.index("# ---- the rest of the jet")])
exec(_src[_src.index("# ---- drawing"):_src.index("VIEWS = (")])
WHEEL_Y, WHEEL_X, WHEEL_R = -3.5, 2.19, .34                  # where the main wheels are in game (build 0.12.0 on), not in the model yet

def touch(points):                                          # degrees nose up until one of the points meets the ground, rolling on the wheels
    def clear(p, t): return WHEEL_R - ((GROUND + WHEEL_R - p.z)*math.cos(t) + (WHEEL_Y - p.y)*math.sin(t))
    lo, hi = 0.0, math.radians(40)
    for _ in range(40):
        t = (lo + hi)/2
        if min(clear(p, t) for p in points) > 0: lo = t
        else: hi = t
    return math.degrees(lo)
def split(p, x):                                            # a closed part cut in two along a line fore and aft
    out = []
    for keep in (1, -1):
        bm = bmesh.new(); vs = [bm.verts.new(q) for q in p.v]
        for f in p.f: bm.faces.new([vs[i] for i in f])
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x + keep*.0015, 0, 0), plane_no=X, clear_inner=keep > 0, clear_outer=keep < 0)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bm.verts.index_update()
        out.append(Part([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], "new")); bm.free()
    return out[1], out[0]                                   # inner (small x) half first
def hinge(p, high):                                         # its edge at the high or low x side: a point, the axis, and the sign that lowers it
    e = (max if high else min)(q.x for q in p.v); pts = sorted((q for q in p.v if abs(q.x - e) < .012), key=lambda q: (round(q.y, 2), q.z))
    a, b = pts[0].copy(), max(pts, key=lambda q: (round(q.y, 2), -q.z)).copy(); a.z -= .012; b.z -= .012; ax = (b - a).normalized(); c = sum(p.v, Vector())/len(p.v)
    return a, ax, min((1, -1), key=lambda g: (about(a, ax, g*30) @ c).z)
def swing(p, high, deg):
    a, ax, sg = hinge(p, high); return lambda h: about(a, ax, sg*deg*h)
inner, outer = part("vent_door1_0", "new"), part("vent_door1_1", "new")
QX = [(min(q.x for q in p.v) + max(q.x for q in p.v))/2 for p in (inner, outer)]
d1, d2 = split(inner, QX[0]); d3, d4 = split(outer, QX[1])
NOW = [(inner, swing(inner, False, 88)), (outer, swing(outer, True, 70))]
def now(h): return [p.at(m(h)) for p, m in NOW]
FOUR = [(d1, swing(d1, False, 88)), (d2, swing(d2, False, 88)), (d3, swing(d3, True, 80)), (d4, swing(d4, True, 70))]
def four(h): return [p.at(m(min(1, max(0, (h - lag)/.9)))) for (p, m), lag in zip(FOUR, (.05, .10, 0, .05))]      # one after another, so they clear each other
def half(h): return [p.at(m(h*45/a)) for (p, m), a in zip(NOW, (88, 70))]
def fold(near, far, high, deg):                              # near hangs from the body; far folds up behind it, away from the exhaust
    m = swing(near, high, deg); a, ax, _ = hinge(far, high); a.z += .034                      # folds with the inner faces together
    c = sum(far.v, Vector())/len(far.v); sg = swing_sign(near, high)
    return lambda h: [near.at(m(h)), far.at(m(h) @ about(a, ax, sg*168*h))]
def swing_sign(p, high): return hinge(p, high)[2]
F1, F2 = fold(d1, d2, False, 88), fold(d4, d3, True, 70)
def bifold(h): return F1(h) + F2(h)
under_ = join([inner, outer], "old").tree()
def beam(x, lean):                                                # what the two middle doors hang from: a thin strip along the opening
    ys = [q.y for q in d2.v if abs(q.x - x) < .02] + [q.y for q in d3.v if abs(q.x - x) < .02]; y0, y1 = min(ys), max(ys); rows = []
    for i in range(11):
        y = min(max(y0 + (y1 - y0)*i/10, y0 + .025), y1 - .025); hit = under_.ray_cast(Vector((x, y, -3)), Z)[0]
        rows.append([Vector((x + lean + dx, y, hit.z + dz)) for dx, dz in ((-.012, .022), (.012, .022), (.012, .031), (-.012, .031))])
    return loft(rows, "fix", caps=True)
beams = [beam(QX[0], -.016), beam(QX[1], .016)]              # over the neighbour's free edge, clear of the hinged one

WALLS = [part(n) for n in OBJ if n.startswith("fan_duct_vent_wall1")]
BODY = part("body"); FINS = [part(n) for n in OBJ if n.startswith("vfin")]
def wheel(x): return loft([[Vector((x + dx, WHEEL_Y + WHEEL_R*math.cos(a), GROUND + WHEEL_R + WHEEL_R*math.sin(a))) for a in (2*math.pi*i/24 for i in range(24))] for dx in (-.1, .1)], "fix", caps=True)
def shut_paddles(deg, s=1): return [part(n + str(s)).at(about(Vector((0, -8.145, AXIS_Z + sg*.17)), X, sg*deg)) for n, sg in (("hood", 1), ("keel", -1))]
LIPS = [part(f"lip_hinge_{n}{s}") for n in ("up", "low") for s in (1, -1)]
SCENE = [BODY] + LIPS + FINS + [part(n) for n in OBJ if n.startswith(("wing", "bay_door", "fan_door"))] + shut_paddles(20) + shut_paddles(20, -1)
TAIL = [q for p in shut_paddles(20) for q in p.v] + BODY.v
IDEAS = (("NOW (v80): two doors per engine", now, []), ("1: four narrow doors", four, beams), ("2: two doors, stopped at 45 degrees", half, []), ("3: folding doors", bifold, []))
ANGLE = {}
for title, fn, _ in IDEAS:
    pts = [q for p in fn(1) for q in p.v]; ANGLE[title] = touch(pts)
    print("TOUCH %-38s %.1f degrees nose up, lowest point %.2f above the ground, door depth below the belly %.2f" % (title, ANGLE[title], min(q.z for q in pts) - GROUND, -1.13 - min(q.z for q in pts)))
print("TOUCH nozzles and tail alone %.1f degrees" % touch(TAIL))
static = [("body", BODY.tree())] + [(f"wall{i}", w.tree()) for i, w in enumerate(WALLS)]
def clip(label, fn, fixed, other=()):
    hits = {}
    for i in range(21):
        ps = fn(i/20); ts = [q.tree(.985) for q in ps]
        for a, t in enumerate(ts):
            for n, o in static[:1] + [(f"beam{j}", b.tree(.985)) for j, b in enumerate(fixed)] + list(other):
                if t.overlap(o): hits.setdefault((a, n), []).append(i*5)
            for b in range(a + 1, len(ts)):
                if t.overlap(ts[b]): hits.setdefault((a, f"door {b}"), []).append(i*5)
    for (a, n), at in hits.items(): print("CLIP", label, "door", a, "vs", n, "at %", at)
    if not hits: print("CLIP", label, "none")
for title, fn, fixed in IDEAS: clip(title, fn, fixed)

# ---- plates that slide out of each paddle to fill the corners beside its tapered tip
def plates(name, sg, out):                                  # out: 0 stowed inside the paddle, 1 slid out
    p = part(name + "1"); tip = min(q.y for q in p.v); end = [q for q in p.v if q.y < tip + .02]; side = [q for q in p.v if q.x < .19 or q.x > .95]
    ty = min(q.y for q in side); x0, x1 = min(q.x for q in p.v), max(q.x for q in p.v); t0, t1 = min(q.x for q in end), max(q.x for q in end)
    face = p.tree(); mid = (t0 + t1)/2
    def z(y): h = face.ray_cast(Vector((mid, max(y, tip + .004), AXIS_Z)), Z*sg)[0]; return h.z + sg*.004
    out_ = []
    for k, (xs, xt) in enumerate(((x0, t0), (x1, t1))):
        n = Vector((abs(tip - ty)*(1 if xt > xs else -1), abs(xt - xs), 0)).normalized()
        slide = n*(abs(xt - xs)*abs(tip - ty)/math.hypot(xt - xs, tip - ty) + .01)*(1 - out); lay = sg*.005*k
        tri = [Vector((x, y, z(y) + lay)) + slide for x, y in ((xs, ty), (xt, tip + .004), (xs, tip + .004))]
        out_.append(loft([tri, [q + Z*sg*.004 for q in tri]], "new", caps=True))
    return [q.at(about(Vector((0, -8.145, AXIS_Z + sg*.17)), X, sg*20*(1 if out else 0))) for q in out_]
def nozzle(shut, ears):
    ps = shut_paddles(20*shut) + (plates("hood", 1, shut) + plates("keel", -1, shut) if ears else [])
    return ps + [mirror(p) for p in ps]
DUCT = [part(n) for n in OBJ if n.startswith("engine_duct")] + [part(f"vent_ramp{s}") for s in (1, -1)]

# ---- drawing
def side_view(svg, title, fn, fixed, cx, cy, half_):
    shape = SCENE + both_([p for p in fn(1)] + fixed) + [wheel(WHEEL_X), wheel(-WHEEL_X)]
    scale, mid = 190, Vector((0, -5.95, -.75)); view(svg, shape, (1, 0, .0102), (0, 0, 1), mid, scale, cx, cy, half_)
    t = math.radians(ANGLE[title]); w, h = half_
    ax, az = WHEEL_Y, GROUND + WHEEL_R; py, pz = ax - WHEEL_R*math.sin(t), az - WHEEL_R*math.cos(t)     # where the wheel stands on the tilted ground
    at = lambda y: (cx + (y - mid.y)*scale, cy - (pz + (py - y)*math.tan(t) - mid.z)*scale)
    a, b = at(-9.05), at(-3.05); svg.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke="#222" stroke-width="2.5"/>')
def both_(ps): return ps + [mirror(p) for p in ps]
LEGEND = "pink = moves,  blue = fixed (wheels where they are in game),  black = the ground when it touches"
svg = []; text(svg, 40, 56, "Vent doors: how far the nose can come up before they touch", 38, "bold"); text(svg, 40, 96, LEGEND + f".   The tail and nozzles alone touch at {touch(TAIL):.0f} degrees.", 24)
for i, (title, fn, fixed) in enumerate(IDEAS):
    cx, cy = 630 + (i % 2)*1250, 420 + (i//2)*600; text(svg, cx - 590, cy - 272, f"{title}:  touches at {ANGLE[title]:.0f} degrees nose up", 29, "bold"); side_view(svg, title, fn, fixed, cx, cy, (600, 260))
save("rear_doors", svg, 2500, 1310)
svg = []; text(svg, 40, 56, "Vent doors open, from behind and from below", 38, "bold"); text(svg, 1500, 56, LEGEND.rsplit(",", 1)[0], 22)
for i, (title, fn, fixed) in enumerate(IDEAS):
    cx = 310 + i*620; shape = SCENE + both_(fn(1) + fixed + WALLS); text(svg, cx - 295, 120, title, 25, "bold")
    view(svg, shape, (0, -1, .02), (0, 0, 1), (0, -8, -.85), 260, cx, 350, (300, 205)); view(svg, shape, (.55, -.70, -.46), (0, 0, 1), (.1, -7.35, -.95), 225, cx, 830, (300, 245))
save("rear_doors_below", svg, 2500, 1100)
svg = []; text(svg, 40, 56, "Plates that fill the nozzle corners: they slide out of each paddle as it shuts", 38, "bold")
for i, (label, h, ears) in enumerate((("NOW, shut", 1, False), ("WITH PLATES, shut", 1, True), ("WITH PLATES, flight (stowed inside the paddles)", 0, True))):
    cx = 415 + i*833; text(svg, cx - 390, 120, label, 27, "bold"); shape = [BODY] + LIPS + FINS + DUCT + nozzle(h, ears)
    view(svg, shape, (.0, -1, .06), (0, 0, 1), (0, -8.4, -.29), 370, cx, 330, (400, 180)); view(svg, shape, (.42, -.80, .42), (0, 0, 1), (0, -8.4, -.25), 340, cx, 760, (400, 220))
save("rear_plates", svg, 2500, 1010)
