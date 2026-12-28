# Wire animation (GIF) of the right main gear raising and lowering, with the fixed small door and its two openings labelled.
# Geometry: the meshes as built in the given .blend (never saved). Motion: main_legs_pose and MAIN_SEQ read out of src/ without running the build.
#   TMPD=/some/tmp blender -b copy_of_vagabond.blend --python-exit-code 1 --python tools/gear_wire_anim.py
import ast, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from wire_lib import *
SRC, TMPD = os.path.join(HERE, "..", "src"), os.environ["TMPD"]
OUTF = os.path.join(HERE, "..", "out", "mockup", "gear", "wire_anim_gear.gif")

def take(path, names, ns):                                  # runs only the named top-level definitions of a source file
    def named(n):
        if isinstance(n, (ast.FunctionDef,)): return {n.name}
        if isinstance(n, ast.Assign): return {t.id for q in n.targets for t in ast.walk(q) if isinstance(t, ast.Name)}
        return set()
    body = [n for n in ast.parse(open(path).read()).body if named(n) & names]
    exec(compile(ast.Module(body=body, type_ignores=[]), path, "exec"), ns)
core = {o.name: o for o in bpy.data.objects}
ns = dict(bpy=bpy, math=math, Vector=Vector, Matrix=Matrix, about=about, core=core, main_panels=[core["well_door_leg1"], core["well_door_leg-1"]],
          X_=Vector((1, 0, 0)), Y_=Vector((0, 1, 0)), Z_=Vector((0, 0, 1)))
take(os.path.join(SRC, "gear.py"), {"GROUND"}, ns)
take(os.path.join(SRC, "main_wells.py"), {"MAIN_SEQ", "main_step", "HX1", "BIG_OPEN"}, ns)
take(os.path.join(SRC, "main_legs.py"), set("MP ME MHUB MWHEEL DROOP MD MKN RAM_A RAM_B LK0 LK1 LN LLEN link_knee LE main_swing RAM_L RAM_CYL RAM_ROD RAM_U _FLIP aim MAIN_PARTS main_legs_pose".split()), ns)
MP, step = ns["MP"], ns["main_step"]
plate, door = core["well_door_small1"], core["well_door1"]

# ---- the plate's openings: the notches in its skin face's outline
def outline():
    me = plate.data; E = {}
    for p in me.polygons:
        if p.material_index == 0:
            for k in p.edge_keys: E[k] = E.get(k, 0) + 1
    adj = {}
    for (a, b), n in E.items():
        if n == 1: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loop = [next(iter(adj))]; prev = None
    while True:
        n = [j for j in adj[loop[-1]] if j != prev]; prev = loop[-1]
        if not n or n[0] == loop[0]: break
        loop.append(n[0])
    return [plate.matrix_world @ me.vertices[i].co for i in loop]
LOOP = outline(); XO = max(p.x for p in LOOP)
i0 = next(i for i, p in enumerate(LOOP) if p.x < .93)        # start on the inboard edge, so no notch is split
LOOP = LOOP[i0:] + LOOP[:i0]
runs, cur = [], []
for i, p in enumerate(LOOP):
    if .93 < p.x < XO - .002 and -3.75 < p.y < -3.12: cur.append(i)
    elif cur: runs.append(cur); cur = []
if cur: runs.append(cur)
NOTCH = [[LOOP[i] for i in [r[0] - 1] + r + [(r[-1] + 1) % len(LOOP)]] for r in runs]
NOTCH = sorted(sorted(NOTCH, key=lambda n: min(p.y for p in n) - max(p.y for p in n))[:2], key=lambda n: n[0].y)
for n in NOTCH: print("ANIM notch x %.3f-%.3f y %.3f-%.3f" % (min(p.x for p in n), max(p.x for p in n), min(p.y for p in n), max(p.y for p in n)), len(n))
NOTCH.sort(key=lambda n: sum(p.y for p in n)/len(n))

