# Wires and solid views: main gear with at most 2 flaps. Reads out/vagabond.blend (gear down) and saves nothing into it.
#   blender -b out/vagabond.blend --python tools/gear_2flap_mockup.py
import bpy, bmesh, math, os, subprocess
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mockup"); TMP = bpy.app.tempdir
O = bpy.data.objects; V = Vector
MP, ME, RAM_A = V((.82, -3.6, -.78)), V((1.31, -3.6, -.99)), V((.70, -3.82, -.05)); RAM_B = MP.lerp(ME, .5) - V((0, .09, 0))
SEAM, CREASE, RELIEF = 1.11, 1.205, .025
def about(p, a, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, a) @ Matrix.Translation(-p)
def geo(o, m=None):
    m = m or Matrix(); return ([m @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
def cut(o, boxes):                          # copy of o's mesh without the faces inside the (x0, x1, y0, y1) boxes
    bm = bmesh.new(); bm.from_mesh(o.data)
    for x0, x1, y0, y1 in boxes:
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    def inside(f):
        c = f.calc_center_median(); return any(x0 < c.x < x1 and y0 < c.y < y1 for x0, x1, y0, y1 in boxes)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f)], context="FACES")
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    g = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return g
def join(*gs):
    v, f = [], []
    for gv, gf in gs: f += [[i + len(v) for i in p] for p in gf]; v += gv
    return v, f
def move(g, m): return ([m @ p for p in g[0]], g[1])
small, leg, big = O["well_door_small1"], O["well_door_leg1"], O["well_door1"]
FAR = (-9, 9)
# slots: arm (with ram rod) and drag brace; A stops at today's seam, B at the panel's crease
SLOTS_A = [(.945, SEAM + .01, -3.745, -3.515), (.975, SEAM + .01, -3.415, -3.18)]
SLOTS_B = [(.945, CREASE + .02, -3.76, -3.50), (.975, SEAM + .01, -3.425, -3.17), (1.05, CREASE + .02, -3.52, -3.30)]
fixed_A = cut(small, SLOTS_A + [(SEAM - RELIEF, 9, *FAR)])
fixed_B = join(cut(small, SLOTS_B), cut(leg, [(CREASE - RELIEF, 9, *FAR)] + SLOTS_B))
panel = {"CURRENT": geo(leg), "A": geo(leg), "B": cut(leg, [(-9, CREASE, *FAR)])}
FIXED = {"A": fixed_A, "B": fixed_B}
def hinge(o, hx):
    e = sorted((v.co.copy() for v in o.data.vertices if abs(v.co.x - hx) < .012), key=lambda p: (p.y, p.z))
    return e[0] - V((0, 0, .006)), (e[-1] - e[0]).normalized()
def step(q, a, b): u = max(0, min(1, (q - a)/(b - a))); return u*u*(3 - 2*u)
hb, hs = hinge(big, 2.29), hinge(small, .885)
PARTS = ("leg", "bracket", "strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod")
def gear(q):                                # world geometry of the right leg's parts at q (0 down, 1 up)
    t = step(q, .2, .75); e = (ME.lerp(V((1.345, -3.6, ME.z - 1)), 0), ); m = about(MP, "Y", -90*t); res = {}
    droop = 1 - step(q, 0, .2)
    for p in PARTS:
        o = O[f"main_{p}1"]
        if droop > .999: res[p] = geo(o, o.matrix_world); continue          # as saved: down, hanging
        w = m
        if p.startswith("ram"):
            b = m @ RAM_B; R = (RAM_B - RAM_A).normalized().rotation_difference((b - RAM_A).normalized()).to_matrix().to_4x4()
            a_, b_ = (RAM_A, RAM_A) if p == "ram_cyl" else (RAM_B, b); w = Matrix.Translation(b_) @ R @ Matrix.Translation(-a_)
        res[p] = geo(o, w)
    return res, about(MP, "Y", 90*(1 - t))
def flaps(opt, q):
    """name -> (geometry, colour, moving)"""
    _, pm = gear(q); c = 1 - step(q, .77, 1); bo = c*step(q, 0, .2)
    r = {"BIG DOOR well_door1": (move(geo(big), about(hb[0], hb[1], -95*bo)), "#2456d6", True),
         "LEG PANEL well_door_leg1": (move(panel[opt], pm), "#d62424", True)}
    if opt == "CURRENT": r["SMALL DOOR well_door_small1"] = (move(geo(small), about(hs[0], hs[1], 168*c)), "#17a02c", True)
    else: r["FIXED PLATE (never moves)"] = (FIXED[opt], "#8a6d1d", False)
    return r
# ---- clearance over the whole motion
def samples(g, step_=.015):
    v, f = g
    for p in f:
        for i in range(1, len(p) - 1):
            a, b, c = v[p[0]], v[p[i]], v[p[i+1]]; n = max(1, int(max((b-a).length, (c-a).length, (c-b).length)/step_))
            for j in range(n+1):
                for k in range(n+1-j): yield a + (b-a)*(j/n) + (c-a)*(k/n)
