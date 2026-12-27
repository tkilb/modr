# Wire mockups of three rear ends that make the hover power visible (PLAN_REAR_VTOL.md). Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/rear_mockup.py
# Writes out/mockup/rear_{today,a,b,c,all}.svg and .png, and prints CLIP lines for each option's whole movement.
import bpy, bmesh, math, os, subprocess
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "mockup")
OBJ = {o.name: o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"}
GROUND, NX, AXIS_Z = -1.97, .57, -.29                       # ground with the gear down; middle of each engine's exit
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

class Part:                                                 # colour kinds: old, new (moves), fix (new, fixed), fire
    def __init__(self, v, f, kind="old", hide=()): self.v, self.f, self.kind, self.hide = [Vector(p) for p in v], [list(q) for q in f], kind, set(hide)
    def at(self, m): return Part([m @ p for p in self.v], self.f, self.kind, self.hide)
    def tree(self, shrink=1):
        c = sum(self.v, Vector())/len(self.v); return BVHTree.FromPolygons([c + (p - c)*shrink for p in self.v], self.f)
def part(n, kind="old"): o = OBJ[n]; return Part([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons], kind)
def join(parts, kind):
    v, f = [], []
    for p in parts: f += [[i + len(v) for i in q] for q in p.f]; v += p.v
    return Part(v, f, kind)
def about(p, axis, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(p))
def loft(rings, kind="new", closed=True, caps=False):
    n = len(rings[0]); f = [(i*n + j, i*n + (j+1) % n, (i+1)*n + (j+1) % n, (i+1)*n + j) for i in range(len(rings)-1) for j in range(n if closed else n-1)]
    if caps: f += [tuple(range(n)), tuple(range((len(rings)-1)*n, len(rings)*n))]
    return Part([p for r in rings for p in r], f, kind)
def mirror(p): return p.at(Matrix.Scale(-1, 4, X))

# the body with today's side vents closed over (their doors welded back in, the seams not drawn)
def whole_body():
    p = join([part("body")] + [part(f"vent_door{s}_{k}") for s in (1, -1) for k in (0, 1)], "old")
    bm = bmesh.new(); vs = [bm.verts.new(q) for q in p.v]
    for f in p.f:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    bm.normal_update()
    near = lambda c: .66 < abs(c.x) < 1.01 and -7.37 < c.y < -6.63 and c.z < -.5
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if near(v.co) and any(len(e.link_faces) < 2 for e in v.link_edges)], dist=.009)
    tag = bm.edges.layers.int.new("seam")
    for e in bm.edges: e[tag] = int(near((e.verts[0].co + e.verts[1].co)/2))
    return bm
def cut(bm, x0, x1, aft, fore, low=True):                   # aft, fore: (corner y, point y at the middle); returns the piece
    xm = (x0 + x1)/2; edge = lambda x, e: e[0] + (e[1] - e[0])*(1 - abs(x - xm)/((x1 - x0)/2))
    planes = [((x, 0, 0), X) for x in (x0, xm, x1)] + [((xm, e[1], 0), Vector((-s*(e[0] - e[1])/((x1 - x0)/2), 1, 0))) for e in (aft, fore) for s in (1, -1)]
    side = lambda f: not low or f.calc_center_median().z < -.45
    for co, no in planes:
        fs = [f for f in bm.faces if side(f) and any(x0 - .3 < v.co.x < x1 + .3 and min(aft) - .3 < v.co.y < max(fore) + .3 for v in f.verts)]
        bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
    out = [f for f in bm.faces if side(f) and x0 < (c := f.calc_center_median()).x < x1 and edge(c.x, aft) < c.y < edge(c.x, fore)]
    pieces = [export(bm, [f for f in out if (f.calc_center_median().x < xm) == left], "new") for left in (True, False)]
    bmesh.ops.delete(bm, geom=out, context="FACES"); return pieces
def export(bm, faces=None, kind="old"):
    tag = bm.edges.layers.int["seam"]; idx, v, f, hide = {}, [], [], set()
    for q in faces if faces is not None else bm.faces:
        for u in q.verts:
            if u not in idx: idx[u] = len(v); v.append(u.co.copy())
        f.append([idx[u] for u in q.verts])
        for e in q.edges:
            if e[tag]: hide.add(frozenset(idx[u] for u in e.verts))
    return Part(v, f, kind, hide)
