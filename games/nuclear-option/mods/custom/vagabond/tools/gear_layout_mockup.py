# Wires of an F-22 style gear laid out for this airframe, not round the Vagrant's parts. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_layout_mockup.py
# Mains: one skewed hinge per leg, no twisting link. The leg splays 28 degrees when down; folded, it lies forward and out, wheel flat
# in the wing root ahead of today's well. Writes out/mockup/gear_layout_{1_down,2_folded,3_swing,4_vagrant}.png, prints FIT lines.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wire_lib import *
DOWN, FOLD, DOOR, OLD, STORE, FAN, SKINC = "#c2185b", "#1565c0", "#d9730d", "#2e7d32", "#6b7a99", "#7048e8", "#9aa0a8"
WEIGHT = Vector((0, -2.3, 0))
# ---- numbers
R, W, STATION = .37, .25, -3.5                              # main wheel radius, width, station
PIVOT, SPLAY, OFF, TILT, SWEEP = Vector((.89, STATION, -.66)), 28, .24, 10, 72       # OFF: wheel outboard of the leg
NR, NW, NP, NFOLD = .25, .17, Vector((0, 3.40, -.62)), 90   # nose wheel and its hinge; folds forward
rad = math.radians
d = Vector((math.sin(rad(SPLAY)), 0, -math.cos(rad(SPLAY)))); L = (PIVOT.z - GROUND - R)/math.cos(rad(SPLAY))
n = Vector((math.sin(rad(TILT)), 0, math.cos(rad(TILT))))   # the axle when folded
_a = math.cos(rad(SWEEP))*n.x; _e = math.asin(math.sin(rad(SPLAY))/math.hypot(_a, n.z)) - math.atan2(_a, n.z)
f = Vector((math.cos(_e)*math.cos(rad(SWEEP)), math.cos(_e)*math.sin(rad(SWEEP)), math.sin(_e)))
cols = lambda a, b, c: Matrix((a, b, c)).transposed()
AXIS, TURN = (cols(f, n, f.cross(n)) @ cols(d, X, d.cross(X)).inverted()).to_quaternion().to_axis_angle()
main_m = lambda t: about(PIVOT, AXIS, math.degrees(TURN)*t)
nose_m = lambda t: about(NP, X, NFOLD*t)
HUB = PIVOT + d*L; WHEEL = HUB + X*OFF
def wheel(c, ax, r, w, col):
    h = w/2
    return [loft([ring(c + ax*s*w, ax, q*r, 32) for s, q in ((-.36, .56), (-.5, .62), (-.5, .90), (-.34, 1), (.34, 1), (.5, .90), (.5, .62), (.36, .56))], col, 1.5, sharp=32),
            loft([ring(c + ax*s*w, ax, q*r, 16) for s, q in ((.30, .50), (.42, .22), (.48, .20))], col, 1.2)]
def main_leg(col, t):
    m = main_m(t); knee = PIVOT + d*L*.56; side = d.cross(X).normalized()
    ps = [tube(PIVOT, knee, .082, col), tube(knee, HUB, .054, col), tube(knee - d*.05, knee + d*.03, .097, col),
          tube(PIVOT - Y*.12, PIVOT + Y*.12, .06, col), tube(HUB - X*.05, WHEEL - X*.02, .048, col)]
    s = side if side.y > 0 else -side                       # torque links on the front, which is the top when folded
    k0, k1, e = knee + s*.09, HUB + s*.05 - d*.05, (knee + HUB)/2 + s*.24
    ps += [tube(k0, e, .022, col, 1.2, n=6), tube(e, k1, .022, col, 1.2, n=6)] + wheel(WHEEL, X, R, W, col)
    return [p.at(m) for p in ps] + brace(m @ (PIVOT + d*L*.40), Vector((1.0, -2.72, -.42)), .53, Vector((-.35, 0, 1)), col, .034)
def brace(a, b, half, bend, col, r):                        # a two-piece folding brace: straight when down, elbow when up
    m = (a + b)/2; h = math.sqrt(max(0, half**2 - ((b - a).length/2)**2)); ax = (b - a).normalized(); u = (bend - ax*bend.dot(ax)).normalized(); e = m + u*h
    return [tube(a, e, r, col, 1.2, n=8), tube(e, b, r, col, 1.2, n=8)]
