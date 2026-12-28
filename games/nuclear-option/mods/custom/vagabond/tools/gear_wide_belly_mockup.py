# Mockup: a wider belly and the main leg's hinge moved out to its edge, so the small door can ride on the leg as part of the leg panel and
# no opening is left with the gear up. Reads a COPY of out/vagabond.blend and saves nothing.
#   blender -b <copy>.blend --python tools/gear_wide_belly_mockup.py
import bpy, bmesh, math, os, subprocess
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mockup"); TMP = bpy.app.tempdir
O = bpy.data.objects; V = Vector
MP, ME, RAM_A = V((.82, -3.6, -.78)), V((1.31, -3.6, -.99)), V((.70, -3.82, -.05)); RAM_B = MP.lerp(ME, .5) - V((0, .09, 0))
PARTS = ("leg", "bracket", "strut", "wheel", "link_up", "link_low", "ram_cyl", "ram_rod"); DROOP = .12
def step(q, a, b): u = max(0, min(1, (q - a)/(b - a))); return u*u*(3 - 2*u)
def about(p, a, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, a) @ Matrix.Translation(-p)
def geo(o, m=None): m = m or Matrix(); return ([m @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
def move(g, m): return ([m @ p for p in g[0]], g[1])
def join(*gs):
    v, f = [], []
    for gv, gf in gs: f += [[i + len(v) for i in p] for p in gf]; v += gv
    return v, f
def widen(p, d):                            # pushes the belly's lower side out by d: nothing at the bay doors, the wing root or the far ends
    if not d or p.z > -.38: return p.copy()
    ax = abs(p.x); g = min(step(p.y, -6.4, -4.3), 1 - step(p.y, -2.7, -.9)); w = d*g*step(ax, .66, .90)*step(-p.z, .38, .74)*(1 - step(ax, 1.3, 1.6))
    return V((p.x + math.copysign(w, p.x), p.y, p.z))
def wide(g, d): return ([widen(p, d) for p in g[0]], g[1])
def cut(o, boxes):
    bm = bmesh.new(); bm.from_mesh(o.data)
    for x0, x1, y0, y1 in boxes:
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bad = [f for f in bm.faces if any(x0 < f.calc_center_median().x < x1 and y0 < f.calc_center_median().y < y1 for x0, x1, y0, y1 in boxes)]
    bmesh.ops.delete(bm, geom=bad, context="FACES"); bm.verts.index_update()
    g = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return g
small, leg, big = O["well_door_small1"], O["well_door_leg1"], O["well_door1"]
SLOTS_A = [(.945, 1.12, -3.745, -3.515), (.975, 1.12, -3.415, -3.18), (1.085, 9, -9, 9)]     # the approved option A's openings, as drawn there
BASE = {p: geo(O[f"main_{p}1"], O[f"main_{p}1"].matrix_world) for p in PARTS}                # down and hanging
def gear(c, q):                             # c = (belly wider by, hinge out by, hinge up by)
    dx, dz = c[1], c[2]; off = V((dx, 0, dz)); mp = MP + off; ra, rb = RAM_A + V((dx, 0, 0)), RAM_B + off
    t = step(q, .2, .75); m = about(mp, "Y", -90*t); lift = DROOP*step(q, 0, .2); r = {}
    for p in PARTS:
        g = BASE[p]
        if p in ("strut", "wheel"): r[p] = move(g, m @ Matrix.Translation((dx, 0, lift)))    # the wheel stays at its height
        elif p == "bracket": r[p] = move(g, m @ Matrix.Translation((dx - dz + (.016 if dx else 0), 0, dz)))   # its feet stay behind the flap
        elif p == "link_low": r[p] = move(g, m @ Matrix.Translation((dx, 0, lift)))          # links only follow roughly
        elif p.startswith("ram"):
            u0 = (RAM_B - RAM_A).normalized(); b = m @ rb; R = u0.rotation_difference((b - ra).normalized()).to_matrix().to_4x4()
            a0, a1 = (RAM_A, ra) if p == "ram_cyl" else (RAM_B, b); r[p] = move(g, Matrix.Translation(a1) @ R @ Matrix.Translation(-a0))
        else: r[p] = move(g, m @ Matrix.Translation(off))
    return r, about(mp, "Y", 90*(1 - t))
e_ = sorted((v.co.copy() for v in big.data.vertices if abs(v.co.x - 2.29) < .012), key=lambda p: p.y)
HB = (e_[0] - V((0, 0, .006)), (e_[-1] - e_[0]).normalized())
def bigdoor(q): return move(geo(big), about(HB[0], HB[1], -95*step(q, 0, .2)*(1 - step(q, .77, 1))))
FLAP = join(geo(small), geo(leg))
SKIN, FLAPS = {}, {}                        # per option: the fixed body skin and the one flap, recut with ends square to the swing
YA, YB, XC, SEAM = -3.945, -2.915, 1.25, float(os.environ.get('SEAM', .005))   # SEAM: panel gap, m
def recut(c):
    if c in SKIN: return
    lip = c[3]; b0 = geo(O["body"], O["body"].matrix_world); bm = bmesh.new()
    def load(g, tag):
        vs = [bm.verts.new(p) for p in g[0]]
        for f in g[1]:
            try: bm.faces.new([vs[i] for i in f]).material_index = tag
            except ValueError: pass
    load(wide(b0, c[0]), 0); load(wide(FLAP, c[0]), 1)
    def inbox(p, m=.1): return .7 < abs(p.x) < 1.7 and YA - m < p.y < YB + m and p.z < -.3
    for s in (1, -1):
        for co, no in (((s*lip, 0, 0), (1, 0, 0)), ((s*(lip + SEAM), 0, 0), (1, 0, 0)), ((s*XC, 0, 0), (1, 0, 0)), *[((0, y, 0), (0, 1, 0)) for y in (YA, YA + SEAM, YB - SEAM, YB)]):
            fs = [f for f in bm.faces if f.calc_center_median().x*s > 0 and any(inbox(v.co) for v in f.verts)]
            es = {e for f in fs for e in f.edges}; vs = {v for f in fs for v in f.verts}
            bmesh.ops.bisect_plane(bm, geom=list(vs) + list(es) + fs, plane_co=co, plane_no=no, dist=1e-5)
    fixed, fl = [], []; bm.verts.index_update(); co = [v.co.copy() for v in bm.verts]
    for f in bm.faces:
        m = f.calc_center_median(); ids = [v.index for v in f.verts]; x = abs(m.x)
        near_ = lip < x < XC and YA < m.y < YB and -1.3 < m.z < -.34
        if f.material_index == 0 and not near_: fixed.append(ids)
        elif m.x > 0 and not (x < lip + SEAM or (x < XC and not YA + SEAM < m.y < YB - SEAM)): fl.append(ids)
        elif m.x > 0 and f.material_index == 1 and x < lip: fixed.append(ids)
    SKIN[c], FLAPS[c] = (co, fixed), (co, fl); bm.free()
    used = sorted({i for f in fl for i in f}); k = {i: n for n, i in enumerate(used)}; FLAPS[c] = ([co[i] for i in used], [[k[i] for i in f] for f in fl])
def flap(c, q): return move(FLAPS[c], gear(c, q)[1])
def tree(g): return BVHTree.FromPolygons(*g)
def near(g):                                # only faces round the well
    ks = [f for f in g[1] if any(.3 < g[0][i].x < 3.4 and -4.8 < g[0][i].y < -2.2 for i in f)]; return g[0], ks
WORLD = {n: near(geo(O[n], O[n].matrix_world)) for n in ("body", "wingR", "fan_duct_bay_well1", "fan_duct_bay_wellroof1", "fan_duct_bay_rear1")}
STORE = near(join(*[geo(o, o.matrix_world) for o in O if o.name.startswith(("store_inner1", "pylon_inner1"))]))
def pts(g, h=.02):
    v = g[0]
    for p in g[1]:
        for i in range(1, len(p) - 1):
            a, b, c = v[p[0]], v[p[i]], v[p[i+1]]; n = max(1, int(max((b-a).length, (c-a).length, (c-b).length)/h))
            for j in range(n + 1):
                for k in range(n + 1 - j): yield a + (b-a)*(j/n) + (c-a)*(k/n)
def check(c, N=40, full=False):             # what the flap and the leg touch over the swing: {(mover, fixed): [q first, q last]}
    recut(c); T = {n: tree(near(SKIN[c]) if n == "body" else g) for n, g in WORLD.items()}; T["stores"] = tree(STORE); hit = {}; low = 9
    for k in range(N + 1):
        q = k/N; r, pm = gear(c, q); r["FLAP"] = flap(c, q); T["big door"] = tree(bigdoor(q)); low = min(low, min(p.z for p in r["FLAP"][0]))
        for m, g in r.items():
            tm = tree(g)
            for n, t in T.items():
                if t.overlap(tm): h = hit.setdefault((m, n), [q, q]); h[1] = q
    out = {f"{a} x {b}": "%.2f-%.2f" % tuple(v) for (a, b), v in hit.items()}
    if full:
        d = {}
        for k in range(0, N + 1, 4):
            r, _ = gear(c, k/N); r["FLAP"] = flap(c, k/N); T["big door"] = tree(bigdoor(k/N))
            for m in ("FLAP", "leg", "wheel"):
                ps = list(pts(r[m], .04))
                for n, t in T.items(): d[m, n] = min(d.get((m, n), 9), min(t.find_nearest(p)[3] or 0 for p in ps))
        print("NEAR mm", c, {f"{a} x {b}": round(1000*v) for (a, b), v in d.items() if v < .06}, "flap lowest z %.2f" % low)
    return out
# (belly wider by, hinge out by, hinge up by, the flap's inner edge)
W, H = (.10, .10, -.04, .885), (0, .08, -.05, .885)
if os.environ.get("TRY"): CASES = eval(os.environ["TRY"])
else: CASES = [W, H]
for c in CASES: print("CHECK", c, check(c, 100) or "no contact at any of 101 steps", flush=True); (len(CASES) < 3) and check(c, 40, True)
import sys; sys.stdout.flush()
if os.environ.get("TRY"): os._exit(0)
FIXED_A = cut(small, SLOTS_A)
def flip(g): return ([V((-p.x, p.y, p.z)) for p in g[0]], [f[::-1] for f in g[1]])
def pieces(c, q):                           # name -> geometry, right side; c None = the approved plan on today's belly
    k = c or (0, 0, 0); r, pm = gear(k, q)
    r["BIG"] = bigdoor(q); r["FLAP"] = flap(c, q) if c else move(geo(leg), pm)
    if not c: r["FIXED"] = FIXED_A
    return r
# ---- gear up: rays from many sides over the well; a ray whose first hit is the well or the gear has found a hole
def holes(c):
    P = pieces(c, 1); shell = [SKIN[c] if c else geo(O["body"], O["body"].matrix_world), geo(O["wingR"], O["wingR"].matrix_world), geo(O["bay_door_rear1"], O["bay_door_rear1"].matrix_world), P["FLAP"], P["BIG"]] + ([] if c else [P["FIXED"]])
    ts = tree(join(*shell)); tin = tree(join(WORLD["fan_duct_bay_well1"], WORLD["fan_duct_bay_wellroof1"], *[P[p] for p in PARTS])); res = {}
    for name, d in (("below", (0, 0, 1)), ("outboard below 45", (-1, 0, 1)), ("outboard 20", (-1, 0, .36)), ("front below", (-.4, -1, .8)), ("rear below", (-.4, 1, .8))):
        d = V(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); n = 0; g = .005; at = {}; mid = V((1.2, -3.5, -.75))
        for i in range(-200, 201):
            for j in range(-200, 201):
                o = mid + (u*i + w*j)*g - d*2.5; a = tin.ray_cast(o, d)
                if a[0] and a[0].x < 2.3:
                    b = ts.ray_cast(o, d)
                    if not b[0] or b[3] > a[3] + .001: n += 1; k_ = (round(a[0].x, 1), round(a[0].y, 1)); at.setdefault(k_, []).append(round(1000*(b[3] - a[3])) if b[0] else 9999)
        res[name] = round(n*g*g*1e4, 1), [(k, len(v), 'skin behind by mm', sorted(v)[len(v)//2]) for k, v in sorted(at.items(), key=lambda t: -len(t[1]))[:3]]
    return res
for n, c in (("approved A", None), ("WIDE", W), ("HINGE ONLY", H)): print("HOLES cm2", n, holes(c), flush=True)
if os.environ.get('SEAM'): os._exit(0)
# ---- solid views
NAMES = [(None, "NOW: approved plan, today's belly"), (W, "1: BELLY 10 cm WIDER each side"), (H, "2: TODAY'S BELLY, hinge moved only")]
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "OBJECT"
sh.show_object_outline = True; sh.show_cavity = True; sc.view_settings.view_transform = "Standard"; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.color = (.45, .5, .58)
GREY = (.36, .39, .43, 1); STEEL = (.04, .04, .045, 1); ORIG = {}
for o in list(O):
    if o.type != "MESH": continue
    o.color = (STEEL if o.name.startswith("nose_") else (.02, .025, .025, 1) if o.name.startswith("fan_duct") else GREY)
    if o.name.startswith(("missile", "store", "main_", "well_door", "fan_duct_bay_well_seal_well_door_small", "fan_duct_bay_well_seal_well_door_leg")): o.hide_render = True
COL = {"BIG": (.03, .09, .5, 1), "FLAP": (.55, .03, .03, 1), "FIXED": (.42, .3, .05, 1)}
cam = bpy.data.objects.new("c2", bpy.data.cameras.new("c2")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = 820, 640
SHOTS = {"wide_1_front_down": (0, (0, 9, -1.5), (0, -3.6, -.95), 105, "FRONT, gear down"), "wide_2_below_up": (1, (0, -3.55, -12), (0, -3.5, 0), 100, "BELOW, gear up (nose at top)"),
         "wide_3_quarter_down": (0, (5.6, 1.2, -3.4), (1.2, -3.55, -.9), 95, "THREE-QUARTER, gear down"), "wide_4_quarter_up": (1, (5.6, 1.2, -3.4), (1.2, -3.55, -.9), 95, "THREE-QUARTER, gear up")}
files = {k: [] for k in SHOTS}
def add(n, g, c):
    me = bpy.data.meshes.new(n); me.from_pydata(g[0], [], g[1]); o = bpy.data.objects.new("tmp " + n, me); sc.collection.objects.link(o); o.color = c; return o
for c, title in NAMES:
    if c: O["body"].hide_render = True; body_ = add("body", SKIN[c], GREY)
    for k, (q, pos, at, lens, lab) in SHOTS.items():
        for o in O:
            if o.name.startswith("nose_"): o.hide_render = True
        made = [add(n, g if s > 0 else flip(g), COL.get(n, STEEL)) for n, g in pieces(c, q).items() for s in (1, -1)]
        cam.location = pos; d = V(at) - V(pos)
        cam.rotation_euler = (math.pi, 0, math.pi) if "below" in k else d.to_track_quat("-Z", "Y").to_euler()
        if "below" in k: cam.rotation_euler = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, -1))).to_euler()
        cam.data.lens = lens; f = os.path.join(TMP, f"{k}{len(files[k])}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files[k].append((title, f, lab))
        for o in made: bpy.data.objects.remove(o)
    if c: bpy.data.objects.remove(body_)
for k, fs in files.items():
    cmd = ["magick", "montage", "-font", "/usr/share/fonts/gsfonts/NimbusSans-Regular.otf", "-pointsize", "24"]
    for t, f, lab in fs: cmd += ["-label", f"{t}\n{lab}", f]
    subprocess.run(cmd + ["-tile", "3x1", "-geometry", "+6+6", os.path.join(OUT, k + ".png")], check=True)
# ---- wires: a slice through the leg, front view
def slice_(g, y=-3.6):
    v, r = g[0], []
    for f in g[1]:
        h = [v[a].lerp(v[b], (y - v[a].y)/(v[b].y - v[a].y)) for a, b in zip(f, f[1:] + f[:1]) if (v[a].y - y)*(v[b].y - y) < 0]
        r += list(zip(h[::2], h[1::2]))
    return r
def outline(g, deg=30):
    E = {}; v = g[0]; key = lambda p: tuple(round(x, 4) for x in p)
    for f in g[1]:
        n = (v[f[1]] - v[f[0]]).cross(v[f[2]] - v[f[0]])
        if n.length > 1e-12:
            for a, b in zip(f, f[1:] + f[:1]): E.setdefault(tuple(sorted((key(v[a]), key(v[b])))), []).append(n.normalized())
    return [(V(a), V(b)) for (a, b), n in E.items() if len(n) == 1 or n[0].angle(n[1], 0) > math.radians(deg)]
CW, CH, S = 820, 640, 345; svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{3*CW}" height="{3*CH+60}" font-family="DejaVu Sans"><rect width="100%" height="100%" fill="white"/><text x="16" y="40" font-size="28" font-weight="bold">Slice through the main leg, seen from the front (right side). Red: flap on the leg. Blue: big door. Grey dashes: today\'s belly</text>']
for i, (c, title) in enumerate(NAMES):
    for j, (q, lab) in enumerate(((0, "DOWN"), (.45, "MID-SWING"), (1, "UP"))):
        X = lambda p: (i*CW + 30 + (p.x - .3)*S, 60 + j*CH + 40 + (.12 - p.z)*S - (0 if j != 2 else 0))
        def line(es, col, w, extra=""): svg.append(f'<path fill="none" stroke="{col}" stroke-width="{w}" {extra} d="' + "".join("M%.1f %.1fL%.1f %.1f" % (*X(a), *X(b)) for a, b in es) + '"/>')
        svg.append(f'<clipPath id="k{i}{j}"><rect x="{i*CW}" y="{60+j*CH}" width="{CW}" height="{CH}"/></clipPath><g clip-path="url(#k{i}{j})">')
        P = pieces(c, q)
        for p in PARTS: line(outline(P[p]), "#777", .7)
        line(slice_(WORLD["body"]) + slice_(geo(small)) + slice_(geo(leg)), "#999", 2, 'stroke-dasharray="7 5"')
        line(slice_(near(SKIN[c]) if c else WORLD["body"]) + slice_(WORLD["wingR"]), "#111", 3); line(slice_(WORLD["fan_duct_bay_well1"]) + slice_(WORLD["fan_duct_bay_rear1"]), "#1a9", 1.5)
        line(slice_(P["FLAP"]), "#d62424", 5); line(slice_(P["BIG"]), "#2456d6", 5)
        if not c: line(slice_(P["FIXED"]), "#8a6d1d", 5)
        dx, dz = (c or (0, 0, 0))[1:3]; hx, hy = X(MP + V((dx, 0, dz))); svg.append(f'<circle cx="{hx}" cy="{hy}" r="7" fill="#111"/></g>')
        note = "hinge as today; holes for arm and brace" if not c else f"belly +{c[0]*100:.0f} cm, hinge {dx*100:.0f} cm out {-dz*100:.0f} cm down, wheel {dx*100:.0f} cm out"
        svg.append(f'<rect x="{i*CW}" y="{60+j*CH}" width="{CW}" height="{CH}" fill="none" stroke="#888"/><text x="{i*CW+14}" y="{60+j*CH+28}" font-size="22" font-weight="bold">{title}: {lab}</text><text x="{i*CW+14}" y="{60+j*CH+CH-14}" font-size="19">{note}</text>')
f = os.path.join(TMP, "w.svg"); open(f, "w").write("".join(svg) + "</svg>"); subprocess.run(["rsvg-convert", f, "-o", os.path.join(OUT, "wide_5_wires.png")], check=True)
print("DONE", flush=True)