def door(p, x_hinge, deg, drop=.015):                                  # hangs from its own fore and aft edge; returns the pose function
    pts = sorted((q for q in p.v if abs(q.x - x_hinge) < 2e-3), key=lambda q: q.y); a, b = pts[0].copy(), pts[-1].copy()
    a.z -= drop; b.z -= drop; ax = (b - a).normalized(); c = sum(p.v, Vector())/len(p.v)
    sg = min((1, -1), key=lambda g: (about(a, ax, g*30) @ c).z)
    return lambda h: about(a, ax, sg*deg*h)
def plume(ring, spread, kind="fire"):                       # exhaust outline from an exit down to the ground
    c = sum(ring, Vector())/len(ring); end = [Vector((c.x + (p.x - c.x)*spread, c.y + (p.y - c.y)*spread, GROUND)) for p in ring]
    return loft([ring, end], kind)
def rect(x0, x1, y0, y1, z): return [Vector(q) for q in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]

# ---- the rest of the jet
REAR = ("body", "vent_door", "hood", "keel", "lip_hinge", "liner", "nacelle", "fan_duct", "missile", "bay_door", "store", "rack")
FIXED = [n for n in OBJ if not n.startswith(REAR + ("fan_door",)) and not OBJ[n].hide_render and len(OBJ[n].data.polygons) > 2]
def jet(h):                                                 # everything the options leave alone, lift fan doors open in the hover
    out = [part(n) for n in FIXED] + [part(n) for n in OBJ if n.startswith("bay_door")]
    top = part("fan_door_top"); y = min(p.y for p in top.v); hinge = Vector((0, y, max(p.z for p in top.v if p.y < y + .01) + .012))
    out.append(top.at(about(hinge, X, 60*h)))
    for n, x in (("fan_door_L", min), ("fan_door_R", max)):
        d = part(n); e = x(p.x for p in d.v); out.append(d.at(door(d, e, 63)(h)))
    if h: out.append(plume([Vector((.6*math.cos(a), 2.31 + .62*math.sin(a), -1.15)) for a in (i*math.pi/12 for i in range(24))], 1.15))
    return out
PADDLES = [f"{n}{s}" for s in (1, -1) for n in ("hood", "keel", "lip_hinge_up", "lip_hinge_low")]
def paddles(h, close=13):                                   # today's paddles, shut in the hover as now
    out = []
    for s in (1, -1):
        for n, sg in (("hood", 1), ("keel", -1)): out.append(part(f"{n}{s}").at(about(Vector((0, -8.145, AXIS_Z + sg*.17)), X, sg*close*h)))
    return out + [part(n) for n in PADDLES if n.startswith("lip")]

# ---- today
def today(h):
    out = [part("body")] + paddles(h)
    for s in (1, -1):
        for k, x in ((0, .68), (1, .99)):
            d = part(f"vent_door{s}_{k}"); d.kind = "new"; e = (min if (s*x < 0) == (k == 1) else max)
            e = s*max(abs(p.x) for p in d.v) if k else s*min(abs(p.x) for p in d.v); out.append(d.at(door(d, e, 60)(h)))
        if h: out.append(plume([Vector((s*p.x, p.y, p.z)) for p in rect(.70, .97, -7.28, -6.72, -1.0)], 1.15))
        out += [part(f"fan_duct_vent_vane{s}_{k}", "fix") for k in range(4)]
    return out

# ---- A: a round duct per engine that turns down on three slanted bearings, as on the F-35B
R, SLANT, B1, B2, WEDGE, TIP = .31, 22.5, -7.08, -7.40, .34, -8.72
bmA = whole_body()                                          # A thins the thick end lips of deck and belly to a skin, so the round duct clears them
bmesh.ops.delete(bmA, geom=[f for f in bmA.faces if .172 < abs((c := f.calc_center_median()).x) < .975 and abs(c.y + 8.07) < .012 and abs(f.normal.y) > .7], context="FACES")
doorsA = cut(bmA, .19, .95, (-8.2, -8.2), (-7.27, -7.05))
def ringA(y, tilt=0, r=R, n=24): return [Vector((NX + r*math.sin(a), y + tilt*math.tan(math.radians(SLANT))*r*math.cos(a), AXIS_Z + r*math.cos(a))) for a in (2*math.pi*i/n for i in range(n))]
saw = [p + Y*(.09 if i % 2 else 0) for i, p in enumerate(ringA(TIP, r=.25))]
B3 = B2 - WEDGE
tubeA = [loft([ringA(B1), ringA(B2 + .004, -1)]), loft([ringA(B2 - .004, -1), ringA(B3 + .004, 1)]), loft([ringA(B3 - .004, 1), ringA(TIP + .48), ringA(TIP + .45, r=R - .012), saw])]
n2, n3 = (Vector((0, math.cos(math.radians(SLANT)), sg*math.sin(math.radians(SLANT)))) for sg in (1, -1))
def swivel(h):
    c1, c2, c3 = (Vector((NX, y, AXIS_Z)) for y in (B1, B2, B3)); t = 180*h
    m2 = about(c2, n2, t); m3 = m2 @ about(c3, n3, -t); d = m3.to_3x3() @ -Y
    turn = about(c1, Y, math.degrees(math.atan2(d.x, -d.z)) if 1e-6 < h < 1 - 1e-6 else 0)      # first bearing keeps the exit on its own line
    if (turn.to_3x3() @ d).x**2 > 1e-6: turn = turn.inverted()
    return turn, turn @ m2, turn @ m3