REPORT = {}
for opt in ("A", "B"):
    tf = BVHTree.FromPolygons(*FIXED[opt]); hit = {}; near = {}
    for k in range(101):
        q = k/100; parts, pm = gear(q)
        movers = dict(parts); movers["leg_panel"] = move(panel[opt], pm)
        for n, g in movers.items():
            if tf.overlap(BVHTree.FromPolygons(*g)): hit.setdefault(n, []).append(k)
            elif k % 4 == 0 and n in ("leg", "ram_rod", "leg_panel"):
                d = min((h[3] for h in (tf.find_nearest(p) for p in samples(g)) if h[3] is not None), default=9)
                near[n] = min(near.get(n, (9, 0)), (d, k))
    REPORT[opt] = hit
    print("CHECK", opt, "fixed plate vs moving parts, hits:", {n: (v[0], v[-1], len(v)) for n, v in hit.items()} or "none")
    print("CHECK", opt, "nearest without contact, mm:", {n: (round(1000*d, 1), k) for n, (d, k) in near.items()})
# ---- wires
def feature(g, deg=18):
    v, f = g; key = lambda p: (round(p.x, 4), round(p.y, 4), round(p.z, 4)); E = {}
    for p in f:
        if len(p) < 3: continue
        n = (v[p[1]] - v[p[0]]).cross(v[p[2]] - v[p[0]])
        if n.length < 1e-12: continue
        for a, b in zip(p, p[1:] + p[:1]): E.setdefault(tuple(sorted((key(v[a]), key(v[b])))), []).append(n.normalized())
    return [(V(a), V(b)) for (a, b), ns in E.items() if len(ns) == 1 or ns[0].angle(ns[1], 0) > math.radians(deg)]
def near_well(e): return all(.35 < p.x < 2.55 and -4.45 < p.y < -2.6 and p.z < .15 for p in e)
AIR = [e for o in bpy.data.objects if o.type == "MESH" and (o.name == "body" or o.name.startswith("wing")) for e in feature(geo(o, o.matrix_world), 12) if near_well(e)]
VIEWS = {"front": (V((0, 1, 0)), "FRONT (from the nose, looking aft)"), "side": (V((1, 0, 0)), "SIDE (from outboard)"),
         "below": (V((0, .001, -1)), "BELOW (nose at top)"), "quarter": (V((.75, .6, -.45)), "THREE-QUARTER (from front, outboard, below)")}
def basis(d, name):
    d = d.normalized(); up = V((0, 1, 0)) if name == "below" else V((0, 0, 1)); r = (-d).cross(up).normalized(); return r, r.cross(-d).normalized()
CW, CH, TOP = 620, 560, 150
STATES = (("GEAR DOWN", 0), ("MID-SWING (45%)", .45), ("GEAR UP", 1))
TITLES = {"CURRENT": "CURRENT", "A": "OPTION A: small door fixed, 2 slots", "B": "OPTION B: A, and panel's bent top fixed too"}
NOTE = {("CURRENT", 0): ["OPEN: small door, leg panel", "SHUT: big door"], ("CURRENT", .45): ["OPEN: big door, small door, leg panel = 3", ""],
        ("CURRENT", 1): ["all shut", ""], ("A", 0): ["SHOWS: leg panel only (still bent)", "SHUT: big door. Fixed plate never moves"],
        ("A", .45): ["OPEN: big door, leg panel = 2", ""], ("A", 1): ["all shut; slots open (dark holes)", ""],
        ("B", 0): ["SHOWS: flat leg panel only", "SHUT: big door. Fixed plate never moves"], ("B", .45): ["OPEN: big door, leg panel = 2", ""],
        ("B", 1): ["all shut; longer slots open (dark holes)", ""]}