def nose_leg(col, t):
    m = nose_m(t); hub = Vector((0, NP.y, GROUND + NR)); k = NP.lerp(hub, .5); ax = Vector((0, 0, -1)); fork = hub + Z*(NR + .05)
    ps = [tube(NP, k, .062, col), tube(k, fork, .043, col), tube(NP - X*.15, NP + X*.15, .045, col), tube(k + Z*.05, k - Z*.03, .075, col)]
    for s in (1, -1): ps.append(tube(fork + X*s*.02, hub + X*s*(NW/2 + .025), .024, col, 1.2, n=8))
    ps += wheel(hub, X, NR, NW, col) + [tube(k + Vector((s*.10, .07, .12)), k + Vector((s*.10, .11, .12)), .045, col, 1.1) for s in (1, -1)]      # taxi lights
    return [p.at(m) for p in ps] + brace(m @ (NP + (hub - NP)*.42), Vector((0, 4.05, -.42)), NHALF, Vector((0, .2, 1)), col, .028)
hubs = PIVOT + d*L*.40 - Vector((1.0, -2.72, -.42)); MHALF = hubs.length/2 + .003
NHALF = (NP + (Vector((0, NP.y, GROUND + NR)) - NP)*.42 - Vector((0, 4.05, -.42))).length/2 + .003
_b = brace
def brace(a, b, half, bend, col, r): return _b(a, b, MHALF if half == .53 else half, bend, col, r)

# ---- skin: today's main wells closed over, the new openings cut
near_old = lambda p: 1.17 < abs(p.x) < 2.03 and -5.93 < p.y < -3.12 and p.z < -.12
hidden = lambda a, b: near_old(a) and near_old(b)
WX0, WX1, LX = 1.215, 2.02, .885                                      # wheel door: from the crease under the wing root to its hinge
WHEEL_D = [(WX0, -3.20), (WX1, -2.93), (WX1, -2.36), (1.50, -2.07), (WX0, -2.235)]     # aft edge on the wing's trailing edge angle
LEG_D = [(LX, -3.72), (WX0, -3.53), (WX0, -2.45), (LX, -3.34)]                        # leg door: the body's side below the wing root
def opened(ps, outlines):                                   # cuts outlines (seen from below, both sides) out of the underside
    bm = bmesh.new()
    for p in ps:
        vs = [bm.verts.new(q) for q in p.v]
        for q in p.f:
            try: bm.faces.new([vs[i] for i in q])
            except ValueError: pass
    bm.normal_update(); pieces = []
    def inside(c, o):
        r = False
        for (ax, ay), (bx, by) in zip(o, o[1:] + o[:1]):
            if (ay > c.y) != (by > c.y) and c.x < ax + (bx - ax)*(c.y - ay)/(by - ay): r = not r
        return r
    for o in outlines:
        for g in (1, -1):
            q = [(g*x, y) for x, y in o]; lo = [min(p[i] for p in q) - .02 for i in (0, 1)]; hi = [max(p[i] for p in q) + .02 for i in (0, 1)]
            pick = lambda: [t for t in bm.faces if t.normal.z < -.05 and t.calc_center_median().z < -.15 and all(min(v.co[i] for v in t.verts) < hi[i] and max(v.co[i] for v in t.verts) > lo[i] for i in (0, 1))]
            for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
                fs = pick(); bmesh.ops.bisect_plane(bm, geom=fs + list({e for t in fs for e in t.edges}) + list({v for t in fs for v in t.verts}), plane_co=(ax, ay, 0), plane_no=(by - ay, ax - bx, 0))
                bm.normal_update()
            out = [t for t in pick() if inside(t.calc_center_median(), q)]; idx = {}; v = []; ff = []
            for t in out:
                for u in t.verts:
                    if u not in idx: idx[u] = len(v); v.append(u.co.copy())
                ff.append([idx[u] for u in t.verts])
            pieces.append(Part(v, ff, DOOR, 2.0)); bmesh.ops.delete(bm, geom=out, context="FACES")
    idx = {v: i for i, v in enumerate(bm.verts)}
    return Part([v.co for v in bm.verts], [[idx[v] for v in t.verts] for t in bm.faces], SKINC, 1.0, hide=hidden), pieces
def weld(ps):                                               # body and today's shut wheel doors as one skin, without the seam
    return [part("body")] + [part(q, shut=True) for q in ("well_door1", "well_door-1")]