def movingA(h, doors=None):
    d = h if doors is None else doors
    return [p.at(m) for p, m in zip(tubeA, swivel(h))] + [p.at(door(p, x, a, .035)(d)) for p, x, a in zip(doorsA, (.19, .95), (78, 108))]
def exitA(h): m = swivel(h)[2]; return [m @ p for p in ringA(TIP, r=.25)]

# ---- B: today's flat paddles on a square duct whose end folds down as one block, a lobster-tail hood opening behind it
PY, PZ = -7.95, -.685                                       # fold line, at the belly's lowest point there
bmB = whole_body(); stripB = cut(bmB, .172, .975, (-8.2, -8.2), (PY, PY), low=False)
deck = part("body").tree()
def roof(x): return deck.ray_cast(Vector((x, PY + .004, 2)), -Z)[0].z - PZ
def plateB(k):                                              # one hood plate, stowed under the deck ahead of the fold line
    xs = [.182 + i*(.965 - .182)/12 for i in range(13)]; rows = []
    for j in range(5):
        a = math.radians(24*j/4); rows.append([Vector((x, PY + math.sin(a)*(r := roof(x) - .014 - .011*k), PZ + math.cos(a)*r)) for x in xs])
    return loft(rows, "new", closed=False)
def cheekB(x):                                              # a side plate: a quarter disc beside the duct, square aft of the fold line
    r = .59; arc = [Vector((x, PY + r*math.sin(a), PZ + r*math.cos(a))) for a in (math.radians(9*i) for i in range(10))]
    v = [Vector((x, PY, PZ + .11))] + arc + [Vector((x, -8.14, PZ + .57)), Vector((x, -8.14, PZ + .13))]
    return Part(v, [tuple(range(len(v)))], "new")
platesB = [plateB(k) for k in (3, 2, 1, 0)]; cheeksB = [cheekB(.180), cheekB(.967)]
endB = [part(n + "1", "new") for n in ("hood", "keel", "lip_hinge_up", "lip_hinge_low")]
fold = lambda deg: about(Vector((0, PY, PZ)), X, deg)
def movingB(h):
    return [p.at(fold(90*h)) for p in stripB + endB + cheeksB] + [p.at(fold(22.5*(k + 1)*h)) for k, p in enumerate(platesB)]
def exitB(h): return [fold(90*h) @ Vector((x, -8.80, z)) for x, z in ((.24, -.44), (.90, -.44), (.90, -.14), (.24, -.14))]

# ---- C: nothing at the back moves; the belly under each engine opens into one large vent with full length doors
bmC = whole_body()
VX0, VX1, AFT, FORE = .18, .97, (-7.72, -7.95), (-6.70, -6.47)
lower = whole_body(); lowT = export(lower).tree(); lower.free()
def under(x, y): return lowT.ray_cast(Vector((x, y, -3)), Z)[0].z
doorsC = cut(bmC, VX0, VX1, AFT, FORE)
def vaneC(y):
    xs = [VX0 + .02 + i*(VX1 - VX0 - .04)/10 for i in range(11)]
    return loft([[Vector((x, y + dy, under(x, y) + dz)) for dy, dz in ((-.008, .03), (.008, .03), (.008, .17), (-.008, .17))] for x in xs], "fix", caps=True)
vanesC = [vaneC(-6.80 - i*.165) for i in range(6)]
def movingC(h): return [p.at(door(p, x, d)(h)) for p, x, d in zip(doorsC, (VX0, VX1), (88, 70))]