ARMN, BRN = NOTCH                                           # aft one: the arm; forward one: the drag brace

# ---- parts
def lumps(o):                                               # connected pieces of a mesh, in vertex order
    par = list(range(len(o.data.vertices)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in o.data.polygons:
        for i in p.vertices[1:]: par[f(i)] = f(p.vertices[0])
    g = {}
    for p in o.data.polygons: g.setdefault(f(p.vertices[0]), []).append(list(p.vertices))
    return [g[k] for k in sorted(g, key=lambda k: min(min(q) for q in g[k]))]
LEG = lumps(core["main_leg1"]); assert len(LEG) == 8, len(LEG)
BRACE_L = (4, 5)                                            # order of the solids in main_legs.py: the drag brace and its foot
def sub(o, faces, col, wide):
    ids = sorted({i for f in faces for i in f}); at = {i: k for k, i in enumerate(ids)}
    return Part([o.matrix_world @ o.data.vertices[i].co for i in ids], [[at[i] for i in f] for f in faces], col, wide)
C_PLATE, C_OPEN, C_ARM, C_BRACE, C_HINGE, C_PANEL, C_BIG, C_REST = "#8a6d1d", "#e0009a", "#111111", "#0a8a3a", "#e00000", "#e8730c", "#2456d6", "#8a8f98"
e = sorted((v.co.copy() for v in door.data.vertices if abs(v.co.x - ns["HX1"]) < .02), key=lambda p: (p.y, p.z))
HP, HA = e[0] - Vector((0, 0, .006)), (e[-1] - e[0]).normalized()
big0 = part("well_door1", C_BIG, 1.8); PLATE = part("well_door_small1", C_PLATE, 1.6)
def frame_parts(q):
    ns["main_legs_pose"](q); bpy.context.view_layer.update()
    c = 1 - step(q, "doors shut"); w = step(q, "big opens")*c
    leg = core["main_leg1"]
    d = dict(arm=sub(leg, [f for i, l in enumerate(LEG) if i not in BRACE_L for f in l], C_ARM, 2.0),
             brace=sub(leg, [f for i in BRACE_L for f in LEG[i]], C_BRACE, 2.4),
             panel=part("well_door_leg1", C_PANEL, 1.8), big=big0.at(about(HP, HA, -ns["BIG_OPEN"]*w)),
             rest=[part(f"main_{k}1", C_REST, 1.0) for k in ("strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod")],
             brk=part("main_bracket1", C_PANEL, 1.0))
    return d
body = part("body"); SEC_Y = sum(p.y for p in (ARMN[0], ARMN[-1]))/2
SKIN = [s for s in cut_lines([body], (0, SEC_Y, 0), (0, 1, 0)) if s[0].x > 0]
PSEC = cut_lines([PLATE], (0, SEC_Y, 0), (0, 1, 0))

# ---- timeline: raise 2.4 s, hold 0.6, lower 2.4, hold 0.6, at 15 frames a second
N, HOLD = 36, 9
SEQ = [i/N for i in range(N + 1)] + [1]*(HOLD - 1) + [1 - i/N for i in range(1, N + 1)] + [0]*(HOLD - 1)
PHASE = ["RAISING"]*N + ["UP and locked"] + ["UP and locked"]*(HOLD - 1) + ["LOWERING"]*(N - 1) + ["DOWN"] + ["DOWN"]*(HOLD - 1)
FR = {q: frame_parts(q) for q in sorted(set(SEQ))}
tp = tree([PLATE])
HITS = {k: [round(q, 2) for q, d in FR.items() if tree([d[k]]).overlap(tp)] for k in ("arm", "brace", "panel")}
print("ANIM moving parts touching the fixed plate (frames' q):", HITS)

# ---- views
W, H = 1600, 920
def fit(eye, up, box, pts, pad=14):
    ev = Vector(eye).normalized(); r = Vector(up).cross(ev).normalized(); u = ev.cross(r)
    a = [p.dot(r) for p in pts]; b = [p.dot(u) for p in pts]
    k = min((box[2] - box[0] - 2*pad)/(max(a) - min(a)), (box[3] - box[1] - 2*pad)/(max(b) - min(b)))
    mid = r*(min(a) + max(a))/2 + u*(min(b) + max(b))/2
    return View(None, eye, up, mid, ((box[0] + box[2])/2, (box[1] + box[3])/2), k)
def allp(d): return [p for k in ("arm", "brace", "panel", "big", "brk") for p in d[k].v] + [p for q in d["rest"] for p in q.v]
PTS = [p for d in FR.values() for p in allp(d)] + PLATE.v
FBOX, QBOX, ZBOX = (0, 120, 960, 800), (960, 70, 1600, 540), (960, 550, 1600, 920)
VF = fit((0, 1, 0), (0, 0, 1), (90, 170, 870, 720), PTS)
VQ = fit((.55, .35, -.76), (0, 0, 1), (975, 120, 1585, 530), PTS)
VZ = fit((0, 1, 0), (0, 0, 1), (975, 600, 1585, 905), [Vector((.70, 0, -1.17)), Vector((1.30, 0, -.68))], 0)

def draw(view, S, parts):
    view.s = S
    for p in parts: view.draw([p])
def fill(S, view, pts, col, op, stroke="none", wide=0):
    S.b.append(f'<polygon fill="{col}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{wide}" points="' + " ".join("%.1f,%.1f" % view.px(p) for p in pts) + '"/>')
def faces(S, view, p, op):
    for f in p.f: fill(S, view, [p.v[i] for i in f], p.col, op)
def label(S, x, y, s, col, to=None, anchor="start", size=20):
    if to:
        ex = x - 6 if anchor == "start" and to[0] < x else x + 6 if anchor == "end" and to[0] > x else x + (len(s)*size*.27)*(1 if anchor == "start" else -1)
        S.line((ex, y - size*.35 if ex in (x - 6, x + 6) else y + (6 if to[1] > y else -size)), to, col, 1.3)
        S.b.append(f'<circle cx="{to[0]:.1f}" cy="{to[1]:.1f}" r="4" fill="{col}"/>')
    S.b.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="bold" text-anchor="{anchor}" fill="{col}" stroke="white" stroke-width="5" paint-order="stroke">{s}</text>')
def cen(pts): pts = list(pts); return sum(pts, Vector())/len(pts)
def scene3(S, V, d, close=False):
    V.s = S
    faces(S, V, PLATE, .05 if close else .13)
    for n in NOTCH: fill(S, V, n, C_OPEN, .10 if close else .30, C_OPEN, 2.5)
    faces(S, V, d["panel"], .04 if close else .07)
    if not close: faces(S, V, d["big"], .07)
    for a, b in SKIN: V.seg(a, b, "#c4c4c4", 1.5)
    if not close: draw(V, S, d["rest"] + [d["brk"]])
    draw(V, S, [PLATE] if not close else [])
    draw(V, S, [d["panel"]] + ([] if close else [d["big"]]))
    draw(V, S, [d["arm"], d["brace"]])
    if close:
        for a, b in PSEC: V.seg(a, b, C_PLATE, 4)
def hinge_mark(S, V):
    x, y = V.px(MP)
    S.b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="white" stroke="{C_HINGE}" stroke-width="3"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{C_HINGE}"/>')
    return x, y

MD, ME = ns["MD"], ns["ME"]
def frame(i, q):
    d = FR[q]; S = Sheet(W, H, "", ""); deg = 90*step(q, "leg swings")
    S.text(24, 40, "Right main gear: small door is FIXED skin; the leg swings on a hinge inside the belly", size=27, bold=True)
    S.text(24, 74, f"{PHASE[i]}    leg swung {deg:2.0f} of 90 deg", "#333", 24)
    for b in (QBOX, ZBOX): S.b.append(f'<rect x="{b[0]}" y="{b[1]}" width="{b[2]-b[0]}" height="{b[3]-b[1]}" fill="none" stroke="#999"/>')
    m = ns["main_swing"](step(q, "leg swings"))
    arm_at, br_at = m @ MP.lerp(ME, .72), m @ ME.lerp(MP + Vector((0, .6, 0)), .55)
    # front
    scene3(S, VF, d); h = hinge_mark(S, VF)
    S.text(24, 110, "FRONT (looking aft): inboard is to the right", "#555", 19, True)
    label(S, 930, 205, "HINGE (stays put)", C_HINGE, h, "end")
    label(S, 930, 260, "FIXED PLATE (never moves)", C_PLATE, VF.px(cen([LOOP[0], Vector((LOOP[0].x, -3.4, LOOP[0].z))])), "end")
    label(S, 930, 760, "STRUT ARM", C_ARM, VF.px(arm_at), "end")
    label(S, 640, 790, "DRAG BRACE", C_BRACE, VF.px(br_at), "end")
    label(S, 24, 160, "LEG PANEL (on the leg)", C_PANEL, VF.px(cen(d["panel"].v)))
    label(S, 24, 790, "BIG DOOR", C_BIG, VF.px(cen(d["big"].v)))
    S.text(24, 830, "Grey: strut, wheel, ram", "#666", 18)
    S.text(24, 870, "Flat front view: the plate and the arm overlap on screen. The two views on the right show the gap.", "#333", 19)
    # three-quarter
    scene3(S, VQ, d); h = hinge_mark(S, VQ)
    S.text(975, 96, "THREE-QUARTER (from below, front, outboard)", "#555", 19, True)
    label(S, 1585, 145, "HINGE", C_HINGE, h, "end", 18)
    label(S, 975, 145, "FIXED PLATE", C_PLATE, VQ.px(Vector((.90, -3.45, LOOP[0].z + .02))), size=18)
    label(S, 975, 500, "ARM OPENING", C_OPEN, VQ.px(cen(ARMN)), size=18)
    label(S, 975, 528, "BRACE OPENING", C_OPEN, VQ.px(cen(BRN)), size=18)
    label(S, 1585, 500, "STRUT ARM", C_ARM, VQ.px(arm_at), "end", 18)
    label(S, 1585, 528, "BRACE", C_BRACE, VQ.px(br_at), "end", 18)
    # close-up section
    S.b.append(f'<clipPath id="z"><rect x="{ZBOX[0]}" y="{ZBOX[1]}" width="{ZBOX[2]-ZBOX[0]}" height="{ZBOX[3]-ZBOX[1]}"/></clipPath><g clip-path="url(#z)">')
    scene3(S, VZ, d, True); h = hinge_mark(S, VZ); S.b.append('</g>')
    S.text(975, 576, "CLOSE-UP: slice through the arm opening", "#555", 19, True)
    S.text(975, 600, "thick olive = solid plate; nothing there = the opening", C_PLATE, 17)
    label(S, 1585, 640, "HINGE", C_HINGE, h, "end", 18)
    if PSEC:
        a, b = min(PSEC, key=lambda s: (s[0] + s[1]).x); label(S, 1585, 910, "solid plate ends here", C_PLATE, VZ.px(max((p for s in PSEC for p in s), key=lambda p: p.x)), "end", 17)
    S.b.append("</svg>")
    f = os.path.join(TMPD, f"f{i:03d}")
    open(f + ".svg", "w").write("".join(S.b))
    subprocess.run(["rsvg-convert", f + ".svg", "-o", f + ".png"], check=True)
os.makedirs(TMPD, exist_ok=True)
for i, q in enumerate(SEQ): frame(i, q)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "15", "-i", os.path.join(TMPD, "f%03d.png"),
                "-vf", "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none", "-loop", "0", OUTF], check=True)
print("ANIM", OUTF, len(SEQ), "frames")
