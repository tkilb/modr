# Wires of three belly shapes, bent from today's real skin and doors, plus a sheet of small details. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/belly_mockup.py
# Writes out/mockup/belly_{1_shapes,2_sections,3_details}.png and prints FIT lines. Vents (y -6.47 and aft) and side bays are untouched.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wire_lib import *
GREY, NEW, DOOR, FAN, STORE = "#9aa0a8", "#c2185b", "#c79a3a", "#7048e8", "#6b7a99"
def lin(keys, q):                                           # keys: (y, value), y falling
    if q >= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if q >= b: return u + (v - u)*(a - q)/(a - b)
    return keys[-1][1]
ease = lambda t: (lambda t: t*t*(3 - 2*t))(max(0.0, min(1.0, t)))
# the lower outside corner of the body, from FACE_X, LOW_Z and CANT in src/skin.py
_F = [(3.7, 1.418), (2.5, 1.49), (1.3, 1.468), (-2.05, 1.235), (-3.2, 1.17), (-4.5, 1.135), (-6.0, 1.11), (-7.0, 1.085)]
_L = [(3.7, -.74), (2.4, -.80), (-4.5, -.868), (-6.0, -.885), (-6.7, -.79)]
_C = [(3.7, .353), (2.4, .30), (-2.2, .30), (-3.3, .34), (-6.0, .32), (-7.0, .20)]
def corner(y): return lin(_F, y) + lin(_C, y)*(lin(_L, y) + .52)
def outer(y): k = ease((y - .8)/1.8); return corner(y)*(1 - k) + .80*k      # where a change has died out: clear of the intake mouth
FLAT, GUT = .665, .75
long_ = [(5.4, 0), (3.075, .55), (1.565, 1), (-2.34, 1), (-6.33, 0)]          # straight along each door, so every hinge stays straight
def tail(x, y, at): return at*max(0.0, 1 - (x - FLAT)/(outer(y) - FLAT))
def bulges(x, y):                                           # A: centre up, outer edges of the doors down
    k = lin(long_, y); return k*(.035 - .095*min(x, .63)/.63) if x <= FLAT else tail(x, y, -.06*k)
def tray(x, y):                                             # B: a gutter beside the flat bay floor
    k = ease((3.0 - y)/1.5)*ease((y + 6.4)/1.5)
    return 0.0 if x <= FLAT else k*.085*((x - FLAT)/(GUT - FLAT) if x < GUT else max(0.0, 1 - (x - GUT)/(corner(y) - GUT)))
def keel(x, y): return -.06*lin(long_, y)*max(0.0, 1 - x/FLAT)               # C: a shallow V along the centre line
OPTIONS = [("Today (v81)", None, ()), ("A: twin bulges (F-35)", bulges, (0, FLAT)), ("B: bay tray and trunks (F-22)", tray, (FLAT, GUT)), ("C: single keel", keel, (0, FLAT))]

def bisected(p, xs):                                        # the option's creases need points along them
    bm = bmesh.new(); vs = [bm.verts.new(q) for q in p.v]
    for f in p.f:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    for x in xs:
        fs = [f for f in bm.faces if f.calc_center_median().z < -.4 and min(v.co.x for v in f.verts) < x < max(v.co.x for v in f.verts)]
        bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=(x, 0, 0), plane_no=X)
    idx = {v: i for i, v in enumerate(bm.verts)}; return Part([v.co for v in bm.verts], [[idx[v] for v in f.verts] for f in bm.faces], GREY)
BODY = bisected(part("body"), [s*x for x in (FLAT, GUT) for s in (1, -1)])
NAMES = [n for n in OBJ if re.match(r"bay_door_(front|rear)|fan_door_[LR]|well_door_nose", n)]
SIDE = [part(n, DOOR, 1.2) for n in OBJ if n.startswith("bay_door_side")]; WELL = [part(n, GREY, 1.2, shut=True) for n in ("well_door1", "well_door-1")]
VENTS = [part(n, FAN, 1.0) for n in OBJ if n.startswith("vent_door")]
REST = [part(n, GREY) for n in OBJ if re.match(r"wing|vfin|lip-?1|throat|hood|keel|lip_hinge|canopy", n)]
low0 = tree([BODY] + [part(n, shut=True) for n in NAMES])
def under(t, x, y): return t.ray_cast(Vector((x, y, -3)), Z)[0]
_skin = [abs(v.x) < 1.6 and v.z < -.4 and (h := under(low0, v.x, v.y)) is not None and abs(h.z - v.z) < .012 for v in BODY.v]
def bent(fn):
    if not fn: return [BODY] + [part(n, FAN if "fan" in n else DOOR, 1.5, shut=True) for n in NAMES]
    up = lambda v: v + Z*fn(abs(v.x), v.y); out = [Part([up(v) if s else v for v, s in zip(BODY.v, _skin)], BODY.f, GREY)]
    for n in NAMES: p = part(n, FAN if "fan" in n else DOOR, 1.5, shut=True); out.append(Part([up(v) for v in p.v], p.f, p.col, p.wide))
    return out
