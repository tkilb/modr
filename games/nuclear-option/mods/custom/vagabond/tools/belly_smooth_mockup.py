# Mockup renders of three calmer bellies beside today's, glossy and under a bright sky, so that highlight bands show as in game.
# Never saves the model. Works on any copy of the built blend (v83 belly):
#   blender -b <copy of vagabond.blend> --python-exit-code 1 --python tools/belly_smooth_mockup.py -- today|A|B|C [view ...]
#   blender -b <copy> --python tools/belly_smooth_mockup.py -- sheet|sections        (sheet joins the finished views; needs magick)
# The shut underside is read as a height field Z(x, y); each variant is a target field T; every skin, door, seal and wall point near the
# underside moves by T - Z, and the skin is shaded with T's own slope. Prints CHECK lines. Views go to out/mockup/belly_smooth/.
import bpy, bmesh, math, os, re, subprocess, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "out", "mockup", "belly_smooth"); os.makedirs(OUT, exist_ok=True)
ARGS = sys.argv[sys.argv.index("--") + 1:]; KIND = ARGS[0]
BASE = KIND if KIND in ("today", "sheet", "sections") else KIND[0]     # B1..B3: B's cross-section with an F-22-like side profile
# (cm the belly hangs lower at its deepest, cm it rises ahead of the nozzles)
PROFILE = dict(B1=(8, 4), B2=(14, 7), B3=(22, 9))
TITLES = dict(today="TODAY (v83, creased)", A="A: F-35-like, soft twin lobes", B="B: F-22-like, flat floor, one line a side", C="C: in between, one smooth curve, crisp lower corner",
              **{k: f"{k}: B with a curved side profile, {d} cm deeper, {r} cm up aft" for k, (d, r) in PROFILE.items()},
              B3T="B3T: B3 with the curve carried into the tail")
# name: (eye direction, image up, aim, orthographic width or None, lens, distance, size)
VIEWS = {"1_game_angle": ((-.36, -.10, -1), (1, -.24, 0), (0, -2.3, -.8), 45, 18.5, (1800, 760)),
         "2_below": ((0, 0, -1), (1, 0, 0), (0, -1.3, -.8), 85, 34, (1800, 900)),
         "3_low_front": ((.75, .80, -.50), (0, 0, 1), (0, -1.0, -.6), 60, 24, (1800, 900)),
         "4_low_rear": ((.75, -.80, -.50), (0, 0, 1), (0, -1.6, -.6), 60, 24, (1800, 900)),
        "5_side_low": ((1, 0, -.22), (0, 0, 1), (0, -1.3, -.6), 60, 26, (1800, 760)),
        "6_head_on_low": ((0, 1, -.28), (0, 0, 1), (0, -1.0, -.5), 80, 26, (1800, 900)),
        "7_tail_low": ((0, -1, -.30), (0, 0, 1), (0, -2.0, -.5), 80, 26, (1800, 900)),
        "8_front_quarter": ((.55, 1, -.42), (0, 0, 1), (0, 0, -.7), 60, 24, (1800, 900)),
        "9_belly_close": ((.45, .35, -.80), (0, 1, 0), (.3, -1.6, -.85), 45, 16, (1800, 1000)),
        "10_nose_to_bays": ((.85, .55, -.35), (0, 0, 1), (.2, 2.0, -.75), 45, 16, (1800, 900)),
        # dead flat, no perspective: the 4th number is not used, the 5th is how far off the camera stands, the width shown is in ORTHO
        "ortho_side": ((1, 0, 0), (0, 0, 1), (0, -.8, 0), 50, 40, (2400, 700)),
        "ortho_front": ((0, 1, 0), (0, 0, 1), (0, 0, -.1), 50, 40, (2400, 800)),
        "ortho_rear": ((0, -1, 0), (0, 0, 1), (0, 0, -.1), 50, 40, (2400, 800))}
ORTHO = dict(ortho_side=19.0, ortho_front=13.0, ortho_rear=13.0)
if KIND == "sheet":
    for v in VIEWS:
        subprocess.run(["magick"] + [os.path.join(OUT, f"{k}_{v}.png") for k in TITLES] + ["-resize", "1300x", "-append", os.path.join(OUT, f"compare_{v}.png")], check=True)
    subprocess.run(["magick", "montage"] + [os.path.join(OUT, f"{k}_{v}.png") for k in TITLES for v in VIEWS] + ["-tile", "4x4", "-geometry", "1000x500+6+6", "-background", "#222", os.path.join(OUT, "SHEET_all.png")], check=True)
    sys.exit(0)
