# Mockup only: three F-22 style outlines for the main gear doorway (side door + wing door, same hinges and leg as src/).
# Reads a COPY of out/vagabond.blend and saves no blend.
#   MODE=foot|render TMPD=/some/tmp blender -b <copy>.blend --python tools/gear_f22_cutout_mockup.py
import bpy, bmesh, math, os, sys, json
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mockup", "gear"); TMPD = os.environ["TMPD"]; MODE = os.environ.get("MODE", "render")
O = bpy.data.objects; X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
CY, HX, GROUND = -3.6, 2.335, -1.97
LOWER = [V((1.029, -4.01, -.865)), V((1.056, -3.19, -.856))]; UPPER = [V((1.187, -4.01, -.399)), V((1.217, -3.19, -.385))]   # build.log's creases
def about(p, ax, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-p)
def geo(o, m=Matrix()): return ([m @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
def join(*gs):
    v, f = [], []
    for gv, gf in gs: f += [[i + len(v) for i in p] for p in gf]; v += gv
    return v, f
def tree(g): return BVHTree.FromPolygons(g[0], g[1])
# ---- the uncut right-hand skin: today's body and wing, with today's openings patched from a height field seen along (-1, 0, 1)
def nocap(g): return g[0], [f for f in g[1] if not all(2.185 < abs(g[0][i].x) < 2.215 for i in f) or max(g[0][i].z for i in f) - min(g[0][i].z for i in f) < .05]
BODY, WING = nocap(geo(O["body"])), nocap(geo(O["wingR"])); DOORS = tree(join(geo(O["well_door_side1"]), geo(O["well_door1"])))
SH = tree(join(BODY, WING)); D = V((-1, 0, 1)).normalized(); H = .02
U0, U1, Y0, Y1 = -.30, 2.62, -4.5, -2.7; NU, NY = round((U1 - U0)/H), round((Y1 - Y0)/H)
def shell(u, y):
    o = V((u + 1.5, y, -1.5)); z = lambda t: (lambda h: h.z if h and h.z < -.15 else None)(t.ray_cast(o, D)[0])
    za, zb = z(SH), z(DOORS); return (za, True) if za is not None and (zb is None or za < zb + .006) else (zb, False)
F = [[shell(U0 + i*H, Y0 + j*H) for i in range(NU + 1)] for j in range(NY + 1)]; Zs = [[c[0] for c in r] for r in F]
def bad(j, i):                              # a ray that slipped through a door gap
    z = Zs[j][i]
    if z is None: return True
    n = sorted(k for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3)) if 0 <= i + a <= NU and 0 <= j + b <= NY for k in [Zs[j+b][i+a]] if k is not None)
    return len(n) > 1 and all(z - k > .03 for k in n[:len(n)//2 + 1]) and z - n[0] > .06
BAD = {(j, i) for j in range(NY + 1) for i in range(NU + 1) if bad(j, i)}
for j, i in BAD:
    best = None
    for dj, di in ((1, 0), (0, 1)):
        e = []
        for s in (1, -1):
            for k in range(1, 12):
                a, b = j + s*k*dj, i + s*k*di
                if not (0 <= a <= NY and 0 <= b <= NU): break
                if (a, b) not in BAD: e.append((k, Zs[a][b])); break
        if len(e) == 2 and (best is None or e[0][0] + e[1][0] < best[0]): best = (e[0][0] + e[1][0], (e[0][1]*e[1][0] + e[1][1]*e[0][0])/(e[0][0] + e[1][0]))
    F[j][i] = (best[1] if best else None, False)
def gp(j, i): z = F[j][i][0]; return None if z is None else V((U0 + i*H - z, Y0 + j*H, z))
ids, pv, pf = {}, [], []
for j in range(NY):
    for i in range(NU):
        c = [(j, i), (j, i+1), (j+1, i+1), (j+1, i)]
        if any(F[a][b][0] is None for a, b in c) or all(F[a][b][1] for a, b in c): continue
        for k in c:
            if k not in ids: ids[k] = len(pv); pv.append(gp(*k) + V((-.0004, 0, .0004)))
        pf.append([ids[k] for k in c])
SKIN = join(BODY, WING, (pv, pf)); ST = tree(SKIN)
# ---- unrolled coordinates: u = distance across the skin from the side door's hinge crease, a = forward of the leg
def zlow(x, y):
    h = ST.ray_cast(V((x, y, -3)), Z)[0]; return h.z if h else None
XS = [1.043 + .005*i for i in range(int((2.55 - 1.043)/.005))]; sec = [(x, zlow(x, CY)) for x in XS]; sec = [s for s in sec if s[1] is not None and s[1] < -.15]
ARC = [0.0]
for (a, b), (c, d) in zip(sec, sec[1:]): ARC.append(ARC[-1] + math.hypot(c - a, d - b))
def interp(t, xs, ys):
    for i in range(len(xs) - 1):
        if t <= xs[i+1] or i == len(xs) - 2: return ys[i] + (ys[i+1] - ys[i])*(t - xs[i])/(xs[i+1] - xs[i])
SX = [s[0] for s in sec]; xu = lambda u: interp(u, ARC, SX); ux = lambda x: interp(x, SX, ARC)
US, UH = ux(1.202), ux(HX)                                   # the seam (upper crease) and the wing door's hinge
# ---- what has to go through: where the wheel and leg's edges cross the uncut skin over the whole motion
MP = V((.84, -3.6, -.70))
def step(q, a, b): u = max(0, min(1, (q - a)/(b - a))); return u*u*(3 - 2*u)
def aim(old, new, a, b): return Matrix.Translation(b) @ old.rotation_difference(new).to_matrix().to_4x4() @ Matrix.Translation(-a)
ME = MP + X*.48 - Z*.36; MHUB = V((ME.x, -3.6, GROUND + .368)); LK0, LK1, LN = ME - Z*.11 + Y*.12, MHUB + Y*.085, Y
def knee(k1): u = (k1 - LK0).normalized(); n = (LN - u*LN.dot(u)).normalized(); return (LK0 + k1)/2 + n*math.sqrt(max(0, .30**2 - ((k1 - LK0).length/2)**2))
RAM_A, RAM_B = V((.71, -3.6, .02)), MP + V((.17, 0, .125))
def mech(q):
    t = step(q, .20, .75); m = about(MP, Y, -90*t); e = -Z*(.12*(1 - step(q, 0, .20))); slide = m @ Matrix.Translation(e); k1 = LK1 + e; kn = knee(k1); LE = knee(LK1); b = m @ RAM_B; u = (b - RAM_A).normalized(); U = (RAM_B - RAM_A).normalized()
    return dict(leg=m, strut=slide, wheel=slide, link_up=m @ aim(LE - LK0, kn - LK0, LK0, LK0), link_low=m @ aim(LE - LK1, kn - k1, LK1, k1), ram_cyl=aim(U, u, RAM_A, RAM_A), ram_rod=aim(U, u, RAM_B, b))
PARTS = {n: geo(O[f"main_{n}1"]) for n in mech(0)}
EDGES = {n: {tuple(sorted(e)) for f in g[1] for e in zip(f, f[1:] + f[:1])} for n, g in PARTS.items()}
foot = []
for k in range(0, 101, 2):
    M = mech(k/100)
    for n, g in PARTS.items():
        v = [M[n] @ p for p in g[0]]
        for a, b in EDGES[n]:
            d = v[b] - v[a]; L = d.length
            if L > 1e-5:
                h = ST.ray_cast(v[a], d/L, L)[0]
                if h and h.x > 1.035 and h.z < -.14: foot.append((ux(h.x), h.y - CY, n))
print("SURF seam u %.3f, wing hinge u %.3f, x at u=0 %.3f" % (US, UH, xu(0)))
if MODE == "foot":
    for i in range(int(UH/.1) + 1):
        for n_ in (("wheel",), ("leg", "strut", "link_up", "link_low", "ram_cyl", "ram_rod")):
            p = [a for u, a, n in foot if i*.1 <= u < i*.1 + .1 and n in n_]
            if p: print("FOOT u %.1f %s a %.3f .. %.3f" % (i*.1, n_[0], min(p), max(p)))
    sys.stdout.flush(); os._exit(0)
# ---- the outlines, in (u, a): one polygon for the side door (u 0 to the seam), one for the wing door (seam to its hinge)
S_, W_ = US, UH
VAR = {
 "A": ("closest to the F-22: chamfer, knee and jog step, different at each end",
       [(0,-.42), (.09,-.54), (.25,-.62), (S_,-.45), (S_,.45), (.34,.52), (.30,.60), (.10,.57), (0,.44)],
       [(S_,-.45), (.66,-.52), (.74,-.45), (1.30,-.45), (W_,-.22), (W_,.24), (1.42,.38), (1.36,.47), (.98,.47), (.86,.56), (.66,.56), (S_,.45)]),
 "B": ("middle: angled multi-point ends, no jog steps",
       [(0,-.44), (.20,-.60), (S_,-.45), (S_,.45), (.32,.56), (.08,.56), (0,.48)],
       [(S_,-.45), (.70,-.53), (1.28,-.45), (W_,-.24), (W_,.26), (1.40,.45), (.78,.53), (S_,.45)]),
 "C": ("restrained: mirrored ends, one shallow point each, clipped corners",
       [(0,-.50), (.12,-.59), (S_,-.43), (S_,.43), (.12,.59), (0,.50)],
       [(S_,-.43), (.86,-.49), (1.34,-.43), (W_,-.22), (W_,.22), (1.34,.43), (.86,.49), (S_,.43)])}
TODAY = [[(0,-.59), (S_,-.41), (S_,.41), (0,.59)], [(S_,-.41), (1.48,-.41), (W_,-.23), (W_,.23), (1.48,.41), (S_,.41)]]
def fine(P): return [(p[0] + (q[0]-p[0])*k/n, p[1] + (q[1]-p[1])*k/n) for p, q in zip(P, P[1:] + P[:1]) for n in [max(1, math.ceil(abs(q[0]-p[0])/.07))] for k in range(n)]
def plan(P): return [V((xu(u), CY + a)) for u, a in fine(P)]
def offset(P, d):                            # positive: outwards
    area = sum(p.x*q.y - q.x*p.y for p, q in zip(P, P[1:] + P[:1])); g = 1 if area > 0 else -1
    nm = [V(((q - p).y, -(q - p).x)).normalized()*g for p, q in zip(P, P[1:] + P[:1])]
    return [p + (a + b)*(d/max(.35, 1 + a.dot(b))) for p, a, b in zip(P, nm[-1:] + nm[:-1], nm)]
def inside(c, P):
    r = False
    for p, q in zip(P, P[1:] + P[:1]):
        if (p.y > c.y) != (q.y > c.y) and c.x < p.x + (c.y - p.y)*(q.x - p.x)/(q.y - p.y): r = not r
    return r
MATS = O["body"].data.materials
def skin_bm():
    bm = bmesh.new(); bm.from_mesh(O["body"].data); n = len(bm.faces); bm.from_mesh(O["wingR"].data); bm.faces.ensure_lookup_table()
    for f in bm.faces[n:]: f.material_index = 0
    cap = [f for f in bm.faces if all(2.185 < abs(v.co.x) < 2.215 for v in f.verts) and max(v.co.z for v in f.verts) - min(v.co.z for v in f.verts) > .05 and abs(f.calc_center_median().y - CY) < .9]
    bmesh.ops.delete(bm, geom=cap, context="FACES")
    vs = [bm.verts.new(p) for p in pv]
    for f in pf:
        g = bm.faces.new([vs[i] for i in f]); g.material_index = 0; g.smooth = True
    return bm
def cut(bm, P, keep_in):
    for p, q in zip(P, P[1:] + P[:1]):
        e = q - p; n = V((e.y, -e.x, 0)).normalized()
        lo, hi = V((min(p.x, q.x) - .03, min(p.y, q.y) - .03)), V((max(p.x, q.x) + .03, max(p.y, q.y) + .03))
        fs = [f for f in bm.faces if f.calc_center_median().z < -.14 and max(v.co.x for v in f.verts) > lo.x and min(v.co.x for v in f.verts) < hi.x and max(v.co.y for v in f.verts) > lo.y and min(v.co.y for v in f.verts) < hi.y]
        bmesh.ops.bisect_plane(bm, geom=list({x for f in fs for q_ in (f.verts, f.edges) for x in q_}) + fs, plane_co=V((p.x, p.y, 0)), plane_no=n, dist=1e-6)
    sel = [f for f in bm.faces for c in [f.calc_center_median()] if c.z < -.14 and c.x > 1.0 and inside(c, P)]
    if keep_in: s = set(sel); sel = [f for f in bm.faces if f not in s]
    bmesh.ops.delete(bm, geom=sel, context="FACES")
def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def thicken(o, up, t=.018):
    g = geo(o); n = len(g[0]); E = {}
    for f in g[1]:
        for a, b in zip(f, f[1:] + f[:1]): E[tuple(sorted((a, b)))] = None if tuple(sorted((a, b))) in E else (a, b)
    return g[0] + [p + up*t for p in g[0]], g[1] + [[i + n for i in f[::-1]] for f in g[1]] + [[b, a, a+n, b+n] for e in E.values() if e for a, b in [e]]
def mat(name, rgb):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1); return m
LINE, DOORM, INNER = mat("m_line", (.01, .01, .012)), mat("m_door", (.36, .42, .52)), mat("m_inner", (.55, .57, .5))
def line(name, P):
    pts = []
    for p, q in zip(P, P[1:] + P[:1]):
        for k in range(max(1, int((q - p).length/.008)) + 1):
            c = p.lerp(q, k/max(1, int((q - p).length/.008))); z = zlow(c.x, c.y)
            if z is not None: pts.append(V((c.x + .003, c.y, z - .004)))
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0055; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for s, p in zip(sp.points, pts): s.co = (*p, 1)
    sp.use_cyclic_u = True; cu.materials.append(LINE); o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); return o
