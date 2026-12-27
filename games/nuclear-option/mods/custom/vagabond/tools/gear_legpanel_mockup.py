# Wires of the outward folding gear with its lower panel fixed to the leg, F-22 style, instead of a door hinged on the body. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_legpanel_mockup.py
# The panel is cut from the skin where it lies when folded and turns with the leg as one rigid piece. The big door still shuts again once the gear is down.
# A one-piece panel down to the opening's lower edge cuts skin and the rear bay wall (tried), so a small door on the body stays below it.
# CUT: x where the small door ends and the panel starts; SEAM: x where panel and big door meet. Fold, wheels, hinges and stations as in
# tools/gear_outward_mockup.py. Writes out/mockup/gear_legpanel_{1_compare,2_folded,3_swing}.png and prints PANEL lines.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
CUT, SOPEN, SEAM = float(os.environ.get("CUT", 1.11)), float(os.environ.get("SOPEN", 168)), float(os.environ.get("SEAM", 1.62))
def load(name, stop, swap=()):
    s = open(os.path.join(HERE, name)).read(); s = s[:s.index(stop)]
    for a, b in swap: assert a in s, a; s = s.replace(a, b)
    ns = dict(__file__=os.path.join(HERE, name)); exec(compile(s, name, "exec"), ns); return ns
STOP = "hits, near = {}, {}"; CA, CF = -3.83 - .11*(CUT - .885)/.33, -3.26 + .34*(CUT - .885)/.33; AFT, FORE = -4.12, -2.95                              # the seam's two ends
N = load("gear_outward_mockup.py", STOP, [
    ('"WINGS = []"),', '"WINGS = []"), ("SKIN, (wd, wd_l, ld, ld_l) = opened(weld(0), [WHEEL_D, LEG_D])", "SMALL_D = [(.885, -3.83), (LX, %.4f), (LX, %.4f), (.885, -3.26)]; SKIN, (wd, wd_l, ld, ld_l, sd, sd_l) = opened(weld(0), [WHEEL_D, LEG_D, SMALL_D])"),' % (CA, CF)),
    ("WOPEN, LX = 95, .885", f"WOPEN, LX = 95, {CUT}"), ("shut = tree([SKIN, wd,", "shut = tree([SKIN, G['sd'], G['sd_l'], wd,"), ('f"WX0, WX1, LX = 1.215, {HX}, {LX}"', f'f"WX0, WX1, LX = {SEAM}, {{HX}}, {{LX}}"'),
    ("WHEEL_D = [(WX0, -4.39), (WX1, -4.025), (WX1, -3.175), (WX0, -2.81)]", f"WHEEL_D = [(WX0, {AFT}), (WX1, -4.025), (WX1, -3.175), (WX0, {FORE})]"),
    ("LEG_D = [(LX, -3.83), (WX0, -3.94), (WX0, -2.92), (LX, -3.26)]", f"LEG_D = [(LX, {CA:.4f}), (1.215, -3.94), (WX0, {AFT}), (WX0, {FORE}), (1.215, -2.92), (LX, {CF:.4f})]")])
main_leg, main_m, PINK, FOLD, ST, WHOLE, INSIDE, BELLY, SKIN, G, P = (N[k] for k in ("main_leg", "main_m", "PINK", "FOLD", "ST", "WHOLE", "INSIDE", "BELLY", "SKIN", "G", "P"))
DOORC, TAN, SLATE, RED = (N[k] for k in ("DOORC", "TAN", "SLATE", "RED")); big, PANEL = G["wd_open"], N["ld"]; back = main_m(1).inverted(); SD = N["outlined"](G["sd"], G["SMALL_D"]); small = N["hung"](SD, .885, SOPEN); GREEN = "#2e7d32"
panel = lambda t: style(PANEL.at(main_m(t) @ back), GREEN, 2.2)
def style(p, col, wide): p.col, p.wide = col, wide; return p
PD = panel(0); _t = tree([PD])
def mounts(col, t):                                         # two short brackets from the strut's fixed upper half to the panel
    d = (N["HUB"] - N["E"]).normalized(); r = []
    for s in (.09, .27): a = N["E"] + d*s - X*.05; h = _t.ray_cast(a, -X)[0]; r.append(tube(a, h + X*(.07 if s < .1 else .0), .022, col, 1.2, n=8)) if h else print("PANEL no panel beside the strut at", s)
    return [p.at(main_m(t)) for p in r]