D = bpy.data.objects
ease = lambda t: (lambda t: t*t*(3 - 2*t))(np.clip(t, 0, 1))
table = lambda pts: (lambda p: lambda y: np.interp(y, [a for a, _ in p], [b for _, b in p]))(sorted(pts))
# the body's lower outside corner and the straight line on the trunk, as in src/skin.py and src/build.py
FACE = table([(-8.1, 1.0), (-7.0, 1.085), (-6.0, 1.11), (-4.5, 1.135), (-3.2, 1.17), (-2.05, 1.235), (1.3, 1.468), (2.5, 1.49), (3.7, 1.418)])
LOW = table([(-8.1, -.58), (-7.4, -.685), (-6.7, -.79), (-6.0, -.885), (-4.5, -.868), (2.4, -.80), (3.7, -.74)])
CANT = table([(-8.1, .06), (-7.0, .20), (-6.0, .32), (-3.3, .34), (-2.2, .30), (2.4, .30), (3.7, .353)])
corner = lambda y: FACE(y) + CANT(y)*(LOW(y) + .52)
edge = lambda y: .70 + .053*(y + 6.47)

# ----  gear folded: its doors back as built, its legs hidden
for o in D:
    if o.type != "MESH": continue
    if o.name.startswith("well_door"): o.matrix_world = Matrix()
    if re.match(r"(main|nose)_(leg|link|ram|strut|wheel|brace|light)", o.name): o.hide_render = True
    if re.match(r"store_|pylon|missile", o.name): o.hide_render = True      # clean, as in the owner's shot
bpy.context.view_layer.update()
SKINS = [o for o in D if o.type == "MESH" and re.match(r"body$|bay_door|fan_door_[LR]|vent_door|well_door", o.name)]
MOVES = SKINS + [o for o in D if o.type == "MESH" and re.match(r"fan_duct_(_seal|rim)_(fan_door_[LR]|vent)|fan_duct_bay|fan_duct_vent|fan_duct$", o.name)]

# ---- today's shut underside as a height field
DX, DY = .01, .04; XS = np.arange(0, 1.75, DX); YS = np.arange(-8.12, 5.8, DY)
def field():
    V, F = [], []
    for o in SKINS:
        n = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[i + n for i in p.vertices] for p in o.data.polygons]
    t = BVHTree.FromPolygons(V, F); Z = np.full((len(YS), len(XS)), np.nan)
    for j, y in enumerate(YS):
        for i, x in enumerate(XS):
            h = [q.z for dx, dy in ((0, 0), (.007, 0), (-.007, 0), (0, .013), (0, -.013)) if (q := t.ray_cast(Vector((max(.012, x + dx) + 2e-4, y + dy + 1e-4, -3)), Vector((0, 0, 1)))[0])]
            if h: Z[j, i] = h[0] if h[0] - min(h) < .012 else min(h)
        r = Z[j]; ok = ~np.isnan(r); Z[j] = np.interp(XS, XS[ok], r[ok]) if ok.any() else 0
    return Z
def smooth_x(Z, s):                                         # gaussian across, mirrored at the centre line; s: width per x
    full = np.concatenate([Z[:, :0:-1], Z], 1); xs = np.concatenate([-XS[:0:-1], XS]); R = np.empty_like(Z)
    for i, x in enumerate(XS):
        w = np.exp(-.5*((xs - x)/s[i])**2); R[:, i] = full @ w/w.sum()
    return R
def smooth_y(Z, s):
    R = np.empty_like(Z)
    for j, y in enumerate(YS): w = np.exp(-.5*((YS - y)/s)**2); R[j] = w @ Z/w.sum()
    return R