SHAPES = [(t, fn, cr, bent(fn)) for t, fn, cr in OPTIONS]

# ---- checks: does anything inside touch the bent skin or doors that does not touch them today
INNER = {k: tree([part(n) for n in OBJ if re.match(k, n)]) for k in ("missile_front", "missile_rear", "missile_side", "fan_duct$", "fan_vane", "liftFan", "throat", "lip-?1", "fan_duct_bay_side", "fan_duct_vent_wall", "bay_door_side", "vent_door", "canopy", "gun")}
def flatness(p):
    pts = p.v; A = Matrix([[sum(a[r]*a[c] for a in [(1, v.x, v.y) for v in pts]) for c in range(3)] for r in range(3)])
    k = A.inverted() @ Vector([sum((1, v.x, v.y)[r]*v.z for v in pts) for r in range(3)]); d = [v.z - k.dot(Vector((1, v.x, v.y))) for v in pts]; return max(d) - min(d)
def touching(ps): s = tree(ps); return {k: len(s.overlap(t)) for k, t in INNER.items()}
_now = touching(SHAPES[0][3]); _flat = {n: flatness(p) for n, p in zip(NAMES, SHAPES[0][3][1:])}
for t, fn, cr, ps in SHAPES[1:]:
    hit = touching(ps); hang = min(min(v.z for v in p.v if abs(abs(v.x) - .63) < .02) - .63 for n, p in zip(NAMES, ps[1:]) if "bay_door" in n); s = tree(ps)
    gap = min(v.z - h.z for n in OBJ if n.startswith("missile_") for v in part(n).v if (h := under(s, v.x, v.y)) and h.z < v.z + .3)
    print("FIT", t, "| newly touching:", {k: (_now[k], q) for k, q in hit.items() if q > _now[k]} or "nothing", "| nearest missile above the skin %.0f cm" % (gap*100), "| open bay doors %.0f cm off the ground (today 19)" % ((hang - GROUND)*100),
          "| extra twist in the doors, mm:", {n: round((flatness(p) - _flat[n])*1000) for n, p in zip(NAMES, ps[1:]) if n in ("bay_door_front1", "bay_door_rear1", "fan_door_R")})

EYE, UP = (.50, .52, -.70), Z
def scene(v, ps, cr, col=NEW, contours=True, fn=None):
    solid = ps + SIDE + WELL + VENTS + REST; t = tree(solid)
    v.draw(solid, solid)
    s = tree(ps + WELL + VENTS)
    if contours:
        for i in range(24):                                 # slices across the belly, every 40 cm: they show the shape
            y = 5.0 - .5*i; run = [h for x in [-1.62 + .03*j for j in range(109)] if (h := under(s, x, y)) and h.z < -.42]
            for a, b in zip(run, run[1:]):
                if (b - a).length > .12: continue
                m = (a + b)/2; new = fn and max(abs(fn(abs(q.x), y)) for q in (a, b, m)) > .006
                v.seg(a, b, NEW if new else "#5c8fc4", 2.6 if new else 1.5, t, step=.03)
    for x in (cr if not contours else ()):
        for g in ((1, -1) if x else (1,)):
            run = [h for j in range(120) if (h := under(s, g*x + 1e-4, 5.0 - .095*j)) and -6.35 < h.y < (3.0 if x == GUT else 5.0)]
            v.poly(run, col, 2.6, t)