def slots(col, t): c = N["WHEEL"] + X*N["W"]*.37; return [p.at(main_m(t)) for p in [Part(ring(c + (Y*math.cos(a) + Z*math.sin(a))*N["R"]*.38, X, .026, 8), [tuple(range(8))], col, 1.1) for a in (math.tau*i/8 for i in range(8))]]
def pts(p): return list(p.v) + [p.v[a].lerp(p.v[b], i/12) for a, b in Part.edges(p) for i in range(1, 12)]
def gap(ps, qs): a, b = tree(ps), tree(qs); return 0.0 if a.overlap(b) else min(min(b.find_nearest(v)[3] for p in ps for v in pts(p)), min(a.find_nearest(v)[3] for q in qs for v in pts(q)))

# ---- checks. The panel's edges touch the skin's cut edges when folded, so the skin is tested up to 97 %
n = 60; bad, close = {}, {}; fixed = {k: s for k, s in list(WHOLE.items()) + list(INSIDE.items()) if k != "leg door open"}; fixed["small door open"] = tree([small(1)])
for i in range(n + 1):
    t = i/n; leg = main_leg(PINK, t); pn = panel(t)
    for g, ps in (("panel", [pn]), ("leg", leg + mounts(PINK, t))):
        tr = tree(ps); vs = [v for p in ps for v in (pts(p) if g == "panel" else p.v)]
        for k, s in fixed.items():
            if t > .97 and (k == "wheel door open" or g == "panel" and k.startswith("skin")): continue
            if s.overlap(tr): bad.setdefault(f"{g} vs {k}", []).append(round(t, 2))
            if (k in WHOLE or k == "small door open") and not (k.startswith("skin") and t > .9): m = min(s.find_nearest(v)[3] for v in vs); close[g, k] = min(close.get((g, k), (9, 0)), (m, t))
    if tree([pn]).overlap(tree(leg)): bad.setdefault("panel vs its own leg", []).append(round(t, 2))
    m = min(tree([pn]).find_nearest(v)[3] for p in leg for v in pts(p)); close["panel", "own leg"] = min(close.get(("panel", "own leg"), (9, 0)), (m, t))
print(f"PANEL cut x {CUT}, seam x {SEAM} | swing hits:", bad or "none")
print("PANEL nearest cm:", {f"{a} / {b}": f"{m*100:.1f} at {t:.0%}" for (a, b), (m, t) in sorted(close.items(), key=lambda q: q[1]) if m < .9})
down = main_leg(PINK, 0) + mounts(PINK, 0); bb, cc = {}, (9, 0); fold = main_leg(FOLD, 1)
for i in range(41):
    d = big(i/40); t = tree([d]); g = gap([d], down + [PD]); cc = min(cc, (g, i/40))
    for k, s in list(fixed.items()) + [("folded leg", tree(fold)), ("folded panel", tree([PANEL]))]:
        if k != "wheel door open" and s.overlap(t) and not (k in ("skin beside the openings", "folded panel") and i < 3): bb.setdefault(k, []).append(i/40)
print("PANEL big door swing, hits:", bb or "none", "| nearest to the gear down %.1f cm at %.0f%% open" % (cc[0]*100, cc[1]*100), "| to a missile %.0f cm" % (100*min(WHOLE["wing missiles and launchers"].find_nearest(v)[3] for v in pts(big(1)))))
sb = {}
for i in range(3, 41):
    t = tree([small(i/40)])
    for k, s in list(fixed.items()) + [("folded leg", tree(fold)), ("folded panel", tree([PANEL])), ("shut big door", tree([big(0)]))]:
        if k != "small door open" and s.overlap(t) and not (k == "folded panel" and i < 5): sb.setdefault(k, []).append(i/40)