Z = field(); X, Y = np.meshgrid(XS, YS); XC, ZC = corner(Y), LOW(Y)
_i = np.arange(len(YS)); ZC = np.array([np.interp(corner(y), XS, Z[j]) for j, y in enumerate(YS)])[:, None] + 0*X       # the corner as built
ZC = smooth_y(ZC, .20)
hinge = np.array([np.interp(.63, XS, Z[j]) for j in _i])[:, None] + 0*X; H = smooth_y(hinge, .25)
low = np.clip(np.minimum(Z, 9), -2, 9)
def rails(pts, s):                                          # straight lines through (x, z) at each y, rounded by s
    P = np.empty_like(Z)
    for j in _i:
        a = [(float(np.broadcast_to(p, Z.shape)[j, 0]), float(np.broadcast_to(q, Z.shape)[j, 0])) for p, q in pts]; (x0, z0), (x1, z1) = a[-2:]
        a.append((x1 + 1, z1 + (z1 - z0)/(x1 - x0))); P[j] = np.interp(XS, [p for p, _ in a], [q for _, q in a])
    return smooth_x(P, np.full(len(XS), s)) if s else P
fore = ease((4.4 - Y)/2.8)                                   # the new floor grows out of the nose
trunk = ease((3.0 - Y)/2.2)                                  # and the trunks out of the intake lips
aft = 1 - ease((-7.45 - Y)/.50)                              # all of it is gone ahead of the nozzles
valley = ease((-5.6 - Y)/1.5)                                # the hollow between the engines
near_all = 1 - ease((X - .42)/.20)*ease((Y - 1.7)/1.4)
def profile(T, k):                                           # the belly's line seen from the side: deepest behind the intakes, rising to the tail
    d, r = PROFILE[k]; keys = [(-8.2, 0), (-7.0, r), (-5.6, .7*r), (-3.6, -.35*d), (-1.2, -.85*d), (.6, -d), (2.2, -.7*d), (3.8, -.25*d), (5.4, 0)]
    dz = np.interp(Y, [a for a, _ in keys], [b/100 for _, b in keys]); dz = smooth_y(dz, .45)
    return T + dz*(1 - ease((X - .72)/np.maximum(XC - .72, .05)))*near_all
def tail(k="B3", ys=-4.6, ye=-8.0):                         # B3 to ys, then one smooth run (matching its slope there) up to the nozzles
    P = variant(k); zc = P[:, int(round(.36/DX))]; g = np.gradient(zc, DY); ys = float(os.environ.get("YS", ys))
    z0, z1, g0, g1 = (np.interp(y, YS, a) for a, y in ((zc, ys), (zc, ye), (g, ys), (g, ye))); L = ys - ye; u = np.clip((ys - YS)/L, 0, 1)
    h = (2*u**3 - 3*u**2 + 1)*z0 + (u**3 - 2*u**2 + u)*(-L*g0) + (-2*u**3 + 3*u**2)*z1 + (u**3 - u**2)*(-L*g1)
    d = np.where((YS < ys) & (YS > ye), h - zc, 0)[:, None] + 0*X
    return P + d*(1 - ease((X - .72)/np.maximum(XC - .72, .05)))
def variant(k):
    if k == "B3T": return tail()
    if k == "today": return Z
    if k in PROFILE: return profile(variant(k[0]), k)
    near = near_all                                          # beside the nose only its flat bottom is touched
    if k == "A":
        S = smooth_y(np.where(np.abs(Z) < 9, smooth_x(low, np.interp(XS, [0, .75, 1.0, 1.75], [.085, .085, .05, .035])), Z), .16)
        # the lower corner is rounded too; nothing above it moves
        near = near*(1 - ease((X - XC - .06)/.08)); u = ease((5.3 - Y)/.8); w = near*(u + (trunk - u)*ease((X - .52)/.20)); return Z + (S - Z)*w*aft
    if k == "B":
        e = np.maximum(edge(Y), .70); floor = H + .004
        T = rails([(0*X, floor - .012 + .085*valley), (.18 + .0*X, floor - .012 + .050*valley), (.36 + 0*X, floor - .010), (e, floor + .022), (XC, ZC)], 0)
        crisp = rails([(0*X, floor - .012), (e, floor + .022), (XC, ZC)], .010); soft = smooth_x(T, np.interp(XS, [0, .5, .65, 1.75], [.07, .07, .012, .010])); T = crisp + (soft - crisp)*ease((-5.2 - Y)/1.4)
        end = np.array([np.interp(corner(y), XS, T[j]) for j, y in enumerate(YS)])[:, None]; T = T - smooth_y(end - ZC, .20)*ease((X - e)/np.maximum(XC - e, .05))
    if k == "C":
        T = rails([(0*X, H + .012 + .075*valley), (.36 + 0*X, H - .040 + .010*valley), (.74 + 0*X, H + .010), (XC, ZC)], .13)
        end = np.array([np.interp(corner(y), XS, T[j]) for j, y in enumerate(YS)])[:, None]; T = T - smooth_y(end - ZC, .20)*ease((X - .5)/(XC - .5))
    S = smooth_y(smooth_x(low, np.full(len(XS), .05)), .12); lead = ease((5.4 - Y)/.7)
    base = Z + (S - Z)*lead*near*(1 - ease((X - .55)/.15))*aft                   # ahead of the floor: today's nose without its creases
    w = near*aft*(fore + (trunk - fore)*ease((X - .55)/.15)); return base*(1 - w) + T*w      # runs on past the corner, so its slope there is clean