ax = (LOWER[1] - LOWER[0]).normalized(); d_ = UPPER[0] - LOWER[0]; INN = V((-d_.z, 0, d_.x)).normalized(); AP = LOWER[0] - INN*.006
for m in bpy.data.materials:
    if m.use_nodes and not m.name.startswith("m_"):
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b: c = b.inputs["Base Color"].default_value; m.diffuse_color = (*[min(1, .9*x**.6) for x in c[:3]], 1)      # lifted, so edges read
for o in O:
    if o.name in ("body", "wingR") or o.name.startswith(("well_door_side", "well_door1", "well_door-1", "store", "pylon", "missile")) or (o.name.startswith("main_") and o.name.endswith("-1")) or o.type in ("LIGHT", "CAMERA"):
        o.hide_render = True
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.cavity_type, sh.show_shadows = "STUDIO", "MATERIAL", True, "BOTH", False
sc.render.resolution_x, sc.render.resolution_y = 1600, 1200; sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (.75, .78, .82)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
def shoot(name, tgt, frm, ortho=None, lens=60, up="Y"):
    cam.location = frm; z = (V(frm) - V(tgt)).normalized(); U = Y if up == "Y" else Z; x = U.cross(z).normalized(); y = z.cross(x)
    cam.rotation_euler = Matrix((x, y, z)).transposed().to_euler()
    cam.data.type = "ORTHO" if ortho else "PERSP"; cam.data.lens = lens
    if ortho: cam.data.ortho_scale = ortho
    sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