near = lambda k: 100*min(min(fixed[k].find_nearest(v)[3] for v in pts(small(1))), 9)
print("PANEL small door swing, hits:", sb or "none", "| open, cm to:", {k: round(near(k), 1) for k in ("belly bay doors open (A2)", "belly doors shut (A2)", "side bay doors open")}, "| panel or leg over it, cm:", round(100*min(gap([small(1)], [panel(i/20)] + main_leg(PINK, i/20)) for i in range(21)), 1))
_h, _w = N["HUB"], N["WHEEL"]
for e in (-.10, -.05, .08, .12, .16):                       # the wheel moves on the strut, the panel does not
    N["HUB"], N["WHEEL"] = _h - Z*e, _w - Z*e; legs = [main_leg(PINK, i/40) for i in range(40)]
    print(f"PANEL strut {e*100:+.0f} cm: wheel to panel %.1f cm, folding leg to the open big door %.1f cm, big door shutting %.1f cm, skin hit at" % (100*gap([PD], legs[0][5:6] + legs[0][10:12]), 100*min(gap([big(1)], q) for q in legs[::3]), 100*min(gap([big(i/12)], legs[0]) for i in range(13))), [i/40 for i, q in enumerate(legs) if WHOLE["skin beside the openings"].overlap(tree(q))] or "none")
N["HUB"], N["WHEEL"] = _h, _w
def area(p): return sum(((p.v[f[i]] - p.v[f[0]]).cross(p.v[f[i+1]] - p.v[f[0]])).length/2 for f in p.f for i in range(1, len(f) - 1))
print("PANEL area m2: panel %.2f, big door %.2f, small door %.2f | above ground: panel %.2f, open big door %.2f, small door %.2f | panel down x %.2f to %.2f, z %.2f to %.2f | folded wheel to skin and doors %.1f cm" % (area(PANEL), area(big(0)), area(SD), min(v.z for v in PD.v) - GROUND, min(v.z for v in big(1).v) - GROUND, min(v.z for v in small(1).v) - GROUND, min(v.x for v in PD.v), max(v.x for v in PD.v), min(v.z for v in PD.v), max(v.z for v in PD.v), 100*min(N["shut"].find_nearest(v)[3] for p in fold[10:12] for v in pts(p))))
if os.environ.get("NODRAW"): sys.exit(0)

# ---- drawing
L = load("gear_door_mockup.py", "main_leg, PINK, FOLD", [('OLD = load("gear_outward_mockup.py", "# ---- checks, right side")', ""), ('"# ---- drawing"', f'"{STOP}"')])["N"]
def ground(v, a, b): v.poly([Vector(a), Vector(b)], "#222", 1.6, dash="12 9")
rest = lambda M: [M["SKIN"]] + M["FIX"] + M["VENTS"] + M["BELLY"] + M["sides"](0)
gear = lambda col, t: main_leg(col, t) + mounts(col, t) + slots(col, t)
new = lambda t, w, col=PINK, l=1: ([big(w), small(l)], gear(col, t) + [panel(t)]); last = lambda t, w, l, col=PINK: ([L["G"]["wd_open"](w), L["G"]["ld_open"](l)], L["main_leg"](col, t))
S = Sheet(2800, 2560, "Lower gear panel: hinged on the body, or fixed to the leg", "Gear down.  Pink = gear.  Green = panel fixed to the leg.  Orange = doors on the body.  Tan = weapon bay doors (belly A2, shut).  Slate = wing missiles.")
for j, (ttl, M, sc) in enumerate((("LAST VERSION: leg door hinged on the body", L, last(0, 0, 1)), ("NEW: panel fixed to the leg, small body door", N, new(0, 0)))):
    x0 = 20 + 1390*j; xc = x0 + 690; al = rest(M) + both(sc[0] + sc[1]) + M["NOPEN"] + M["nose_leg"](PINK, 0); st = M["STORES"]; S.text(x0 + 20, 165, ttl, bold=True, size=32)
    S.text(x0 + 20, 215, "Front", bold=True, size=26); v = View(S, Y, Z, (0, 0, -.75), (xc, 530), 215, (x0, 225, x0 + 1370, 830)); v.draw(al + st, al + st); ground(v, (-3.1, 0, GROUND), (3.1, 0, GROUND))
    S.text(x0 + 20, 900, "Side (nose right)", bold=True, size=26); v = View(S, X, Z, (0, -2.9, -.8), (xc, 1160), 225, (x0, 910, x0 + 1370, 1440)); v.draw(al, al); ground(v, (0, -5.9, GROUND), (0, 0, GROUND))
    S.text(x0 + 20, 1510, "From below, ahead and to the side", bold=True, size=26); v = View(S, (.62, .62, -.42), Z, (.5, -2.9, -.8), (xc, 2030), 230, (x0, 1525, x0 + 1370, 2540)); v.draw(al + st, al + st)
