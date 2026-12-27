# Shared helpers for the wire mockups: loose parts, hidden-line drawing from any direction, slices and labelled sheets.
# Used by tools/gear_layout_mockup.py and tools/belly_mockup.py inside Blender. Reads the open .blend and never saves it.
import bpy, bmesh, math, os, re, subprocess
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "mockup")
OBJ = {o.name: o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"}
X, Y, Z, GROUND = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), -1.97

class Part:
    def __init__(self, v, f, col="#8a8f98", wide=1.0, sharp=35, hide=None):   # hide(a, b): edges that are not drawn
        self.v, self.f, self.col, self.wide, self.sharp, self.hide = [Vector(p) for p in v], [list(q) for q in f], col, wide, sharp, hide
    def at(self, m): return Part([m @ p for p in self.v], self.f, self.col, self.wide, self.sharp)
    def edges(self):
        e = {}
        for f in self.f:
            n = Vector()
            for i in range(1, len(f) - 1): n += (self.v[f[i]] - self.v[f[0]]).cross(self.v[f[i+1]] - self.v[f[0]])
            if n.length < 1e-12: continue
            n.normalize()
            for a, b in zip(f, f[1:] + f[:1]): e.setdefault((min(a, b), max(a, b)), []).append(n)
        return e
def style(p, col, wide=1.0): return Part(p.v, p.f, col, wide, p.sharp, p.hide)
def mirror(p): return p.at(Matrix.Scale(-1, 4, X))
def both(ps): return list(ps) + [mirror(p) for p in ps]
def part(n, col="#8a8f98", wide=1.0, shut=False):           # shut: the mesh as built, before the pose that opens it
    o = OBJ[n]; m = Matrix() if shut else o.matrix_world
    return Part([m @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons], col, wide)
def tree(ps):
    v, f = [], []
    for p in ps: f += [[i + len(v) for i in q] for q in p.f]; v += p.v
    return BVHTree.FromPolygons(v, f)
def about(p, axis, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(p))
def ring(c, ax, r, n=24):
    u = ax.orthogonal().normalized(); v = ax.cross(u).normalized()
    return [c + (u*math.cos(i*math.tau/n) + v*math.sin(i*math.tau/n))*r for i in range(n)]
def loft(rings, col, wide=1.4, caps=True, sharp=30):
    n = len(rings[0]); f = [(i*n + j, i*n + (j+1) % n, (i+1)*n + (j+1) % n, (i+1)*n + j) for i in range(len(rings) - 1) for j in range(n)]
    if caps: f += [tuple(range(n)), tuple(range((len(rings) - 1)*n, len(rings)*n))]
    return Part([p for r in rings for p in r], f, col, wide, sharp)
def tube(a, b, r, col, wide=1.4, r2=None, n=12): d = (b - a).normalized(); return loft([ring(a, d, r, n), ring(b, d, r2 or r, n)], col, wide)

class View:                                                 # orthographic; eye: from the subject towards the viewer
    def __init__(self, sheet, eye, up, mid, at, k, box=None):
        self.s, self.e = sheet, Vector(eye).normalized(); self.r = Vector(up).cross(self.e).normalized(); self.u = self.e.cross(self.r)
        self.m, self.at, self.k, self.box = Vector(mid), at, k, box
    def px(self, p): d = p - self.m; return self.at[0] + d.dot(self.r)*self.k, self.at[1] - d.dot(self.u)*self.k
    def inside(self, q): return not self.box or self.box[0] <= q[0] <= self.box[2] and self.box[1] <= q[1] <= self.box[3]
    def seg(self, a, b, col, wide, t=None, dash="", step=.05):
        n = max(1, int((b - a).length/step)) if t or self.box else 1; run = None; pts = [a.lerp(b, i/n) for i in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            m = (p + q)/2; ok = self.inside(self.px(m)) and (t is None or t.ray_cast(m + self.e*.012, self.e)[0] is None)
            if ok: run = (run[0], q) if run else (p, q)
            elif run:
                if (run[1] - run[0]).length > .03: self.s.line(self.px(run[0]), self.px(run[1]), col, wide, dash)   # shorter bits are specks
                run = None
        if run and (n == 1 or (run[1] - run[0]).length > .03 or (b - a).length < .05 and not t): self.s.line(self.px(run[0]), self.px(run[1]), col, wide, dash)
    def draw(self, ps, solid=None, dash=""):                  # solid: what hides lines; None draws straight through
        t = tree(solid) if solid else None
        for p in ps:
            for (a, b), ns in p.edges().items():
                if p.hide and p.hide(p.v[a], p.v[b]): continue
                if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(p.sharp) or (ns[0].dot(self.e) > 0) != (ns[1].dot(self.e) > 0):
                    self.seg(p.v[a], p.v[b], p.col, p.wide, t, dash)
    def poly(self, pts, col, wide, t=None, dash="", closed=False):
        for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])): self.seg(a, b, col, wide, t, dash)
def cut_lines(ps, co, no):                                  # where a plane crosses the parts
    no, co, out = Vector(no), Vector(co), []
    for p in ps:
        d = [(v - co).dot(no) for v in p.v]
        for f in p.f:
            for i in range(1, len(f) - 1):
                t = (f[0], f[i], f[i+1]); h = [p.v[a].lerp(p.v[b], d[a]/(d[a] - d[b])) for a, b in zip(t, t[1:] + t[:1]) if (d[a] > 0) != (d[b] > 0)]
                if len(h) == 2 and (h[0] - h[1]).length > 1e-5: out.append((h[0], h[1]))
    return out
class Sheet:
    def __init__(self, w, h, title, sub=""):
        self.w, self.h, self.b = w, h, [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="white"/>']
        self.text(40, 62, title, size=42, bold=True); self.text(40, 104, sub, "#444", 25)
    def line(self, a, b, col, wide=1.0, dash=""):
        self.b.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{wide}" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + '/>')
    def text(self, x, y, s, col="#111", size=24, bold=False, anchor="start"):
        s = s.replace("&", "&amp;").replace("<", "&lt;")
        self.b.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="sans-serif" font-size="{size}" text-anchor="{anchor}" fill="{col}"' + (' font-weight="bold"' if bold else "") + f'>{s}</text>')
    def note(self, at, to, s, col="#111", size=24, anchor="start"):          # a label with a leader line to a point
        self.line((at[0] + (0 if to[0] < at[0] or anchor != 'start' else 60), at[1] + (8 if to[1] > at[1] else -size)), to, col, 1.3); self.b.append(f'<circle cx="{to[0]:.1f}" cy="{to[1]:.1f}" r="4" fill="{col}"/>'); self.text(at[0], at[1], s, col, size, anchor=anchor)
    def dim(self, a, b, s, col="#111", size=24, dy=-10):
        self.line(a, b, col, 1.6)
        for p, q in ((a, b), (b, a)):
            t = math.atan2(q[1] - p[1], q[0] - p[0])
            for g in (.4, -.4): self.line(p, (p[0] + 14*math.cos(t + g), p[1] + 14*math.sin(t + g)), col, 1.6)
        self.text((a[0] + b[0])/2, (a[1] + b[1])/2 + dy, s, col, size, anchor="middle")
    def save(self, name):
        os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, name)
        open(p + ".svg", "w").write("".join(self.b) + "</svg>"); subprocess.run(["magick", "-density", "96", p + ".svg", p + ".png"], check=True); print("SHEET", p + ".png")