for vn, (d, label) in VIEWS.items():
    r, u = basis(d, vn); P = lambda p: (p.dot(r), p.dot(u))
    cells = {}; pts = []
    for opt in TITLES:
        for sn, q in STATES:
            fl = flaps(opt, q); parts, _ = gear(q); cells[opt, q] = (fl, parts)
            pts += [P(p) for g, *_ in fl.values() for p in g[0]] + [P(p) for g in parts.values() for p in g[0]]
    x0, x1 = min(p[0] for p in pts) - .1, max(p[0] for p in pts) + .1; y0, y1 = min(p[1] for p in pts) - .1, max(p[1] for p in pts) + .1
    s = min(CW/(x1 - x0), (CH - 70)/(y1 - y0))
    W, H = 3*CW, TOP + 3*CH
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif"><rect width="{W}" height="{H}" fill="white"/>',
           f'<text x="20" y="38" font-size="30" font-weight="bold">Main gear, right side: {label}</text>']
    for i, (c, t) in enumerate((("#2456d6", "BIG DOOR (well_door1): moves"), ("#d62424", "LEG PANEL (well_door_leg1): moves with the leg"),
                                 ("#17a02c", "SMALL DOOR (well_door_small1): current only, moves"), ("#8a6d1d", "FIXED PLATE with strut slots: proposed, never moves"))):
        x, y = 20 + (i % 2)*700, 70 + (i//2)*32
        svg.append(f'<rect x="{x}" y="{y-18}" width="26" height="20" fill="{c}"/><text x="{x+36}" y="{y}" font-size="21">{t}</text>')
    for col, opt in enumerate(TITLES):
        for row, (sn, q) in enumerate(STATES):
            ox, oy = col*CW, TOP + row*CH
            T = lambda p: (ox + (p.dot(r) - x0)*s, oy + 60 + (y1 - p.dot(u))*s)
            line = lambda es, c, w, op=1: svg.append(f'<path stroke="{c}" stroke-width="{w}" stroke-opacity="{op}" fill="none" d="' +
                                             "".join("M%.1f %.1fL%.1f %.1f" % (*T(a), *T(b)) for a, b in es) + '"/>')
            svg.append(f'<clipPath id="c{col}{row}"><rect x="{ox}" y="{oy}" width="{CW}" height="{CH}"/></clipPath><g clip-path="url(#c{col}{row})">')
            fl, parts = cells[opt, q]; line(AIR, "#b0b0b0", .8)
            for g in parts.values(): line(feature(g, 30), "#222222", 1, .75)
            for n, (g, c, mv) in fl.items():
                svg.append("".join(f'<polygon fill="{c}" fill-opacity="{.10 if len(p) else 0}" points="' + " ".join("%.1f,%.1f" % T(g[0][i]) for i in p) + '"/>' for p in g[1]))
                line(feature(g), c, 1.8)
                pc = sum(g[0], V())/len(g[0]); tx, ty = T(pc); short = n.split(" well")[0].split(" (")[0]
                svg.append(f'<text x="{tx:.0f}" y="{ty:.0f}" font-size="17" font-weight="bold" fill="{c}" stroke="white" stroke-width="4" paint-order="stroke" text-anchor="middle">{short}</text>')
            svg.append(f'</g><rect x="{ox}" y="{oy}" width="{CW}" height="{CH}" fill="none" stroke="#888"/>')
            svg.append(f'<text x="{ox+12}" y="{oy+24}" font-size="20" font-weight="bold">{TITLES[opt]}</text><text x="{ox+12}" y="{oy+46}" font-size="18">{sn}</text>')
            for i, t in enumerate(NOTE[opt, q]): svg.append(f'<text x="{ox+12}" y="{oy+CH-34+22*i}" font-size="18">{t}</text>')
    f = os.path.join(TMP, vn + ".svg"); open(f, "w").write("".join(svg) + "</svg>")
    subprocess.run(["rsvg-convert", f, "-o", os.path.join(OUT, f"wires_2flap_{vn}.png")], check=True)
# ---- solid views, gear down
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "OBJECT"
sh.show_object_outline = True; sh.show_cavity = True; sc.view_settings.view_transform = "Standard"
sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.color = (.45, .5, .58)
for o in list(bpy.data.objects):
    o.color = (.04, .04, .045, 1) if o.name.startswith(("main_", "nose_")) else (.1, .14, .14, 1) if o.name.startswith("fan_duct_bay") else (.36, .39, .43, 1)
    if o.name.startswith(("missile", "store")) or o.name in ("well_door1", "well_door_leg1", "well_door_small1"): o.hide_render = True
cam = bpy.data.objects.new("c2", bpy.data.cameras.new("c2")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 800, 700; sc.render.film_transparent = False
SHOTS = {"front": ((1.25, 4.5, -2.1), (1.25, -3.6, -1.05), 115), "quarter": ((5.6, 1.2, -3.4), (1.2, -3.55, -.9), 100)}
COL = {"#2456d6": (.03, .09, .5, 1), "#d62424": (.55, .03, .03, 1), "#17a02c": (.02, .35, .04, 1), "#8a6d1d": (.42, .3, .05, 1)}
files = {k: [] for k in SHOTS}
for opt in TITLES:
    made = []
    for n, (g, c, _) in flaps(opt, 0).items():
        me = bpy.data.meshes.new(n); me.from_pydata(g[0], [], g[1]); o = bpy.data.objects.new("tmp " + n, me); sc.collection.objects.link(o); o.color = COL[c]; made.append(o)
    for k, (pos, at, lens) in SHOTS.items():
        cam.location = pos; cam.rotation_euler = (V(at) - V(pos)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        sc.render.filepath = os.path.join(TMP, f"{k}_{opt}.png"); bpy.ops.render.render(write_still=True); files[k].append((TITLES[opt], sc.render.filepath))
    for o in made: bpy.data.objects.remove(o)
for k, fs in files.items():
    cmd = ["magick", "montage", "-pointsize", "24"]
    for t, f in fs: cmd += ["-label", t + ", gear down", f]
    subprocess.run(cmd + ["-tile", "3x1", "-geometry", "+6+6", os.path.join(OUT, f"wires_2flap_solid_{k}.png")], check=True)
print("DONE")
