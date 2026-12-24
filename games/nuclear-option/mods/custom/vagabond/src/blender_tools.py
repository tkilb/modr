def mat(name, rgb, metal=0.3, rough=0.4, emit=0.0, mottle=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    if mottle:  # subtle roughness/colour variation so paint is not flat
        tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 1.3; no.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = rough - mottle; mr.inputs["To Max"].default_value = rough + mottle
        nt.links.new(no.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m

def make_materials():
    global SKIN, TRIM, GLASS, DARK, LINE, METAL, GLOW
    SKIN  = mat("skin",  (0.10, 0.115, 0.135), 0.65, 0.36, mottle=0.09)
    TRIM  = mat("trim",  (0.035, 0.04, 0.05), 0.65, 0.33, mottle=0.06)
    GLASS = mat("glass", (0.50, 0.30, 0.07), 1.0, 0.04)
    DARK  = mat("dark",  (0.004, 0.004, 0.006), 0.2, 0.8)
    LINE  = mat("line",  (0.008, 0.009, 0.012), 0.3, 0.6)
    METAL = mat("metal", (0.20, 0.16, 0.13), 1.0, 0.28, mottle=0.1)
    GLOW  = mat("glow",  (0.02, 0.6, 0.9), 0.0, 0.5, 4.0)
def tree(o, M=None):
    return BVHTree.FromPolygons([(M @ v.co) if M else v.co.copy() for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
def grid(name, rings, m, caps=(True, True), sharp=38):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = []
    for i in range(len(rings)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            f.append((a, b, b+n, a+n))
    if caps[0]: f.append(tuple(range(n)))
    if caps[1]: f.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return mesh(name, v, f, m, sharp)

def spline(keys, steps=12):
    """Catmull-Rom through key tuples, so hulls curve instead of kinking."""
    k = [keys[0]] + keys + [keys[-1]]; out = []
    for i in range(1, len(k)-2):
        for s in range(steps):
            t = s/steps
            out.append(tuple(0.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3)
                             for a, b, c, d in zip(k[i-1], k[i], k[i+1], k[i+2])))
    out.append(keys[-1]); return out

def foil(t):   # thickness along the chord, 0 at both edges
    return max(0.0, 2.6*math.sqrt(max(t, 0))*(1-t))

def surface(name, stations, thick, m, place, chord=28):
    """Airfoil surface from stations (span, leading y, trailing y, thickness scale)."""
    rings = []
    for u, le, te, k in stations:
        ts = [(1-math.cos(math.pi*i/chord))/2 for i in range(chord+1)]
        ring = [place(u, le+(te-le)*t, thick*k*foil(t)/2) for t in ts]
        ring += [place(u, le+(te-le)*t, -thick*k*foil(t)/2) for t in ts[-2:0:-1]]
        rings.append(ring)
    return grid(name, rings, m)

def decal(pts, m, r=0.008, below=False):
    for s in (1, -1):
        runs, run = [], []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            steps = max(2, int(math.hypot(x1-x0, y1-y0)/0.04))
            for i in range(steps+1):
                x, y = x0+(x1-x0)*i/steps, y0+(y1-y0)*i/steps
                o, d = Vector((s*x, y, -9 if below else 9)), Vector((0, 0, 1 if below else -1))
                hits = [h for h in (t.ray_cast(o, d) for t in trees) if h[0]]
                if hits:
                    h = min(hits, key=lambda h: h[3]); run.append(h[0] + h[1]*r*0.4*(1 if h[1].dot(d) < 0 else -1))
                elif run: runs.append(run); run = []
        runs.append(run)
        for k, run in enumerate(runs):
            if len(run) < 2: continue
            cu = bpy.data.curves.new("l", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
            sp = cu.splines.new("POLY"); sp.points.add(len(run)-1)
            for p, co in zip(sp.points, run): p.co = (*co, 1)
            cu.materials.append(m); o = bpy.data.objects.new("l", cu); scene.collection.objects.link(o)

def chine_light(ys):
    """Follow the widest point of the nose on each side."""
    for s in (1, -1):
        pts = []
        for y in ys:
            best = None
            for z in [i/50 for i in range(-55, 30)]:
                for t in trees:
                    h = t.ray_cast(Vector((s*8, y, z)), Vector((-s, 0, 0)))[0]
                    if h and abs(h.x) < 1.6 and (best is None or abs(h.x) > abs(best.x)): best = h
            if best: pts.append(best + Vector((s*0.008, 0, 0)))
        if len(pts) > 1:
            cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.014
            sp = cu.splines.new("POLY"); sp.points.add(len(pts)-1)
            for p, c in zip(sp.points, pts): p.co = (*c, 1)
            cu.materials.append(GLOW); o = bpy.data.objects.new("c", cu); bpy.context.scene.collection.objects.link(o)