def set_mech(M):
    for n, m in M.items(): O[f"main_{n}1"].matrix_world = m
    O["main_ram_mount1"].matrix_world = Matrix()
def samples(g, h=.025):
    v = g[0]
    for p in g[1]:
        for i in range(1, len(p) - 1):
            a, b, c = v[p[0]], v[p[i]], v[p[i+1]]; n = max(1, int(max((b-a).length, (c-a).length, (c-b).length)/h))
            for j in range(n + 1):
                for k in range(n + 1 - j): yield a + (b-a)*(j/n) + (c-a)*(k/n)
def seg_d(p, a, b):
    d = b - a; t = max(0, min(1, (p - a).dot(d)/max(d.length_squared, 1e-12))); return (a + d*t - p).length
def drawing(k, title, side, wing):
    W, Hh = 1980, 1000; s = 560; o = []
    def path(pts, st): o.append(f'<path d="M' + " L".join("%.1f %.1f" % p for p in pts) + f' Z" {st}/>')
    def panel(x0, fx, umax, head, xlab):
        T = lambda u, a: (x0 + (fx(u) - fx(0))*s, 510 - a*s)
        for u, a, n in foot: o.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s" fill-opacity=".55"/>' % (*T(u, a), "#e8820c" if n == "wheel" else "#2a78c8"))
        for P in TODAY: path([T(*p) for p in fine(P)], 'fill="none" stroke="#999" stroke-width="1.6" stroke-dasharray="7 5"')
        for P in (side, wing):
            path([T(*p) for p in fine(P)], 'fill="none" stroke="#111" stroke-width="3"')
        for u, lab in ((0, "side door hinge"), (US, "seam (upper crease)"), (UH, "wing door hinge")):
            x = T(u, 0)[0]; o.append(f'<line x1="{x:.1f}" y1="130" x2="{x:.1f}" y2="890" stroke="#c33" stroke-width="1" stroke-dasharray="3 4"/><text x="{x:.1f}" y="{ 915 if u != US else 935}" font-size="17" text-anchor="middle">{lab}</text>')
        o.append(f'<text x="{x0}" y="100" font-size="22">{head}</text><text x="{x0}" y="965" font-size="17">{xlab}</text>')
    panel(90, xu, UH, "Top-down (true plan view)", "across = plan x, up = forward. The side door is steep, so it looks narrow here.")
    panel(1010, lambda u: u, UH, "Unrolled along the skin", "across = distance along the skin from the belly hinge, up = forward")
    o.append(f'<text x="30" y="40" font-size="28">Variant {k}: {title}</text><text x="30" y="68" font-size="18">black: new outline, grey dashed: today, orange: wheel sweep through the skin, blue: leg, links and ram. Outboard is right. Scale 10 cm = {s/10:.0f} px.</text>')
    svg = os.path.join(TMPD, f"f22cut_{k}.svg"); open(svg, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" font-family="sans-serif"><rect width="100%" height="100%" fill="white"/>' + "".join(o) + "</svg>")
    os.system(f'rsvg-convert "{svg}" -o "{os.path.join(OUT, f"gear_f22cut_{k}_plan.png".replace("gear_", ""))}" || magick "{svg}" "{os.path.join(OUT, f"f22cut_{k}_plan.png")}"')
for k, (title, side, wing) in VAR.items():
    made = []; PL = {"side": plan(side), "wing": plan(wing)}
    bm = skin_bm()
    for P in PL.values(): cut(bm, offset(P, .0015), False)
    fx = obj("fixed", bm, MATS); made.append(fx); doors = {}
    for n, P in PL.items():
        bm = skin_bm(); cut(bm, offset(P, -.0015), True); o = obj("skin_" + n, bm, list(MATS))
        g = thicken(o, INN if n == "side" else Z); bpy.data.objects.remove(o)
        me = bpy.data.meshes.new(n); me.from_pydata(g[0], [], g[1]); me.materials.append(DOORM); me.materials.append(INNER)
        d = bpy.data.objects.new("door_" + n, me); bpy.context.collection.objects.link(d)
        nf = len(O["body"].data.polygons)
        for i, p in enumerate(me.polygons): p.material_index = 0 if max(p.vertices) < len(g[0])//2 else 1
        doors[n] = d; made.append(d)
    lines = {n: line("line_" + n, P) for n, P in PL.items()}; made += list(lines.values())
    HPz = min(v.co.z for v in doors["wing"].data.vertices if v.co.x > HX - .02) - .004
    def door_m(q):
        side_, wing_ = 1 - step(q, .86, 1), step(q, 0, .20)*(1 - step(q, .76, .87))
        return {"side": about(AP, ax, 155*side_), "wing": about(V((HX, CY, HPz)), Y, -100*wing_)}
    # checks
    T_ = tree(geo(fx)); G = {n: geo(d) for n, d in doors.items()}; hit = {}; near = {}
    for i in range(101):
        q = i/100; M = mech(q); DM = door_m(q); dg = {n: ([DM[n] @ p for p in g[0]], g[1]) for n, g in G.items()}; dt = {n: tree(g) for n, g in dg.items()}
        mg = {n: ([M[n] @ p for p in g[0]], g[1]) for n, g in PARTS.items()}
        for n, g in mg.items():
            t = tree(g)
            for on, ot in (("skin", T_), ("side door", dt["side"]), ("wing door", dt["wing"])):
                if t.overlap(ot): hit.setdefault(f"{n} x {on}", [q, q])[1] = q
            if i % 2 == 0:
                for p in (g[0] if n != "wheel" else g[0][::2]):
                    r = T_.find_nearest(p, .08)
                    if r[0] and (n, "skin") and r[3] < near.get(n + "-skin", (9, 0))[0]: near[n + "-skin"] = (r[3], q)
        for a, b, A, B in (("side door", "wing door", dt["side"], dt["wing"]), ("side door", "skin", dt["side"], T_), ("wing door", "skin", dt["wing"], T_)):
            if 0 < q and A.overlap(B): h = hit.setdefault(f"{a} x {b}", [q, q, 0]); h[1] = q; h[2] += 1
    seam_u = lambda p, r: abs(p.x - US) < 1e-6 and abs(r.x - US) < 1e-6
    E = [(V(p), V(r)) for P in (side, wing) for p, r in zip(P, P[1:] + P[:1]) for p, r in [(V(p), V(r))] if not seam_u(p, r)]
    out = [(u, a) for u, a, n in foot if u > .02 and not (inside(V((u, a)), [V(p) for p in side]) or inside(V((u, a)), [V(p) for p in wing]))]
    marg = {m: min(seg_d(V((u, a)), *e) for u, a, n in foot if (n == "wheel") == (m == "wheel") and u > .08 for e in E) for m in ("wheel", "leg")}
    print("VAR", k, "outside", len(out), "margin mm", {m: round(v*1000) for m, v in marg.items()}, "nearest to skin mm", {n: (round(v*1000), q) for n, (v, q) in near.items() if v < .03})
    print("VAR", k, "hits", {n: tuple(h) for n, h in hit.items()} or "none", flush=True)
    drawing(k, title, side, wing)
    # renders
    set_mech(mech(1))
    for n, d in doors.items(): d.matrix_world = Matrix(); lines[n].matrix_world = Matrix()
    shoot(f"f22cut_{k}_shut", (1.55, CY, -.55), (1.55 + 2.2, CY, -.55 - 4), ortho=2.1)
    M = mech(0); e0 = Z*.12
    M["strut"] = M["wheel"] = Matrix(); M["link_up"] = M["link_low"] = Matrix(); set_mech(M)
    DM = door_m(0)
    for n, d in doors.items(): d.matrix_world = DM[n]; lines[n].matrix_world = DM[n]
    fl = line("fixed_line_side", PL["side"]); fl2 = line("fixed_line_wing", PL["wing"]); made += [fl, fl2]
    fl2.hide_render = True
    lines["wing"].matrix_world = Matrix()
    shoot(f"f22cut_{k}_down", (1.45, CY, -1.22), (5.0, CY + 2.6, -1.75), lens=58, up="Z")
    for o in made: bpy.data.objects.remove(o)
sys.stdout.flush(); os._exit(0)
