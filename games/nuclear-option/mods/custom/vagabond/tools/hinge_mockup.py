# Before and after wires of a hinge housing that carries the KR-67 paddles. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/hinge_mockup.py
import bpy, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(o): return ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
SKIP = ("fan_", "liner", "missile", "store", "liftFan")
before = {o.name: read(o) for o in bpy.context.scene.collection.all_objects if o.type == "MESH" and not o.name.startswith(SKIP)}
def box(x0, x1, y0, y1, a, b):                   # a, b: (z low, z high) at the front y1 and back y0
    v = [Vector((x, y, z)) for y, (lo, hi) in ((y1, a), (y0, b)) for x, z in ((x0, lo), (x1, lo), (x1, hi), (x0, hi))]
    return v, [[0, 1, 2, 3], [7, 6, 5, 4]] + [[i, i+4, (i+1) % 4 + 4, (i+1) % 4] for i in range(4)]
after = dict(before)
for s in ("1", "-1"):
    faces = {}
    for n in ("hood", "keel"):
        v = before[n + s][0]; y = max(p.y for p in v); front = [p for p in v if p.y > y - .02]
        x0, x1 = min(p.x for p in front), max(p.x for p in front); z = (min(p.z for p in front), max(p.z for p in front))
        faces[n] = (y, x0, x1, z)
        after[f"hinge_{n}{s}"] = box(x0, x1, y - .01, y + .22, z, z)          # the paddle's own section, run into the body
    y, x0, x1, zu = faces["hood"]; zl = faces["keel"][3]
    for k, (a, b) in enumerate(((x0 - .025, x0), (x1, x1 + .025))):           # cheeks tying top and bottom together
        after[f"hinge_cheek{k}{s}"] = box(a, b, y - .2, y + .22, (zl[0], zu[1]), (zl[1] - .02, zu[0] + .02))
    print("GAP body to paddle", s, round(y - max(p.y for p in before["hood" + s][0]), 3), "front face z", [round(c, 2) for c in zu], [round(c, 2) for c in zl])
def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(25) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
def colour(n): return "#2b8a3e" if n.startswith(("hood", "keel")) else "#c2185b" if n.startswith("hinge") else "#d9480f" if n.startswith("wall_mid") else "#999"
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1300"><rect width="100%" height="100%" fill="white"/>']
def seg(a, b, c): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{1 if c == "#999" else 2.4}"/>')
mid = Vector((0, -8.3, -.3))
eye = Vector((.62, -.68, .38)).normalized(); right = Vector((0, 0, 1)).cross(eye).normalized(); up = eye.cross(right)
for col, (title, shape) in enumerate((("BEFORE", before), ("AFTER", after))):
    cx = 450 + col*900
    svg.append(f'<text x="{cx-80}" y="50" font-family="sans-serif" font-size="36">{title}</text>')
    for n, (vs, polys) in shape.items():
        if not n.startswith(("hood", "keel", "hinge", "body", "belly_aft", "wall_mid", "boom")): continue
        for a, b in lines(vs, polys, eye):
            if max(a.y, b.y) < -7.3: seg(*[(cx + 390*(p - mid).dot(right), 400 - 390*(p - mid).dot(up)) for p in (a, b)], colour(n))
        for a, b in lines(vs, polys, Vector((1, 0, 0))):
            if max(a.y, b.y) < -7.3: seg(*[(cx + 500*(p.y - mid.y), 1000 - 500*(p.z - mid.z)) for p in (a, b)], colour(n))
    svg.append(f'<text x="{cx-400}" y="100" font-family="sans-serif" font-size="24">from behind and above</text><text x="{cx-400}" y="760" font-family="sans-serif" font-size="24">side (nose right)</text>')
svg.append('<line x1="900" y1="20" x2="900" y2="1280" stroke="#000" stroke-width="2"/>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "hinge.svg"), "w").write("".join(svg) + "</svg>")