S.line((1400, 140), (1400, 2540), "#bbb", 2); S.save("gear_legpanel_1_compare")

S = Sheet(2800, 1900, "Lower gear panel: FOLDED, everything shut", "Blue = folded gear, seen through the skin.  Green = panel fixed to the leg.  Orange = doors on the body.  Tan = weapon bay doors.  Slate = missiles.")
for j, (ttl, M, sc) in enumerate((("LAST VERSION", L, last(1, 0, 0, FOLD)), ("NEW", N, new(1, 0, FOLD, 0)))):
    x0 = 20 + 1390*j; xc = x0 + 690; ds = [p for p in sc[0] + sc[1] if p.col in (DOORC, GREEN)]; gs = [p for p in sc[1] if p.col == FOLD]; S.text(x0 + 20, 165, ttl + ": from below", bold=True, size=30)
    v = View(S, -Z, X, (1.2, -3.3, 0), (xc, 590), 330, (x0, 180, x0 + 1370, 1010)); al = rest(M) + ds; v.draw(al, al); v.draw(gs, None)
    S.text(x0 + 20, 1070, ttl + ": slice at the main gear, from the front", bold=True, size=30); v = View(S, Y, Z, (1.4, 0, -.45), (xc, 1480), 560, (x0, 1090, x0 + 1370, 1880))
    for c, w, q in (("#333", 2.6, [M["SKIN"]]), (TAN, 3, BELLY), (SLATE, 2, M["STORES"] + M["MISS"])) + tuple((p.col, 6, [p]) for p in ds):
        for a in cut_lines(q, (0, ST, 0), Y): v.seg(*a, c, w)
    v.draw(gs, None)
S.line((1400, 140), (1400, 1880), "#bbb", 2); S.save("gear_legpanel_2_folded")

S = Sheet(2700, 2380, "Leg panel: how it swings", "Right leg, lowering; raising runs backwards.  Pink = gear.  Blue = folded gear.  Green = panel fixed to the leg.  Orange = big door and small door on the body.  Tan = weapon bay doors.")
for i, (ttl, t, w) in enumerate((("1  Folded, shut", 1, 0), ("2  Body doors open", 1, 1), ("3  Leg and panel swing down", .5, 1), ("4  Down, big door still open", 0, 1), ("5  Big door shuts", 0, .5), ("6  Done", 0, 0))):
    x0, y0 = 20 + 893*(i % 3), 140 + 620*(i//3); b = (x0, y0 + 40, x0 + 873, y0 + 600); S.text(x0 + 10, y0 + 28, ttl, bold=True, size=28)
    d, g = new(t, w, FOLD if t == 1 else PINK, int(i > 0)); v = View(S, (.62, .62, -.48), Z, (1.55, -3.5, -.95), (x0 + 436, y0 + 320), 235, b); bs = [SKIN] + BELLY + N["sides"](0) + d + [g[-1]]; al = bs + ([] if i == 0 else g[:-1]); v.draw(al, al)
    if i == 0: v.draw(g[:-1], None)
S.text(40, 1425, "Slice at the main gear from the front: the panel's path (faint green) and the big door's (faint orange)", bold=True, size=28); v = View(S, Y, Z, (1.55, 0, -1.05), (1350, 1900), 430, (30, 1440, 2670, 2360))
for c, w, q in [("#333", 2.6, [SKIN]), (TAN, 3, BELLY)] + [("#efb98a", 2.5, [big(f)]) for f in (.25, .5, .75, 1)] + [("#a5cfa8", 2.5, [panel(f)]) for f in (.2, .4, .6, .8)] + [(DOORC, 6, [big(0), small(1)]), (GREEN, 6, [PD])]:
    for a in cut_lines(q, (0, ST, 0), Y): v.seg(*a, c, w)
v.draw([p for p in N["STORES"] if min(k.x for k in p.v) > 0], None); v.draw(gear(PINK, 0), None); ground(v, (.2, 0, GROUND), (3.4, 0, GROUND)); S.save("gear_legpanel_3_swing")