if KIND == "sections":                                       # slices across the jet, all four over one another, true proportions
    COL = dict(today="#888888", A="#c2185b", B="#1565c0", C="#2e7d32"); b = ['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="1640" font-family="sans-serif" font-size="30"><rect width="2000" height="1640" fill="white"/>']
    for i, k in enumerate(COL): b.append(f'<text x="30" y="{45 + 38*i}" fill="{COL[k]}">{TITLES[k]}</text>')
    for n, (y, lab) in enumerate(((0, "front bay"), (-3.6, "rear bay"), (-5.8, "rear bay, aft end"), (-7.0, "hover vents"))):
        b.append(f'<text x="1500" y="{290 + 360*n}">{lab}</text>')
        for k in COL:
            t = variant(k); t = np.where(X < XC, t, Z) if k in 'BC' else t; j = int(round((y - YS[0])/DY)); lim = corner(y) + .12; q = [(x, z) for x, z in zip(XS, t[j]) if .01 < x < lim]; q = [(-x, z) for x, z in q[::-1]] + q
            b.append(f'<polyline fill="none" stroke="{COL[k]}" stroke-width="{6 if k == "today" else 3}" points="' + " ".join(f"{900 + 400*x:.1f},{(-z - .35)*400 + 40 + 360*n:.1f}" for x, z in q) + '"/>')
    f = os.path.join(bpy.app.tempdir, "s.svg"); open(f, "w").write("".join(b) + "</svg>"); subprocess.run(["magick", f, os.path.join(OUT, "sections.png")], check=True); sys.exit(0)
T = variant(KIND); GX = np.gradient(T, DX, axis=1); GY = np.gradient(T, DY, axis=0)
if BASE in ("B", "C"): T = np.where(X < XC, T, Z)
DEL = T - Z
def at(A, x, y):
    u, v = min(max(abs(x)/DX, 0), len(XS) - 1.001), min(max((y - YS[0])/DY, 0), len(YS) - 1.001); i, j = int(u), int(v); a, b = u - i, v - j
    return (A[j, i]*(1 - a) + A[j, i+1]*a)*(1 - b) + (A[j+1, i]*(1 - a) + A[j+1, i+1]*a)*b

def shift(x, y):                                            # how far a point moves; B and C stop exactly at the corner
    if BASE in ("B", "C"):
        room = float(corner(y)) - abs(x)
        if room <= 0: return 0.0
        if room < .025: return at(DEL, corner(y) - .025, y)*room/.025
    return at(DEL, x, y)
# ---- bend the parts
def cut(bm, co, no, lo=None, hi=None):
    co, no = Vector(co), Vector(no); fs = []
    for f in bm.faces:
        if f.calc_center_median().z > -.42 or f.normal.z > -.12 and f.normal.z < 2 and is_body: continue
        q = [(v.co - co).dot(no) for v in f.verts]
        if min(q) < -2e-4 and max(q) > 2e-4: fs.append(f)
    if fs: bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-4, plane_co=co, plane_no=no)