SKIN, (wd, wd_l, ld, ld_l) = opened(weld(0), [WHEEL_D, LEG_D])
WINGS = [part("wingR", SKINC), part("wingL", SKINC)]
wd_open = lambda t: wd.at(about((WX1, 0, max(v.z for v in wd.v if v.x > WX1 - .01)), Y, -98*t)) if t else wd
_low = [v for v in ld.v if v.x < LX + .005]; _z = sum(v.z for v in _low)/len(_low)
ld_open = lambda t: ld.at(about((LX, 0, _z), Y, 155*t)) if t else ld       # hangs from its lower inboard edge, inside of the leg
doors = lambda t: both([wd_open(t), ld_open(t)])
NDOOR = lambda t: [part(q, DOOR, 2.0, shut=not t) for q in ("well_door_nose1", "well_door_nose-1")]
REST = [part(q, SKINC) for q in OBJ if re.match(r"canopy|vfin|lip-?1|throat|hood|keel|lip_hinge|gun|vent_door|fan_door", q)]
BAYS = [part(q, "#c79a3a", 1.2) for q in OBJ if q.startswith("bay_door")]
AIR = [SKIN] + WINGS + REST + BAYS
STORES = [part(q, STORE, .7) for q in OBJ if q.startswith(("missile", "store", "pylon"))]
shut_skin = tree([style(SKIN, SKINC), wd, ld, wd_l, ld_l] + WINGS + BAYS + NDOOR(0) + [q for q in REST if 1])

# ---- checks
def verts(ps): return [v for p in ps for v in p.v]
def room(p):
    a, b = shut_skin.ray_cast(Vector((p.x, p.y, 3)), -Z)[0], shut_skin.ray_cast(Vector((p.x, p.y, -3)), Z)[0]
    if not a or p.z > a.z or p.z < b.z: return -shut_skin.find_nearest(p)[3]
    return shut_skin.find_nearest(p)[3]
for lab, ps in (("main leg and wheel", main_leg(FOLD, 1)), ("nose leg and wheel", nose_leg(FOLD, 1))): print("FIT folded", lab, "least room to the skin %.0f mm" % (min(room(q) for q in verts(ps))*1000))
SOLID = {k: tree([part(q) for q in OBJ if q.startswith(k)]) for k in ("missile_side", "missile_rear", "store", "pylon", "bay_door_side", "bay_door_rear", "fan_duct_bay_side", "fan_duct_bay_rear", "nacelle", "engine_duct", "vent_door", "fan_duct_vent", "fan_duct_bay_wellnose")}
SOLID["lift fan duct"] = tree([part("fan_duct"), part("fan_duct_rim_fan_door_R"), part("fan_duct_rim_fan_door_L")]); SOLID["rear bay doors open"] = tree([part(f"bay_door_rear{s}").at(about((s*.63, 0, -1.13), Y, s*-92)) for s in (1, -1)])
near, hits, openskin = {}, {}, tree([SKIN] + WINGS)
for i in range(41):
    t = i/40; gear = {"main": main_leg(DOWN, t), "nose": nose_leg(DOWN, t)}
    for g, ps in gear.items():
        for k, s in SOLID.items():
            m = min(s.find_nearest(v)[3] for v in verts(ps)[::2])
            if m < near.get((g, k), (9,))[0]: near[g, k] = (m, t)
            if s.overlap(tree(ps)): hits.setdefault(f"{g} vs {k}", []).append(round(t, 2))
        if openskin.overlap(tree(ps)) and g == "main": hits.setdefault("main vs skin beside its opening", []).append(round(t, 2))
        ds = tree(([wd_open(1), ld_open(1)] if g == "main" else NDOOR(1)))
        if ds.overlap(tree(ps)): hits.setdefault(f"{g} vs its open doors", []).append(round(t, 2))
for a, b in (("wheel door", wd_open), ("leg door", ld_open)):
    for k in (.05, .15, .25, .5, .75, 1):
        if tree([b(k)]).overlap(tree(main_leg(FOLD, 1))): hits.setdefault(f"{a} vs the folded leg", []).append(k)
        for q, s in list(SOLID.items()) + [("skin", None)]:
            if s and s.overlap(tree([b(k)])): hits.setdefault(f"{a} vs {q}", []).append(k)
