# Line drawings of V fin fairing options against the last build. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/fairing_mockup.py
# then: magick out/mockup/fairing_X.svg out/mockup/fairing_X.png
import bpy, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "mockup")              # build.sh only clears out/*.png
FIN, SEAT_U = math.radians(41), -.26                   # as in src/build.py
def seat(h): return (1.38 + SEAT_U*math.cos(FIN) - h*math.sin(FIN), .12 + SEAT_U*math.sin(FIN) + h*math.cos(FIN))

# station: y, inner x, outer x, bottom z, seat half width, outer lip z (None: just under the seat)
NOW = [(-4.2, .99, 1.29, -.18, .12), (-6.0, .99, 1.34, -.28, .12), (-7.3, .97, 1.34, -.50, .12), (-8.0, 1.0, 1.32, -.36, .12),
       (-8.68, 1.14, 1.22, -.19, .035)]
OPTIONS = {
    "0": ("current", NOW),
    "A": ("slim blade: one straight keel line, fine point",
          [(-4.2, .99, 1.29, -.32, .12), (-6.0, .99, 1.30, -.30, .12), (-7.6, 1.02, 1.28, -.25, .11), (-8.68, 1.17, 1.20, -.16, .02)]),
    "B": ("short stub: ends past the nozzles, fin root overhangs",
          [(-4.2, .99, 1.29, -.22, .12), (-6.0, .99, 1.34, -.34, .12), (-7.2, .99, 1.33, -.34, .12), (-7.85, 1.08, 1.28, -.19, .09)]),
    "C": ("waisted pivot pod: pinched waist, swelling round the pivot",
          [(-4.2, .99, 1.29, -.24, .12), (-5.8, .99, 1.24, -.20, .09), (-6.6, .97, 1.38, -.40, .12), (-7.3, .97, 1.38, -.40, .12),
           (-8.1, 1.06, 1.26, -.21, .08), (-8.68, 1.15, 1.20, -.15, .025)]),
    "D": ("flat shelf: thin and wide, carries the wing edge aft",
          [(-4.2, .99, 1.62, -.20, .12, -.13), (-6.0, .99, 1.66, -.22, .12, -.14), (-7.3, .99, 1.56, -.23, .12, -.16),
           (-8.68, 1.10, 1.28, -.18, .05, None), (-9.0, 1.16, 1.20, -.13, .015, None)]),
    "E": ("faceted wedge: deep at the front, flat rising underside",
          [(-4.2, .99, 1.29, -.50, .12), (-6.0, .99, 1.34, -.50, .12), (-6.05, .99, 1.34, -.50, .12), (-8.35, 1.08, 1.26, -.20, .08),
           (-8.68, 1.15, 1.21, -.15, .03)]),
}

def ring(k):
    y, a, b, u, w = k[:5]; lip = k[5] if len(k) > 5 else None
    (xi, zi), (xo, zo) = seat(w), seat(-w); c = max(0.0, b-a)*.28
    top = lip if lip is not None else zo - .04
    u = min(u, top - .02); mid = min(u + .07, top - .01)
    return [Vector((x, y, z)) for x, z in [(a, zi-.05), (xi, zi), (xo, zo), (b, top), (b, mid), (b-c, u), (a+c*.5, u), (a, min(u+.05, zi-.06))]]

def fairing(keys, s):
    v = [Vector((s*p.x, p.y, p.z)) for k in keys for p in ring(k)]; n = 8
    f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(keys)-1) for j in range(n)]
    f += [tuple(range(n)), tuple(range(len(v)-n, len(v)))]
    return v, f

scene = bpy.context.scene
rest = []
for o in scene.collection.objects:
    if o.type != "MESH" or o.hide_render or o.name.startswith(("boom", "missile", "store", "fan_duct", "liner")): continue
    M = o.matrix_world
    rest.append(([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]))

def features(verts, faces):
    edges = {}
    for f in faces:
        p = [verts[i] for i in f]
        n = sum((p[i].cross(p[(i+1) % len(p)]) for i in range(len(p))), Vector())
        n.normalize()
        for a, b in zip(f, f[1:] + f[:1]): edges.setdefault((min(a, b), max(a, b)), []).append(n)
    return edges

def visible(verts, edges, d, bvh):
    for (a, b), ns in edges.items():
        if not (len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(18) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0)): continue
        p, q = verts[a], verts[b]
        steps = max(1, int((q-p).length / .025))
        for i in range(steps):
            u, v = p.lerp(q, i/steps), p.lerp(q, (i+1)/steps)
            m = (u+v)/2
            if bvh.ray_cast(m + d*.012, d)[0] is None: yield u, v

# name, direction to the viewer, window centre (y, z), width, height (m), pixels per metre, place on the sheet
VIEWS = [("as in your screenshot", Vector((1, -.38, -.04)), (-6.9, -.15), 5.6, 1.7, 200, (0, 60)),
         ("side", Vector((1, 0, 0)), (-6.9, -.15), 5.6, 1.7, 200, (1120, 60)),
         ("top", Vector((0, 0, 1)), (-6.9, 1.25), 5.6, 1.7, 200, (0, 450)),
         ("from below, rear quarter", Vector((.6, -.55, -.6)), (-6.9, -.3), 5.6, 2.2, 200, (1120, 450))]

def draw(key):
    title, keys = OPTIONS[key]
    parts = rest + [fairing(keys, 1), fairing(keys, -1)]
    V, F = [], []
    for v, f in parts:
        F += [tuple(i + len(V) for i in p) for p in f]; V += v
    bvh = BVHTree.FromPolygons(V, F)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="2240" height="900"><rect width="100%" height="100%" fill="white"/>',
           f'<text x="30" y="40" font-family="sans-serif" font-size="30">{key if key != "0" else "now"}: {title}</text>']
    for name, d, (cy, cz), w, h, k, (ox, oy) in VIEWS:
        d = d.normalized()
        if abs(d.z) > .99: right, up = Vector((0, 1, 0)), Vector((-1, 0, 0))
        else:
            right = Vector((0, 0, 1)).cross(d).normalized(); up = d.cross(right)
        centre = Vector((1.25, cy, cz)) if abs(d.z) < .99 else Vector((cz, cy, 0))
        W, H = w*k, h*k
        clip = f"c{int(ox)}_{int(oy)}"
        svg.append(f'<clipPath id="{clip}"><rect x="{ox}" y="{oy}" width="{W}" height="{H}"/></clipPath><g clip-path="url(#{clip})">')
        px = lambda p: (ox + W/2 + (p-centre).dot(right)*k, oy + H/2 - (p-centre).dot(up)*k)
        for i, (v, f) in enumerate(parts):
            new = i >= len(rest)
            for a, b in visible(v, features(v, f), d, bvh):
                (x1, y1), (x2, y2) = px(a), px(b)
                svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{"#d9480f" if new else "#555"}" stroke-width="{2.4 if new else 1.1}" stroke-linecap="round"/>')
        svg.append(f'</g><text x="{ox+30}" y="{oy+24}" font-family="sans-serif" font-size="22" fill="#666">{name}</text>')
    open(os.path.join(OUT, f"fairing_{key}.svg"), "w").write("".join(svg) + "</svg>")

os.makedirs(OUT, exist_ok=True)
for key in OPTIONS: draw(key)