inside_xy = lambda c: abs(c.x) < 1.6 and -8.1 < c.y < 5.4
if KIND != "today":
    for o in MOVES:
        me = o.data; is_body = o.name == "body"; fine = o in SKINS and "side" not in o.name and not re.match("well_door-?1", o.name); bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
        if not is_body: bm.transform(o.matrix_world)
        x0, x1 = min(v.co.x for v in bm.verts), max(v.co.x for v in bm.verts); y0, y1 = min(v.co.y for v in bm.verts), max(v.co.y for v in bm.verts)
        step = .035 if fine else .07
        for i in range(-40, 41):
            if x0 < i*step < x1 and abs(i*step) < 1.42: cut(bm, (i*step, 0, 0), (1, 0, 0))
        for i in range(-68, 45):
            if y0 < i*.12 < y1: cut(bm, (0, i*.12, 0), (0, 1, 0))
        if fine and BASE == "B":
            for g in (1, -1):
                for d in (-.02, 0, .02): cut(bm, (g*(.70 + d), -6.47, 0), Vector((1, -g*.053, 0)).normalized())
        bm.normal_update(); shade = {}
        for f in bm.faces:                                  # which faces are the visible underside, before anything moves
            c = f.calc_center_median()
            if o in SKINS and inside_xy(c) and f.normal.z < -.12 and c.z < -.42 and all(abs(v.co.z - at(Z, v.co.x, v.co.y)) < .022 for v in f.verts): shade[f.index] = True
        for v in bm.verts:
            x, y, z = v.co
            if not inside_xy(v.co) or z > -.42: continue
            up = z - at(Z, x, y); w = 1 - float(ease((up - .07)/.30)) if up > .07 else 1.0
            if up > -.05: v.co.z = z + shift(x, y)*w
        for e in bm.edges:                                  # creases that the new shape no longer has
            if len(e.link_faces) == 2 and all(f.index in shade for f in e.link_faces) and all(abs(at(DEL, v.co.x, v.co.y)) > 1e-3 for v in e.verts): e.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if not is_body: o.matrix_world = Matrix()
        if shade:
            nor = [Vector(n.vector) for n in me.corner_normals]
            for p in me.polygons:
                if p.index not in shade or BASE in ("B", "C") and abs(p.center.x) > corner(p.center.y) - .003: continue
                for li in p.loop_indices:
                    q = me.vertices[me.loops[li].vertex_index].co; q = q.lerp(p.center, min(.45, .012/max((p.center - q).length, 1e-6)))
                    if abs(at(DEL, q.x, q.y)) < 5e-4 and (KIND != "A" or q.y > 2.2) and abs(q.x) > .70: continue
                    n = Vector((math.copysign(at(GX, q.x, q.y), q.x), at(GY, q.x, q.y), -1)); nor[li] = n.normalized()
            me.normals_split_custom_set(nor)
    # ---- what it costs
    bpy.context.view_layer.update()
    def tree(os_): V, F = [], []; [(F.extend([[i + len(V) for i in p.vertices] for p in o.data.polygons]), V.extend(o.matrix_world @ v.co for v in o.data.vertices)) for o in os_]; return BVHTree.FromPolygons(V, F)
    doors = tree([o for o in SKINS if re.match("bay_door_(front|rear)", o.name)]); mis = [o for o in D if re.match("missile_(front|rear)", o.name)]
    print("CHECK", KIND, "shut bay doors to missiles cm %.1f" % (100*min(doors.find_nearest(v.co)[3] for o in mis for v in o.data.vertices)))
    m = (X < 1.5) & (Y < 5.2); print("CHECK", KIND, "moved cm, up %.1f down %.1f | lowest point %.3f (today %.3f)" % (100*DEL[m].max(), -100*DEL[m].min(), T[m].min(), Z[m].min()))
    sel = (np.abs(X - .9) < .3) & (Y < 1) & (Y > -6); print("CHECK", KIND, "trunk moved cm, up %.1f down %.1f" % (100*DEL[sel].max(), -100*DEL[sel].min()))
    for lab, x, a, b in (("front bay", .63, -2.3, 1.6), ("rear bay", .63, -6.2, -2.4), ("fan", .63, 1.55, 3.0), ("nose gear", .21, 3.1, 4.85)):
        ys = np.arange(a, b, .1); q = np.array([at(T, x, y) for y in ys]); q0 = np.array([at(Z, x, y) for y in ys])
        off = lambda q: 1000*np.abs(q - np.polyval(np.polyfit(ys, q, 1), ys)).max(); print("CHECK", KIND, lab, "hinge line off straight mm %.1f (today %.1f), moved cm %.1f to %.1f" % (off(q), off(q0), 100*(q - q0).min(), 100*(q - q0).max()))
    print("CHECK", KIND, "vent skin to duct floor cm %.1f (today %.1f)" % tuple(100*min(-.465 - at(A, x, y) for x in (.25, .353, .527, .70, .9) for y in (-6.75, -6.9, -7.1, -7.3, -7.5, -7.7)) for A in (T, Z)))
    for y in (2.2, 0, -3.6, -5.5, -7.0): print("CHECK", KIND, "section", y, " ".join("%.2f:%.3f/%.3f" % (x, at(T, x, y), at(Z, x, y)) for x in (.01, .18, .36, .53, .63, .7, .85, .95, 1.05, 1.2)))

