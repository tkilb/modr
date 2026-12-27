# Wires of the outward folding gear whose big wheel door shuts again once the gear is down; only the leg door stays open. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_door_mockup.py
# Same fold, wheels, hinges and stations as tools/gear_outward_mockup.py. The seam between the two doors moves outboard from x 1.215 to SEAM,
# so the big door's edge clears the strut's elbow as it shuts. Writes out/mockup/gear_door_{1_compare,2_sequence}.png and prints DOOR lines.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
SEAM = float(os.environ.get("SEAM", 1.29))
def load(name, stop, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = dict(__file__=os.path.join(HERE, name)); exec(compile(s, name, "exec"), ns); return ns
k_ = (SEAM - 1.215)/(2.29 - 1.215); m_ = (SEAM - .885)/.33                        # the old slanted edges, cut or carried on to the new seam
OLD = load("gear_outward_mockup.py", "# ---- checks, right side")
N = load("gear_outward_mockup.py", "# ---- drawing", [
    ('f"WX0, WX1, LX = 1.215, {HX}, {LX}"', f'f"WX0, WX1, LX = {SEAM}, {{HX}}, {{LX}}"'),
    ("WHEEL_D = [(WX0, -4.39), (WX1, -4.025), (WX1, -3.175), (WX0, -2.81)]", f"WHEEL_D = [(WX0, {-4.39 + .365*k_:.4f}), (WX1, -4.025), (WX1, -3.175), (WX0, {-2.81 - .365*k_:.4f})]"),
    ("LEG_D = [(LX, -3.83), (WX0, -3.94), (WX0, -2.92), (LX, -3.26)]", f"LEG_D = [(LX, -3.83), (WX0, {-3.83 - .11*m_:.4f}), (WX0, {-3.26 + .34*m_:.4f}), (LX, -3.26)]")])
main_leg, PINK, FOLD, ST, WHOLE, INSIDE, BELLY, SKIN = (N[k] for k in ("main_leg", "PINK", "FOLD", "ST", "WHOLE", "INSIDE", "BELLY", "SKIN"))
big, small = N["G"]["wd_open"], N["G"]["ld_open"]; DOORC, TAN, SLATE, RED, GREY = (N[k] for k in ("DOORC", "TAN", "SLATE", "RED", "GREY"))
NAMES = ["hinge tube", "strut arm", "strut top", "strut collar", "strut piston", "axle", "torque link", "torque link", "drag brace", "drag brace pin", "tyre", "wheel hub", "ram", "ram"]
def pts(p):                                                 # points along edges and faces, so a gap is not only taken at corners
    out = list(p.v)
    for a, b in Part.edges(p): out += [p.v[a].lerp(p.v[b], i/12) for i in range(1, 12)]
    return out
def gap(p, q): a, b = tree([p]), tree([q]); return 0.0 if a.overlap(b) else min(min(b.find_nearest(v)[3] for v in pts(p)), min(a.find_nearest(v)[3] for v in pts(q)))
def leg_at(ext):                                            # strut hanging ext m longer (in the air) or shorter (squashed)
    h, w = N["HUB"], N["WHEEL"]; N["HUB"], N["WHEEL"] = h - Z*ext, w - Z*ext; r = main_leg(PINK, 0); N["HUB"], N["WHEEL"] = h, w; return r
def sweep(op, ps, n=40): return min((gap(op(i/n), p), nm, i/n) for i in range(n + 1) for nm, p in zip(NAMES, ps))
say = lambda r: f"{r[0]*100:.1f} cm to the {r[1]}, door {r[2]:.0%} open"
down = main_leg(PINK, 0); OP = OLD["G"]["wd_open"]
print("DOOR shut big door to the gear down, cm:", {nm: round(gap(big(0), p)*100, 1) for nm, p in zip(NAMES, down)})
near = sweep(big, down); print("DOOR big door shutting past the gear, seam x %.3f:" % SEAM, say(near)); print("DOOR same with today's seam x 1.215:", say(sweep(OP, down)))
for e in (-.10, -.05, .08, .16): print(f"DOOR strut {e*100:+.0f} cm:", say(sweep(big, leg_at(e))))
bad = {}; close = {}
fixed = dict([(k, v) for k, v in WHOLE.items() if k not in ("wheel door open", "leg door open")] + list(INSIDE.items()))
fixed["open leg door"] = tree([small(1)]); fixed["shut leg door"] = tree([small(0)])
for i in range(41):
    d = big(i/40); t = tree([d])
    for k, s in fixed.items():
        if s.overlap(t) and not (k in ("skin beside the openings", "shut leg door") and i < 3): bad.setdefault(k, []).append(i/40)
        if k in WHOLE and k != "skin beside the openings" or k == "open leg door":
            g = min(s.find_nearest(v)[3] for v in pts(d)); close[k] = min(close.get(k, (9, 0)), (g, i/40))
print("DOOR big door, whole swing, hits:", bad or "none"); print("DOOR nearest cm:", {k: f"{g*100:.0f} at {t:.0%} open" for k, (g, t) in sorted(close.items(), key=lambda q: q[1])})
s1 = tree([small(1)]); print("DOOR leg door open, hits:", [k for k, s in fixed.items() if "leg door" not in k and s.overlap(s1)] or "none", "| to the gear %.1f cm" % (100*min(gap(small(1), p) for p in down)), "| over the swing hits at", [i/40 for i in range(41) if s1.overlap(tree(main_leg(PINK, i/40)))] or "none")
def area(p): return sum(((p.v[f[i]] - p.v[f[0]]).cross(p.v[f[i+1]] - p.v[f[0]])).length/2 for f in p.f for i in range(1, len(f) - 1))
print("DOOR area m2: big %.2f, leg door new %.2f, today %.2f" % (area(big(0)), area(small(0)), area(OLD["ld"])), "| lowest: big open %.2f, leg door %.2f above ground" % tuple(min(v.z for v in q.v) - GROUND for q in (big(1), small(1))))

# ---- drawing
def ground(v, a, b): v.poly([Vector(a), Vector(b)], "#222", 1.6, dash="12 9")
def scene(M, w): g = M["G"]; return [M["SKIN"]] + M["FIX"] + M["VENTS"] + M["BELLY"] + M["sides"](0) + both([g["wd_open"](w), g["ld_open"](1)]) + M["NOPEN"], both(M["main_leg"](PINK, 0)) + M["nose_leg"](PINK, 0)
S = Sheet(2800, 2560, "Main gear door: open as today, or shut again behind the gear", "Pink = gear.  Orange = gear doors.  Tan = weapon bay doors (belly A2, shut).  Slate = wing missiles.  Fold, wheels, hinges and positions are the same in both.")
for j, (ttl, M, w) in enumerate((("TODAY: big door stays open", OLD, 1), ("NEW: big door shut, only the leg door open", N, 0))):
    x0 = 20 + 1390*j; xc = x0 + 690; bs, gr = scene(M, w); al = bs + gr; st = M["STORES"]; S.text(x0 + 20, 165, ttl, bold=True, size=32)
    S.text(x0 + 20, 215, "Front", bold=True, size=26); v = View(S, Y, Z, (0, 0, -.75), (xc, 530), 215, (x0, 225, x0 + 1370, 830)); v.draw(al + st, al + st); ground(v, (-3.1, 0, GROUND), (3.1, 0, GROUND))
    S.text(x0 + 20, 900, "Side (nose right)", bold=True, size=26); v = View(S, X, Z, (0, -2.3, -.6), (xc, 1160), 165, (x0, 910, x0 + 1370, 1440)); v.draw(al, al); ground(v, (0, -6.3, GROUND), (0, 1.8, GROUND))
    S.text(x0 + 20, 1510, "From below, ahead and to the side", bold=True, size=26); v = View(S, (.62, .62, -.42), Z, (.5, -2.9, -.8), (xc, 2030), 230, (x0, 1525, x0 + 1370, 2540)); v.draw(al + st, al + st)
S.line((1400, 140), (1400, 2540), "#bbb", 2); S.save("gear_door_1_compare")

S = Sheet(2700, 2330, "Door sequence, lowering the gear", "Right leg.  Raising runs the same steps backwards.  Pink = gear.  Blue = folded gear.  Orange = gear doors.  Tan = weapon bay doors.  Slate = wing missiles.")
STEPS = (("1  Folded, both doors shut", 1, 0, 0), ("2  Both doors open", 1, 1, 1), ("3  Leg swings down", .5, 1, 1), ("4  Down, big door still open", 0, 1, 1), ("5  Big door shuts", 0, .5, 1), ("6  Done: only the leg door open", 0, 0, 1))
for i, (ttl, t, w, l) in enumerate(STEPS):
    x0, y0 = 20 + 893*(i % 3), 140 + 620*(i//3); b = (x0, y0 + 40, x0 + 873, y0 + 600); S.text(x0 + 10, y0 + 28, ttl, bold=True, size=28)
    v = View(S, (.62, .62, -.48), Z, (1.55, -3.5, -.95), (x0 + 436, y0 + 320), 235, b); ps = main_leg(FOLD if t == 1 else PINK, t); dd = [big(w), small(l)]; bs = [SKIN] + BELLY + N["sides"](0); al = bs + dd + ([] if i == 0 else ps); v.draw(al, al)
    if i == 0: v.draw(ps, None)
S.text(40, 1425, "Slice at the main gear from the front: the big door's path past the gear", bold=True, size=28); v = View(S, Y, Z, (1.55, 0, -1.05), (1350, 1880), 410, (30, 1440, 2670, 2310))
for c, w, q in (("#333", 2.6, [SKIN]), (TAN, 3, BELLY)):
    for a in cut_lines(q, (0, ST, 0), Y): v.seg(*a, c, w)
for f in (.2, .4, .6, .8, 1):
    for a in cut_lines([big(f)], (0, ST, 0), Y): v.seg(*a, "#efb98a", 2.5)
for a in cut_lines([big(0), small(1)], (0, ST, 0), Y): v.seg(*a, DOORC, 6)
v.draw([p for p in N["STORES"] if min(k.x for k in p.v) > 0], None); v.draw(down, None); ground(v, (.2, 0, GROUND), (3.4, 0, GROUND))
d, p = big(near[2]), down[NAMES.index(near[1])]; tp = tree([p]); a = min(pts(d), key=lambda u: tp.find_nearest(u)[3]); a2 = tp.find_nearest(a)[0]
S.line(v.px(a), v.px(a2), RED, 5); S.note((1650, 2250), v.px(a.lerp(a2, .5)), f"closest while shutting: {near[0]*100:.0f} cm ({near[1]})", RED, 26)
S.save("gear_door_2_sequence")