print("CLIP main and nose gear, whole swing:", hits or "0 hits")
print("NEAR", {f"{g} {k}": f"{m*100:.0f} cm at {t:.0%}" for (g, k), (m, t) in sorted(near.items(), key=lambda q: q[1][0])[:9]})
def margin(half, my, ny, cy=WEIGHT.y): a = math.atan(half/(ny - my)); return (ny - cy)*math.sin(a)
print("TIP sideways margin: new %.2f, in-game test %.2f, 0.10.0 %.2f" % (margin(WHEEL.x, STATION, NP.y), margin(2.19, -3.5, 3.5), margin(1.86, -5.5, 4.6, -.59)))
print("LAYOUT wheel down", [round(q, 2) for q in WHEEL], "folded", [round(q, 2) for q in main_m(1) @ WHEEL], "turn %.0f deg" % math.degrees(TURN), "axis", [round(q, 2) for q in AXIS], "leg %.2f" % L, "nose load %.0f%%" % (100*(WEIGHT.y - STATION)/(NP.y - STATION)), "tip back angle %.0f" % math.degrees(math.atan2(STATION and 1.2, -GROUND)))
VAG = [n for n in OBJ if re.search(r"gear_|wheel", n) and "door" not in n]
_tray = lambda x: 0 if x < .665 else .085*((x - .665)/.085 if x < .75 else max(0, 1 - (x - .75)/.39))     # belly option B: how far its gutter comes up
print("BELLY B: least room under the folded leg %.0f mm" % (1000*min(v.z - h.z - _tray(v.x) for v in verts(main_leg(FOLD, 1)) if v.x < 1.14 and (h := shut_skin.ray_cast(Vector((v.x, v.y, -3)), Z)[0]))))
print("DOORS lowest z", round(min(v.z for v in verts(doors(1))), 2))