def both(ps): return ps + [mirror(p) for p in ps]
def optA(h): return [MIRA] + both(movingA(h) + ([plume(exitA(1), 1.35)] if h else []))
def cut_both(bm, args):                                     # the same opening on the left side
    x0, x1, *rest = args; cut(bm, -x1, -x0, *rest); return export(bm)
MIRA = cut_both(bmA, (.19, .95, (-8.2, -8.2), (-7.27, -7.05)))
MIRB = cut_both(bmB, (.172, .975, (-8.2, -8.2), (PY, PY), False))
MIRC = cut_both(bmC, (VX0, VX1, AFT, FORE))
def optB(h): return [MIRB] + both(movingB(h) + ([plume(exitB(1), 1.3)] if h else []))
def optC(h): return [MIRC] + paddles(h) + both(movingC(h) + vanesC + ([plume(rect(.22, .94, -7.80, -6.62, -1.0), 1.15)] if h else []))

# ---- does it clip? every moving part through its whole swing, a hair smaller so touching edges do not count
def clips(label, body, moving, extra=(), steps=20):
    others = [("body", body.tree())] + [(n, part(n).tree()) for n in FIXED + [n for n in OBJ if n.startswith(("bay_door_rear", "missile_rear"))]] + [(n, p.tree()) for n, p in extra]
    hits, low, side, aft = {}, 9, 9, 9
    for i in range(steps + 1):
        ps = moving(i/steps)
        for k, p in enumerate(ps):
            t = p.tree(.985); low = min(low, min(q.z for q in p.v)); side = min(side, min(q.x for q in p.v))
            for n, o in others:
                if t.overlap(o): hits.setdefault((k, n), []).append(i*100//steps)
    print("CLEAR", label, "lowest point %.2f, above the ground %.2f, nearest the centre line %.2f" % (low, low - GROUND, side))
    for (k, n), at in hits.items(): print("CLIP", label, "part", k, "vs", n, "at %", at)
    if not hits: print("CLIP", label, "none")
clips("A doors open first", MIRA, lambda h: movingA(h, 1)); clips("A doors", MIRA, lambda h: movingA(0, h)[3:])
for i in range(21):                                         # the duct against its own open doors
    ps = movingA(i/20, 1)
    for a in ps[:3]:
        for k, b in enumerate(ps[3:]):
            if a.tree(.985).overlap(b.tree(.985)): print("CLIP A duct vs its door", k, "at %", i*5)
clips("B", MIRB, movingB); clips("C", MIRC, movingC)
print("LINER top %.3f, stowed hood plates' lowest %.3f" % (max(p.z for p in part("liner1").v), min(q.z for p in platesB for q in p.v)))
c = lambda ring: tuple(round(q, 2) for q in sum(ring, Vector())/len(ring))
def area(ring): return sum(((a - ring[0]).cross(b - ring[0]) for a, b in zip(ring[1:], ring[2:])), Vector()).length/2
print("EXIT A flight", c(exitA(0)), "hover", c(exitA(1)), "area %.2f" % area(exitA(0)))
print("EXIT B flight", c(exitB(0)), "hover", c(exitB(1)), "area %.2f" % area(exitB(0)))
print("VENT area a side: C %.2f, today %.2f" % ((VX1 - VX0)*((FORE[0] + FORE[1] - AFT[0] - AFT[1])/2), .31*.6))

# ---- drawing: outlines, creases and open edges, with whatever is behind the skin left out
COL = {"old": ("#8a8f98", 1.1), "new": ("#c2185b", 2.2), "fix": ("#1971c2", 1.7), "fire": ("#e8590c", 2)}
def edges(p):
    e = {}
    for f in p.f:
        n = Vector()
        for a, b, d in zip(f, f[1:] + f[:1], f[2:] + f[:2]): n += (p.v[b] - p.v[a]).cross(p.v[d] - p.v[b])
        n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            if (p.v[a] - p.v[b]).length > 1e-5: e.setdefault(frozenset((a, b)), []).append(n)
    return e
CACHE = {}
def view(svg, shape, eye, up, mid, scale, cx, cy, half, box_=None):
    eye = Vector(eye).normalized(); right = Vector(up).cross(eye).normalized(); up = eye.cross(right); mid = Vector(mid)
    solid = [p for p in shape if p.kind != "fire"]; v, f = [], []
    for p in solid: f += [[i + len(v) for i in q] for q in p.f]; v += p.v
    block = BVHTree.FromPolygons(v, f); w, h = half; to = lambda p: ((p - mid).dot(right)*scale, -(p - mid).dot(up)*scale)
    for p in shape:
        if id(p) not in CACHE: CACHE[id(p)] = (p, edges(p))
        colour, width = COL[p.kind]; path = []
        for k, ns in CACHE[id(p)][1].items():
            if k in p.hide: continue
            if len(ns) == 2 and ns[0].dot(ns[1]) > math.cos(math.radians(28)) and (ns[0].dot(eye) > 0) == (ns[1].dot(eye) > 0): continue
            i, j = tuple(k); a, b = p.v[i], p.v[j]; n = max(1, int((b - a).length*scale/7)); run = None
            for s in range(n):
                q0, q1 = a.lerp(b, s/n), a.lerp(b, (s+1)/n); m = (q0 + q1)/2; u, t = to(m)
                seen = abs(u) < w and abs(t) < h and (p.kind == "fire" or block.ray_cast(m + eye*.006, eye)[0] is None)
                if seen: run = (run[0] if run else q0, q1)
                if run and (not seen or s == n-1):
                    (x0, y0), (x1, y1) = to(run[0]), to(run[1]); path.append(f"M{cx+x0:.1f} {cy+y0:.1f}L{cx+x1:.1f} {cy+y1:.1f}"); run = None
        if path: svg.append(f'<path d="{"".join(path)}" stroke="{colour}" stroke-width="{width}" fill="none"{" stroke-dasharray=\"9 6\"" if p.kind == "fire" else ""}/>')
    if abs(eye.z) < .01:
        g = cy + (mid.z - GROUND)*scale
        if g < cy + h: svg.append(f'<path d="M{cx-w} {g}H{cx+w}" stroke="#222" stroke-width="1.5"/>')
def text(svg, x, y, s, size=24, weight="normal"): svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="{weight}">{s}</text>')
def save(name, svg, w, h):
    p = os.path.join(OUT, name + ".svg")
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/>' + "".join(svg) + "</svg>")
    subprocess.run(["rsvg-convert", p, "-o", p[:-3] + "png"], check=True)
VIEWS = (("side (nose right)", (1, 0, 0), (0, 0, 1), (0, -7.45, -.6), 185), ("from behind", (0, -1, 0), (0, 0, 1), (0, -8, -.6), 190),
         ("from below (nose up)", (0, 0, -1), (0, 1, 0), (0, -7.6, 0), 190), ("from behind and below", (.62, -.70, -.36), (0, 0, 1), (0, -7.6, -.75), 165))
OPTIONS = (("today", "TODAY: side vents", today, ("Two small doors a side; the main nozzles only shut.",)),
           ("a", "A: round swivel ducts (F-35B)", optA, ("Doors open, then each duct turns down on three slanted bearings.",)),
           ("b", "B: folding flat nozzles", optB, ("The flat nozzle folds down 90 degrees as one block; a plated hood fans open behind it.",)),
           ("c", "C: big belly vents", optC, ("The nozzles stay and shut; one long vent under each engine opens with full length doors.",)))
os.makedirs(OUT, exist_ok=True)
SHAPES = {}
for key, title, fn, notes in OPTIONS:
    svg = []; text(svg, 40, 56, title, 38, "bold"); text(svg, 40, 94, notes[0], 25)
    text(svg, 1500, 56, "pink: moves   blue: new, fixed   orange: exhaust outline   grey: rest of the jet", 22)
    for row, h in enumerate((0, 1)):
        shape = SHAPES[key, h] = fn(h) + jet(h); y = 420 + row*640
        text(svg, 40, y - 275, ("FLIGHT (closed)", "HOVER (down), gear on the ground")[row], 27, "bold")
        for col, (label, eye, up, mid, scale) in enumerate(VIEWS):
            view(svg, shape, eye, up, mid, scale, 310 + col*620, y, (300, 262)); text(svg, 20 + col*620, y + 300, label, 21)
    save("rear_" + key, svg, 2500, 1380)
svg = []; text(svg, 40, 50, "Hover power, side by side (gear on the ground)", 36, "bold")
for i, (key, title, fn, _) in enumerate(OPTIONS):
    y = 260 + i*400; text(svg, 330, y - 135, title, 27, "bold")
    view(svg, SHAPES[key, 1], (1, 0, 0), (0, 0, 1), (0, -.4, -.1), 88, 800, y, (770, 185))
    view(svg, SHAPES[key, 1], (.62, -.70, -.36), (0, 0, 1), (0, -7.4, -.6), 150, 2020, y, (440, 190))
save("rear_all", svg, 2500, 1680)