S = Sheet(2400, 1980, "Belly shapes, from below", "Lines across the belly are slices every 50 cm: blue = as today, pink = changed.  Tan = weapon bay doors.  Purple = lift fan and hover vents (vents unchanged).")
for i, (t, fn, cr, ps) in enumerate(SHAPES):
    x0, y0 = 20 + (i % 2)*1185, 130 + (i//2)*920; v = View(S, (.34, .86, -.40), UP, (0, -.6, -.95), (x0 + 590, y0 + 480), 262, (x0, y0 + 45, x0 + 1165, y0 + 900)); scene(v, ps, cr, fn=fn); S.text(x0 + 20, y0 + 32, t, bold=True, size=32)
S.save("belly_1_shapes")

S = Sheet(2400, 1840, "Belly shapes, slices across the jet (from the front)", "Black = the shape.  Dashed = today.  Tan = bay doors.  Slate = missiles in the bays.  True proportions.")
STN = ((2.2, "at the lift fan"), (-.5, "at the front weapon bay"), (-4.0, "at the rear weapon bay"))
inside = [part(n) for n in OBJ if n.startswith("missile")]
for i, (t, fn, cr, ps) in enumerate(SHAPES[1:]):
    y0 = 150 + i*560; S.text(40, y0 + 34, t, bold=True, size=32)
    for j, (y, lab) in enumerate(STN):
        x0 = 20 + j*790; v = View(S, Y, Z, (0, y, -.80), (x0 + 395, y0 + 290), 262, (x0, y0 + 50, x0 + 780, y0 + 520))
        for q in cut_lines([SHAPES[0][3][0]] + SHAPES[0][3][1:], (0, y, 0), Y):
            if max(a.z for a in q) < -.4: v.seg(*q, "#999", 1.6, dash="5 5")
        for q in cut_lines([ps[0]] + WELL + SIDE, (0, y, 0), Y): v.seg(*q, "#111", 3)
        for q in cut_lines([p for p in ps[1:]], (0, y, 0), Y): v.seg(*q, "#c98a12", 3)
        for q in cut_lines(inside, (0, y, 0), Y): v.seg(*q, STORE, 1.6)
        S.text(x0 + 395, y0 + 500, lab, "#444", 24, anchor="middle")
S.save("belly_2_sections")

# ---- details that work with any shape, drawn here on B
t_, fn_, cr_, ps_ = SHAPES[2]; S = Sheet(2400, 1500, "Small details, for any of the shapes (drawn on B)", "Green = panel lines and hatches, their ends cut at the wing's edge angles.  Red = blade antennas.  Orange = optional sensor blister.")
v = View(S, EYE, UP, (0, -.2, -.9), (1200, 820), 178, (20, 130, 2380, 1480)); scene(v, ps_, cr_, contours=False); base = tree(ps_ + SIDE + WELL + VENTS + REST); s = tree(ps_ + WELL + VENTS + SIDE + REST)
LE, TE = -1.28, .34                                         # the wing edges' slopes, y per x
def lay(pts, col, wide=2.0, closed=True):                   # draws points (x, y) on the skin
    pts = pts + pts[:1] if closed else pts
    for g in (1, -1):
        run = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for k in range(13): run.append(under(s, g*(ax + (bx - ax)*k/12), ay + (by - ay)*k/12))
        v.poly([q for q in run if q], col, wide, base)
GREEN = "#2e7d32"
def hatch(y1, y0, pad=.05):                                 # on the trunk's lower face: fore end along the leading edge, aft end along the trailing edge
    a = GUT + .045; b = corner((y0 + y1)/2) - pad; w = b - a; lay([(a, y1), (b, y1 + LE*w*.5), (b, y0 + TE*w), (a, y0)], GREEN)
for y1, y0 in ((1.75, .75), (.45, -.55), (-.85, -1.95), (-3.95, -5.05)): hatch(y1, y0)
lay([(2.75, -2.6), (3.35, -2.6 + LE*.6), (3.35, -4.2 + TE*.6), (2.75, -4.2)], GREEN); lay([(4.75, -3.7), (5.2, -3.7 + LE*.45), (5.2, -4.7 + TE*.45), (4.75, -4.7)], GREEN)
def solid_(rings, col): p = loft(rings, col, 2.0, sharp=5); v.draw([p], [p] + ps_)
blade = lambda x, y: solid_([[under(s, x, y + d) + Vector((w, 0, .01)) for d, w in ((.16, 0), (0, .014), (-.16, 0), (0, -.014))], [under(s, x, y - .07 + d) + Vector((w, 0, -.15)) for d, w in ((.07, 0), (0, .008), (-.07, 0), (0, -.008))]], "#c62828")
for g in (1, -1): blade(g*.95, -3.2)
blade(0, 5.15)
yb = 6.0; hb = lambda x, y, d: under(s, x, y) + Z*-d           # a low faceted blister under the nose
solid_([[hb(x, y, -.004) for x, y in ((0, yb + .42), (.17, yb + .08), (.17, yb - .16), (0, yb - .42), (-.17, yb - .16), (-.17, yb + .08))], [hb(x, y, .085) for x, y in ((0, yb + .16), (.07, yb + .03), (.07, yb - .08), (0, yb - .18), (-.07, yb - .08), (-.07, yb + .03))]], "#e65100")
S.note((1790, 1010), v.px(under(s, 0, yb)), "sensor blister (F-35), optional", "#e65100"); S.note((1500, 1180), v.px(under(s, 0, 5.15) - Z*.14), "blade antenna", "#c62828")
S.note((180, 260), v.px(under(s, corner(-4.5) - .2, -4.5)), "hatches on the trunks", GREEN)
S.save("belly_3_details")