# ---- sheet 1: down
def ground(v, a, b): v.poly([Vector(a), Vector(b)], "#222", 1.6, dash="12 9")
S = Sheet(2400, 2560, "Landing gear, F-22 style layout: DOWN", "Pink = gear.  Orange = gear doors.  Tan = weapon bay doors (shut).  Grey = today's skin (v81), today's main wells closed over.")
gd = both(main_leg(DOWN, 0)) + nose_leg(DOWN, 0); dr = doors(1) + NDOOR(1); solid = AIR + gd + dr
v = View(S, (.62, .62, -.42), Z, (0, -.6, -.5), (1150, 640), 128); S.text(40, 170, "From below, ahead and to the side", bold=True, size=28)
v.draw(AIR + STORES + gd + dr, solid + STORES)
v = View(S, Y, Z, (0, 0, -.5), (1200, 1420), 250, (30, 1150, 2370, 1900)); S.text(40, 1150, "Front", bold=True, size=28)
v.draw(AIR + gd + dr, solid); ground(v, (-4.6, 0, GROUND), (4.6, 0, GROUND))
q = GROUND - .16; S.dim(v.px(Vector((-WHEEL.x, 0, q))), v.px(Vector((WHEEL.x, 0, q))), f"track {2*WHEEL.x:.2f} m", dy=30)
a = v.px(Vector((PIVOT.x, 0, -1.25))); g = 1 if v.r.x > 0 else -1; S.text(1262, 1650, f"leg out {SPLAY}\u00b0", DOWN, 24)
S.note((1850, 1580), v.px(Vector((g*2.08, -2.7, -.75))), "wheel door, hinged outboard", DOOR)
v = View(S, X, Z, (0, -.5, -.3), (1200, 2160), 128); S.text(620, 1985, "Side (nose right)", bold=True, size=28)
v.draw(AIR + gd + dr, solid); ground(v, (0, -9.4, GROUND), (0, 8.4, GROUND)); p = v.px(WEIGHT + Z*-.1)
S.b.append(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="12" fill="white" stroke="#111" stroke-width="4"/>'); S.text(p[0] + 20, p[1] - 12, "weight")
q = GROUND - .3; S.dim(v.px(Vector((0, STATION, q))), v.px(Vector((0, NP.y, q))), f"wheelbase {NP.y - STATION:.1f} m", dy=32)
S.save("gear_layout_1_down")

# ---- sheet 2: folded
S = Sheet(2400, 2620, "Landing gear, F-22 style layout: FOLDED", "Blue = folded gear, seen through the skin.  Orange = gear doors (shut).  Tan = weapon bay doors.  Purple = lift fan and hover vents.  Slate = missiles.")
gu = both(main_leg(FOLD, 1)) + nose_leg(FOLD, 1); sd = [wd, ld, wd_l, ld_l] + NDOOR(0)
FANS = [part(q, FAN, 1.0) for q in OBJ if re.match(r"fan_door_[LR]|vent_door", q)]
air2 = [q for q in AIR if q not in REST] + [part(q, SKINC) for q in OBJ if re.match(r"vfin|hood|keel|lip-?1", q)]
v = View(S, -Z, X, (0, -.45, 0), (1200, 720), 138, (30, 185, 2370, 1290)); S.text(40, 170, "From below", bold=True, size=28)
v.draw(air2 + FANS + sd, air2 + FANS + sd); v.draw([q for q in STORES], None); v.draw(gu, None)
right = 1 if v.px(X)[1] < v.px(-X)[1] else -1
for g in (1, -1): v.poly([Vector((g*2.2, -5.9, -1)), Vector((g*2.2, 0, -1))], "#c62828", 2.0, dash="14 8")
S.note((1360, 1180), v.px(Vector((-right*2.2, -.6, 0))), "wing joint (x 2.2): nothing crosses it", "#c62828")
S.note((560, 1230), v.px(main_m(1) @ WHEEL if right < 0 else Vector((-(main_m(1) @ WHEEL).x, (main_m(1) @ WHEEL).y, 0))), "wheel flat in the wing root", FOLD)
S.text(40, 1400, "Slice through the folded wheel (seen from the front)", bold=True, size=28)
yc = (main_m(1) @ WHEEL).y; v = View(S, Y, Z, (0, 0, -.35), (1200, 1690), 420, (30, 1425, 2370, 2090))
for q in cut_lines([SKIN, wd, wd_l, ld, ld_l] + WINGS + BAYS, (0, yc, 0), Y): v.seg(*q, "#333", 2.4)
for q in cut_lines([wd, wd_l, ld, ld_l], (0, yc, 0), Y): v.seg(*q, DOOR, 5)
for q in cut_lines([part(k) for k in OBJ if k.startswith("fan_duct_bay_") and "well" not in k], (0, yc, 0), Y): v.seg(*q, "#c79a3a", 2)
for q in cut_lines([part(k) for k in OBJ if k.startswith(("missile", "store"))], (0, yc, 0), Y): v.seg(*q, STORE, 2)
v.draw([q for q in gu if max(k.y for k in q.v) > yc - 1.3 and min(k.y for k in q.v) < 0], None)
S.text(1200, 2000, "rear weapon bay", "#8a6d1f", 24, anchor="middle")
v = View(S, X, Z, (0, -.5, -.2), (1200, 2360), 128, (30, 2100, 2370, 2620)); S.text(620, 2135, "Side, see-through (nose right)", bold=True, size=28)
v.draw(AIR + FANS, AIR); v.draw([q for q in NDOOR(0)], None); v.draw([part("fan_duct", FAN, 1.0)], None); v.draw([q for q in gu if max(k.x for k in q.v) > -.3], None); v.draw([wd, ld], None)
S.note((1500, 2590), v.px(Vector((0, 4.3, -.7))), "nose leg folds forward into today's nose well", FOLD); S.note((640, 2590), v.px(Vector((1.2, -2.9, -.4))), "main leg folds forward and out", FOLD)
S.save("gear_layout_2_folded")

# ---- sheet 3: the swing
S = Sheet(2400, 1500, "Landing gear, F-22 style layout: how it folds", "One hinge per leg, 106 degrees of turn; the wheel goes flat by itself because the hinge is skewed. Doors open first and shut last.")
for i, t in enumerate((0, .4, .75, 1)):
    x0 = 30 + (i % 2)*1180; y0 = 130 + (i//2)*680; b = (x0, y0, x0 + 1150, y0 + 650); ps = main_leg(DOWN, t) if t < 1 else main_leg(FOLD, 1); dd = [wd_open(1), ld_open(1)] if t < 1 else [wd, ld]
    v = View(S, (.75, .55, -.55), Z, (1.35, -2.9, -.80), (x0 + 575, y0 + 345), 275, b); base = [SKIN, WINGS[0]] + BAYS
    v.draw(base + ps + dd, base + ps + dd) if t < 1 else (v.draw(base + dd, base + dd), v.draw(ps, None))
    S.text(x0 + 10, y0 + 30, ("Down", "40% folded", "75% folded", "Folded, doors shut (see-through)")[i], bold=True, size=28)
S.save("gear_layout_3_swing")

# ---- sheet 4: why not the Vagrant's gear: its right leg at the in-game test position, folded as src/gear.py folds it
_v = lambda k: [q.co for q in OBJ[k].data.vertices]; s1 = _v("VTOLTrainer1_gear_R_sprung"); top = max(q.z for q in s1); hi = [q for q in s1 if q.z > top - .12]; mount = sum(hi, Vector())/len(hi)
un = _v("VTOLTrainer1_gear_R_unsprung"); mid = Vector(((min(q.x for q in un) + max(q.x for q in un))/2, (min(q.y for q in un) + max(q.y for q in un))/2, 0))
RIGHT = [k for k in VAG if min(q.x for q in _v(k)) > .5]
def vag(fold, col, dx=.33, dy=2.0):
    out = []
    for k in RIGHT:
        m = Matrix.Translation((dx, dy, -.2 if fold else 0)) @ about(mount, X, fold)
        if fold and re.search("wheel|unsprung", k): m = m @ about(mid, Z, -90)
        out.append(part(k, col, 1.2, shut=True).at(m))
    return out
best = max(((min(room(q) for q in verts(vag(a, OLD))), a) for a in range(84, 101, 2))); vg = vag(best[1], OLD)
out_ = [q for q in verts(vg) if room(q) < 0]; print("VAGRANT best fold angle %d deg, sticks out of the skin by %.0f mm, wheel x %.2f to %.2f, y %.2f to %.2f" % (best[1], -best[0]*1000, *(g(q[i] for k, p in zip(RIGHT, vg) if "wheel" in k for q in p.v) for i in (0, 1) for g in (min, max))))
S = Sheet(2400, 1560, "Why the Vagrant gear does not fit", "Green = Vagrant leg folded, at the in-game test position.  Red = points outside the skin.  Blue = the F-22 style leg.  Dashed red = wing joint.")
for i, (ps, ttl) in enumerate(((vg, "Vagrant gear, folded"), (main_leg(FOLD, 1), "F-22 style gear, folded"))):
    x0 = 30 + i*1180; v = View(S, -Z, X, (1.6, -3.0, 0), (x0 + 575, 530), 215, (x0, 205, x0 + 1150, 860)); flip = v.px(X)[1] < v.px(-X)[1]
    plain = [Part(q.v, q.f, SKINC, 1.0, hide=hidden) for q in weld(0)]; base = (plain if i == 0 else [SKIN]) + WINGS + BAYS; old = [part("well_door1", "#777", 1.6, shut=True)]
    dd = old if i == 0 else [wd, ld]; v.draw(base + dd + STORES, base + dd + STORES); v.draw(ps, None); v.poly([Vector((2.2, -5.9, -1)), Vector((2.2, 0, -1))], "#c62828", 2.0, dash="14 8")
    S.text(x0 + 10, 185, ttl + ", from below", bold=True, size=28)
    yc = sum(q.y for q in verts(ps[-4 if i else 0:][:1] if 0 else [p for k, p in zip(RIGHT, ps) if "wheel" in k] if i == 0 else [main_leg(FOLD, 1)[7]]))/max(1, len(verts([p for k, p in zip(RIGHT, ps) if "wheel" in k] if i == 0 else [main_leg(FOLD, 1)[7]])))
    v = View(S, Y, Z, (1.75, 0, -.2), (x0 + 575, 1180), 500, (x0, 960, x0 + 1150, 1440)); S.text(x0 + 10, 950, "Slice through its wheel", bold=True, size=28)
    for q in cut_lines([SKIN, wd, ld] + WINGS, (0, yc, 0), Y): v.seg(*q, "#333", 2.4)
    w = [p for k, p in zip(RIGHT, ps) if "wheel" in k] if i == 0 else main_leg(FOLD, 1)[7:9]; v.draw(w, None)
    if i == 0:
        for q in out_:
            p = v.px(q)
            if v.inside(p) and abs(q.y - yc) < .45: S.b.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="3.5" fill="#c62828"/>')
S.text(40, 1500, "Vagrant: sticks out %d mm at its best fold angle, its wheel crosses the wing joint, today's well is in the wrong place, and it needs a twisting link." % round(-best[0]*1000), "#111", 26)
S.save("gear_layout_4_vagrant")
