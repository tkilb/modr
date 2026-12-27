# Wires of an F-22 style gear whose mains fold straight OUTWARD, on belly A2. One plain hinge per leg, along the jet. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_outward_mockup.py
# Writes out/mockup/gear_outward_{1_down,2_folded,3_swing,4_doors}.png and prints CHECK lines.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
def load(name, stop, ns=None, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = dict(ns or {}, __file__=os.path.join(HERE, name)); exec(compile(s, name, "exec"), ns); return ns
Q = load("belly_a_mockup.py", "# ---- checks"); A2, P_, BAYN = Q["A2"], Q["P"], Q["BAYN"]
PINK, FOLD, DOORC, TAN, FAN, GREY, SLATE, RED = "#c2185b", "#1565c0", "#d9730d", "#c79a3a", "#7048e8", "#9aa0a8", "#6b7a99", "#c62828"
# ---- numbers. Wheels: FS-12 Revoker main (.846 x .261) at 87 %, A-19 Brawler nose (.653 x .212) at 77 %
R, W, ST, OFF = .368, .227, -3.6, .185
P, ZF = Vector((.82, ST, -.78)), -.07                       # the hinge; height of the folded wheel's middle
WHEEL = Vector((P.x + ZF - P.z, ST, GROUND + R)); HUB = WHEEL - X*OFF; EF = Vector((1.03, ST, -.29))      # EF: the leg's elbow when folded, above the wing root crease
E = P + Vector((EF.z - P.z, 0, -(EF.x - P.x))); HX = 2.29; WOPEN, LX = 95, .885
def normal(p, f):
    n = Vector()
    for i in range(1, len(f) - 1): n += (p.v[f[i]] - p.v[f[0]]).cross(p.v[f[i+1]] - p.v[f[0]])
    return n.normalized()
def outer(p): return Part(p.v, [f for f in p.f if normal(p, f).z < -.3], p.col, p.wide)      # today's main doors without their inner face: here they are plain skin
G = load("gear_layout_mockup.py", "# ---- checks", {"SKIN_B": A2.body, "OUTER": outer}, [
    ('[part("body")] + [part(q, shut=True) for q in ("well_door1", "well_door-1")]', "[SKIN_B, part('wingR'), part('wingL')] + [OUTER(part(q, shut=True)) for q in ('well_door1', 'well_door-1')]"), ('WINGS = [part("wingR", SKINC), part("wingL", SKINC)]', "WINGS = []"),
    ("NR, NW, NP, NFOLD = .25, .17,", "NR, NW, NP, NFOLD = .2515, .163,"), ("-98*t", f"-{WOPEN}*t"), ("WX0, WX1, LX = 1.215, 2.02, .885", f"WX0, WX1, LX = 1.215, {HX}, {LX}"),
    ("WHEEL_D = [(WX0, -3.20), (WX1, -2.93), (WX1, -2.36), (1.50, -2.07), (WX0, -2.235)]", "WHEEL_D = [(WX0, -4.39), (WX1, -4.025), (WX1, -3.175), (WX0, -2.81)]"),
    ("LEG_D = [(LX, -3.72), (WX0, -3.53), (WX0, -2.45), (LX, -3.34)]", "LEG_D = [(LX, -3.83), (WX0, -3.94), (WX0, -2.92), (LX, -3.26)]")])
main_m = lambda t: about(P, Y, -90*t)
def main_leg(col, t):
    m = main_m(t); d = (HUB - E).normalized(); k = E.lerp(HUB, .52)
    ps = [tube(P - Y*.14, P + Y*.14, .058, col), tube(P, E, .068, col), tube(E - d*.055, k, .068, col), tube(k - d*.05, k + d*.03, .080, col), tube(k, HUB, .046, col), tube(HUB - X*.045, WHEEL - X*.02, .045, col)]
    k0, k1, e = k + Y*.08, HUB + Y*.045 - d*.04, (k + HUB)/2 + Y*.20                # torque links, on the front
    ps += [tube(k0, e, .02, col, 1.2, n=6), tube(e, k1, .02, col, 1.2, n=6), tube(E, P + Y*.60, .032, col, 1.2, n=8), tube(P + Y*.55, P + Y*.65, .045, col, 1.2)] + G["wheel"](WHEEL, X, R, W, col)
    a, b = Vector((.76, ST - .22, -.30)), m @ (P.lerp(E, .6) - Y*.09); return [p.at(m) for p in ps] + [tube(a, a.lerp(b, .55), .036, col, 1.2, n=8), tube(a.lerp(b, .5), b, .022, col, 1.2, n=8)]       # the ram
nose_leg, SKIN0 = G["nose_leg"], G["SKIN"]
rib = lambda p, f: abs(normal(p, f).x) > .8 and all(abs(abs(p.v[i].x) - 2.2) < .03 for i in f)
RIBS = Part(SKIN0.v, [f for f in SKIN0.f if rib(SKIN0, f)]); SKIN = Part(SKIN0.v, [f for f in SKIN0.f if not rib(SKIN0, f)], SKIN0.col, SKIN0.wide, SKIN0.sharp, SKIN0.hide)    # the wing joint's end walls get a notch
wd, ld, wd_l, ld_l = (G[k] for k in ("wd", "ld", "wd_l", "ld_l"))
class Door(Part):                                           # draws only its outline and real folds, not the seams of today's door that lie inside it
    def __init__(s, p, keep): super().__init__(p.v, p.f, p.col, p.wide, p.sharp); s.keep = keep
    def at(s, m): return Door(super().at(m), s.keep)
    def edges(s): return {k: n for k, n in super().edges().items() if k in s.keep}
def outlined(p, o):
    def off(q): return min((Vector((abs(q.x), q.y)) - Vector(a).lerp(Vector(b), max(0, min(1, (Vector((abs(q.x), q.y)) - Vector(a)).dot(Vector(b) - Vector(a))/(Vector(b) - Vector(a)).length_squared)))).length for a, b in zip(o, o[1:] + o[:1]))
    e = Part.edges(p); return Door(p, {k for k, n in e.items() if off((p.v[k[0]] + p.v[k[1]])/2) < .004 or len(n) == 2 and n[0].angle(n[1], 0) > .3})
wd, wd_l = outlined(wd, G["WHEEL_D"]), outlined(wd_l, G["WHEEL_D"]); ld, ld_l = outlined(ld, G["LEG_D"]), outlined(ld_l, G["LEG_D"])
def hung(p, x, deg):                                        # a door on the true line of its hinge edge, the pins 6 mm below the skin
    e = sorted((v for v in p.v if abs(v.x - x) < .004), key=lambda v: v.y); a, b = e[0] - Z*.006, e[-1] - Z*.006; return lambda t: p.at(about(a, (b - a).normalized(), deg*t)) if t else p
G["wd_open"], G["ld_open"] = hung(wd, HX, -WOPEN), hung(ld, LX, 150); doors = lambda t: both([G["wd_open"](t), G["ld_open"](t)])
raw = Q["RAW"]; NOPEN = [Part([OBJ[n].matrix_world @ Q["lift"](A2.fn, u) for u in p.v], p.f, DOORC, 2.0) for n, p in raw.items() if n.startswith("well_door_nose")]; NSHUT = [style(p, DOORC, 2.0) for n, p in A2.door.items() if "nose" in n]
def side_door(n):                                           # swings outwards about its lower or upper edge, 95 degrees
    p = part(n, TAN, 1.6, shut=True); zs = [v.z for v in p.v]; z = min(zs) if "_low" in n else max(zs); e = sorted((v for v in p.v if abs(v.z - z) < .012), key=lambda v: v.y); a, c = e[0], sum(p.v, Vector())/len(p.v)
    ax = (e[-1] - a).normalized(); sg = max((1, -1), key=lambda g: abs((about(a, ax, g*30) @ c).x)); return lambda t: p.at(about(a, ax, sg*95*t))
SDOOR = [side_door(n) for n in OBJ if n.startswith("bay_door_side")]; sides = lambda t: [d(t) for d in SDOOR]
BELLY = [p for n, p in A2.door.items() if "nose" not in n]; BOPEN = [A2.swung(n, 92) for n in BAYN]
FIX = P_["REST"]; FIX = [p for p in FIX if not any(p.v[0] == OBJ[w].matrix_world @ OBJ[w].data.vertices[0].co for w in ("wingR", "wingL"))]; VENTS = P_["VENTS"]
STORES = [part(n, SLATE, .9) for n in OBJ if n.startswith(("store", "pylon"))]; MISS = [part(n, SLATE, .9) for n in OBJ if n.startswith("missile")]

# ---- checks, right side for the main leg (the left mirrors it)
verts = lambda ps: [v for p in ps for v in p.v]
shut = tree([SKIN, wd, ld, wd_l, ld_l] + BELLY + NSHUT)
def room(p):
    a, b = (shut.ray_cast(Vector((p.x + .007, p.y + .009, z)), Z if z < 0 else -Z)[0] for z in (3, -3));      # a little aside, so a ray never slips through a seam
    r = shut.find_nearest(p)[3]; return -r if not a or not b or p.z > a.z or p.z < b.z else r
WHOLE = {k: tree(v) for k, v in {"skin beside the openings": [SKIN], "wheel door open": [G["wd_open"](1)], "leg door open": [G["ld_open"](1)], "belly doors shut (A2)": BELLY, "belly bay doors open (A2)": BOPEN, "side bay doors shut": sides(0), "side bay doors half open": sides(.5), "side bay doors open": sides(1), "nose doors open": NOPEN, "pylons": [part(n) for n in OBJ if n.startswith("pylon")], "wing missiles and launchers": [part(n) for n in OBJ if n.startswith("store")], "bay missiles": MISS}.items()}
SKIP = re.compile(r"body|wing|well|gear|wheel|bay_door|fan_door|store|pylon|missile"); INSIDE = {n: tree([part(n)]) for n in OBJ if not SKIP.search(n)}
OLDWELL = {n: tree([part(n)]) for n in OBJ if "well" in n and "nose" not in n and "door" not in n and "seal" not in n and not n.endswith("-1")}
hits, near = {}, {}
for i in range(61):
    t = i/60
    for g, ps in (("main", main_leg(PINK, t)), ("nose", nose_leg(PINK, t))):
        tr, vs = tree(ps), verts(ps)
        for k, s in list(WHOLE.items()) + list(INSIDE.items()):
            if g == "nose" and k == "skin beside the openings" or g == "main" and i == 60 and "door open" in k and "side" not in k: continue
            if s.overlap(tr): hits.setdefault(f"{g} vs {k}", []).append(round(t, 2))
            m = min(s.find_nearest(v, 3)[3] or 9 for v in vs[::2] if True) if k in WHOLE or any(q in k for q in ("fan_duct", "vent", "nacelle", "roll")) else 9
            if m < near.get((g, k), (9,))[0]: near[g, k] = (m, t)
for nm, op in (("wheel door", G["wd_open"]), ("leg door", G["ld_open"])):
    for k in (.03, .08, .15, .25, .4, .55, .7, .85, 1):
        d = tree([op(k)]); ob = {q: s for q, s in WHOLE.items() if q not in ("wheel door open", "leg door open")}
        for q, s in list(ob.items()) + list(INSIDE.items()) + [("folded main leg", tree(main_leg(FOLD, 1)))] + ([("main leg down", tree(main_leg(PINK, 0)))] if k == 1 else []):
            if (q != "skin beside the openings" or .1 < k) and s.overlap(d): hits.setdefault(f"{nm} vs {q}", []).append(k)
        if k == 1:
            for q in ("wing missiles and launchers", "pylons", "belly bay doors open (A2)", "side bay doors open"): near[nm, q] = (min(WHOLE[q].find_nearest(v)[3] for v in op(1).v), 1)
        if nm == "leg door" and d.overlap(WHOLE["wheel door open"]): hits.setdefault("leg door vs open wheel door", []).append(k)
        if nm == "wheel door" and k > .1 and d.overlap(tree([ld])): hits.setdefault("wheel door vs shut leg door", []).append(k)
print("CHECK joint walls to notch, crossed at:", [i/20 for i in range(21) if tree([RIBS]).overlap(tree(main_leg(PINK, i/20)))])
print("CHECK hits:", hits or "none")
print("CHECK nearest cm:", {f"{a} / {b}": f"{m*100:.1f} at {t:.0%}" for (a, b), (m, t) in sorted(near.items(), key=lambda q: q[1][0]) if m < 1.2})
sw = [min(WHOLE["wing missiles and launchers"].find_nearest(v)[3] for p in main_leg(PINK, i/60) for v in p.v) for i in range(61)]; TB = sw.index(min(sw))/60
print("CHECK folded room mm:", {k: round(1000*min(room(v) for v in verts(ps))) for k, ps in (("wheel", main_leg(FOLD, 1)[10:12]), ("leg", main_leg(FOLD, 1)[:10]), ("ram", main_leg(FOLD, 1)[12:]), ("nose", nose_leg(FOLD, 1)))})
print("CHECK today's well walls the folded or swinging gear crosses:", {n: round(sum(bool(s.overlap(tree(main_leg(PINK, i/10)))) for i in range(11))) for n, s in OLDWELL.items() if any(s.overlap(tree(main_leg(PINK, i/10))) for i in range(11))} or "none")
_h, _w = HUB, WHEEL
for ext in (.04, .08, .12, .16):                            # a strut that hangs longer in the air than on the ground
    HUB, WHEEL = _h - Z*ext, _w - Z*ext; bad = sorted({k for i in range(41) for k, s_ in WHOLE.items() if not (i == 40 and k.endswith("door open")) and s_.overlap(tree(main_leg(PINK, i/40)))})
    print(f"CHECK leg {ext*100:.0f} cm longer while folding:", bad or "still clear", "| to the wheel door %.1f cm, to a missile %.0f cm" % tuple(100*min(WHOLE[k].find_nearest(v)[3] for i in range(39) for p in main_leg(PINK, i/40)[10:12] for v in p.v) for k in ("wheel door open", "wing missiles and launchers")))
HUB, WHEEL = _h, _w
fw = verts(main_leg(FOLD, 1)[10:12]); half = WHEEL.x; NPY = G["NP"].y; mar = (NPY + 2.3)*math.sin(math.atan(half/(NPY - ST)))
rad = max(math.hypot(v.x - P.x, v.z - P.z) for v in verts(main_leg(PINK, 0)))
print("LAYOUT track %.2f, wheel down x %.2f y %.2f, folded wheel x %.2f to %.2f y %.2f to %.2f, reach in swing x %.2f, sideways margin %.2f, nose load %.0f%%, lowest open door %.2f above ground" % (2*half, half, ST, min(v.x for v in fw), max(v.x for v in fw), min(v.y for v in fw), max(v.y for v in fw), P.x + rad, mar, 100*(-2.3 - ST)/(NPY - ST), min(v.z for v in verts(doors(1))) - GROUND))

# ---- drawing
AIR = [SKIN] + FIX + VENTS + BELLY + sides(0); DOWN_D = doors(1) + NOPEN; UP_D = [wd, ld, wd_l, ld_l] + NSHUT
def ground(v, a, b): v.poly([Vector(a), Vector(b)], "#222", 1.6, dash="12 9")
S = Sheet(2400, 2620, "Outward folding gear, F-22 style: DOWN", "Pink = gear.  Orange = gear doors.  Tan = weapon bay doors (belly A2, shut).  Slate = wing missiles.  Revoker main wheel at 87 %, Brawler nose wheel at 77 %.")
gd = both(main_leg(PINK, 0)) + nose_leg(PINK, 0); solid = AIR + gd + DOWN_D
v = View(S, (.62, .62, -.42), Z, (0, -.6, -.6), (1150, 660), 135, (20, 185, 2380, 1130)); S.text(40, 170, "From below, ahead and to the side", bold=True, size=28); v.draw(solid + STORES, solid + STORES)
v = View(S, Y, Z, (0, 0, -.6), (1200, 1450), 270, (30, 1175, 2370, 1880)); S.text(40, 1170, "Front", bold=True, size=28); v.draw(solid + STORES, solid + STORES); ground(v, (-4.2, 0, GROUND), (4.2, 0, GROUND))
q = GROUND - .13; S.dim(v.px(Vector((-WHEEL.x, 0, q))), v.px(Vector((WHEEL.x, 0, q))), f"track {2*WHEEL.x:.2f} m", dy=30)
v = View(S, X, Z, (0, -.5, -.3), (1200, 2210), 128); S.text(620, 1990, "Side (nose right)", bold=True, size=28); v.draw(solid, solid); ground(v, (0, -9.4, GROUND), (0, 8.4, GROUND)); p = v.px(Vector((0, -2.3, -.1)))
S.b.append(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="12" fill="white" stroke="#111" stroke-width="4"/>'); S.text(p[0] + 20, p[1] - 12, "weight"); q = GROUND - .3; S.dim(v.px(Vector((0, ST, q))), v.px(Vector((0, NPY, q))), f"wheelbase {NPY - ST:.1f} m", dy=32)
S.save("gear_outward_1_down")

S = Sheet(2400, 2160, "Outward folding gear, F-22 style: FOLDED", "Blue = folded gear, seen through the skin.  Orange = gear doors (shut).  Tan = weapon bay doors.  Purple = lift fan and hover vents.  Slate = missiles.")
gu = both(main_leg(FOLD, 1)) + nose_leg(FOLD, 1); base = AIR + UP_D
v = View(S, -Z, X, (0, -.45, 0), (1200, 740), 140, (30, 185, 2370, 1300)); S.text(40, 170, "From below", bold=True, size=28); v.draw(base, base); v.draw(STORES, None); v.draw(gu, None)
for g in (1, -1): v.poly([Vector((g*2.2, -5.9, -1)), Vector((g*2.2, 0, -1))], RED, 2.0, dash="14 8")
S.note((1560, 1240), v.px(Vector((2.2 if v.r.x > 0 or v.u.x < 0 else -2.2, -.9, 0))), "wing joint (x 2.2)", RED)
def cutview(v, y, ps):
    for c, w, q in (("#333", 2.4, [SKIN]), (DOORC, 5, [wd, wd_l, ld, ld_l]), (TAN, 3, BELLY), (TAN, 2, [part(k) for k in OBJ if k.startswith("fan_duct_bay_rear")]), (SLATE, 2, STORES + MISS)):
        for a in cut_lines(q, (0, y, 0), Y): v.seg(*a, c, w)
    v.draw(ps, None)
S.text(40, 1385, "Slice at the main gear, from the front, folded", bold=True, size=28); v = View(S, Y, Z, (0, 0, -.45), (1200, 1740), 385, (30, 1410, 2370, 2130)); cutview(v, ST, both(main_leg(FOLD, 1)))
for g in (1, -1): S.line(v.px(Vector((g*2.2, 0, .25))), v.px(Vector((g*2.2, 0, -.55))), RED, 2, "10 7")
S.save("gear_outward_2_folded")

S = Sheet(2400, 2100, "Outward folding gear: how it folds", "One plain hinge along the jet, 90 degrees, no twist.  The wheel door opens first, then the leg door; both shut last.  Slate = wing missiles on the inner pylon.")
S.text(40, 165, "Right leg from the front (it folds towards the wing tip), doors open", bold=True, size=28); v = View(S, Y, Z, (1.75, 0, -.82), (1200, 720), 560, (30, 190, 2370, 1260))
for a in cut_lines([SKIN], (0, ST, 0), Y): v.seg(*a, "#333", 2.6)
for a in cut_lines([G["wd_open"](1), G["ld_open"](1)], (0, ST, 0), Y): v.seg(*a, DOORC, 5)
for a in cut_lines(BELLY, (0, ST, 0), Y): v.seg(*a, TAN, 3)
v.draw([p for p in STORES if min(k.x for k in p.v) > 0], None)
for i in range(1, 7): v.draw([style(main_leg("#e3a5bf", i/7)[10], "#d99ab6", 1.0)], None)
v.draw(main_leg(PINK, 0), None); v.draw(main_leg(FOLD, 1), None); ground(v, (.2, 0, GROUND), (3.5, 0, GROUND))
best = min(((WHOLE["wing missiles and launchers"].find_nearest(u)[3], u, WHOLE["wing missiles and launchers"].find_nearest(u)[0]) for u in verts(main_leg(PINK, TB))), key=lambda q: q[0])
S.line(v.px(best[1]), v.px(best[2]), RED, 4); a = v.px(best[1].lerp(best[2], .5)); S.note((a[0] - 220, 1130), a, f"closest to a missile: {best[0]*100:.0f} cm", RED, 26)
for i, t in enumerate((0, .4, .75, 1)):
    x0 = 20 + 593*i; b = (x0, 1360, x0 + 583, 2080); S.text(x0 + 10, 1345, ("Down", "40% folded", "75% folded", "Folded, doors shut")[i], bold=True, size=28); v = View(S, (.62, .62, -.48), Z, (1.55, -3.45, -.85), (x0 + 291, 1720), 205, b)
    ps = main_leg(PINK if t < 1 else FOLD, t); dd = [G["wd_open"](1), G["ld_open"](1)] if t < 1 else [wd, ld]; bs = [SKIN] + BELLY + sides(0)
    if t < 1: v.draw(bs + ps + dd, bs + ps + dd)
    else: v.draw(bs + dd, bs + dd); v.draw(ps, None)
S.save("gear_outward_3_swing")

S = Sheet(2400, 1960, "Outward folding gear with every door open, on belly A2", "Pink = gear.  Orange = gear doors.  Tan = weapon bay doors.  Purple = lift fan and hover vents.  Slate = missiles.")
solid = [SKIN] + FIX + VENTS + [p for n, p in A2.door.items() if "fan" in n] + BOPEN + sides(1) + gd + DOWN_D + STORES + MISS
for i, (ttl, eye, mid) in enumerate((("From low in front", (.45, .80, -.30), (0, -.8, -1.0)), ("From low behind", (.55, -.75, -.30), (0, -2.2, -1.0)))):
    y0 = 130 + 910*i; v = View(S, eye, Z, mid, (1200, y0 + 470), 195, (20, y0 + 45, 2380, y0 + 895)); S.text(40, y0 + 34, ttl, bold=True, size=28); v.draw(solid, solid)
S.save("gear_outward_4_doors")