# ---- looks: glossy light grey, a bright hazy sky, a tan ground and a sun
skin = bpy.data.materials["skin"]; b = next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
for i in ("Base Color", "Metallic", "Roughness"):
    for l in list(b.inputs[i].links): skin.node_tree.links.remove(l)
b.inputs["Base Color"].default_value = (.50, .53, .57, 1); b.inputs["Metallic"].default_value = .75; b.inputs["Roughness"].default_value = .20
sc = bpy.context.scene
for o in list(D):
    if o.type in ("LIGHT", "CAMERA"): D.remove(o)
def world(up, glow):                                        # up: the sky's zenith; glow: where the bright haze round the sun is, both in the jet's axes
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; t = w.node_tree; N, L = t.nodes.new, t.links.new; bg = t.nodes["Background"]; g = N("ShaderNodeTexCoord").outputs["Generated"]
    def dot(v): n = N("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; L(g, n.inputs[0]); n.inputs[1].default_value = Vector(v).normalized(); return n.outputs["Value"]
    def ramp(src, pts, lo, hi):
        m = N("ShaderNodeMapRange"); L(src, m.inputs["Value"]); m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = lo, hi
        r = N("ShaderNodeValToRGB"); L(m.outputs["Result"], r.inputs["Fac"]); e = r.color_ramp.elements
        while len(e) < len(pts): e.new(.5)
        for k, (p, c) in zip(e, pts): k.position = p; k.color = (*c, 1)
        return r.outputs["Color"]
    sky = ramp(dot(up), [(0, (.17, .14, .12)), (.42, (.22, .18, .16)), (.49, (.40, .42, .46)), (.53, (.85, .90, .97)), (.66, (.32, .48, .74)), (1, (.10, .20, .42))], -1, 1)
    sun = ramp(dot(glow), [(0, (0, 0, 0)), (.50, (.02, .02, .02)), (.86, (.18, .18, .17)), (.96, (.6, .58, .55)), (1, (1, .97, .92))], .55, 1)
    s = N("ShaderNodeVectorMath"); s.operation = "SCALE"; L(sun, s.inputs[0]); s.inputs["Scale"].default_value = 4.5
    a = N("ShaderNodeVectorMath"); a.operation = "ADD"; L(sky, a.inputs[0]); L(s.outputs[0], a.inputs[1]); L(a.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
MATTE = os.environ.get("MATTE")                              # dull mid grey and dimmer, to judge the shape without the glare
if MATTE: b.inputs["Base Color"].default_value = (.23, .25, .28, 1); b.inputs["Metallic"].default_value = .1; b.inputs["Roughness"].default_value = .55
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = -.6 if MATTE else .15
try: bpy.context.preferences.addons["cycles"].preferences.compute_device_type = "NONE"
except Exception: pass
for name, (eye, up, aim, lens, dist, size) in VIEWS.items():
    if len(ARGS) > 1 and name not in ARGS[1:]: continue
    cam.data.type = "ORTHO" if name in ORTHO else "PERSP"; cam.data.ortho_scale = ORTHO.get(name, 6)
    e = Vector(eye).normalized(); f = -e; u = Vector(up); r = f.cross(u).normalized(); u = r.cross(f)
    cam.matrix_world = Matrix.Translation(Vector(aim) + e*dist) @ Matrix((r, u, -f)).transposed().to_4x4(); cam.data.lens = lens; cam.data.clip_end = 200
    # the jet is banked, so the belly faces the horizon, and the sun's haze sits where the floor mirrors it to the camera, as in the owner's shot
    n = Vector((0, 0, -1)); mirror = 2*n.dot(e)*n - e; world((1, -.15, -.22), mirror + Vector((.10, .06, 0)))
    sc.render.resolution_x, sc.render.resolution_y = size; p = os.path.join(OUT, f"{KIND}_{name}{'_matte' if MATTE else ''}.png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    subprocess.run(["magick", p, "-gravity", "northwest", "-pointsize", "40", "-fill", "white", "-undercolor", "#000000aa", "-annotate", "+16+12", f" {TITLES[KIND]} ", p], check=True)
