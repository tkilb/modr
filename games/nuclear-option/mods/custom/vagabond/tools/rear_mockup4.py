# Round 4 wires: four flat vent doors per engine with three inside surfaces (A heat tiles, B pressed ribs, C honeycomb). For the v80 model.
# Never saves the model. Builds on tools/rear_mockup3.py.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/rear_mockup4.py
# Writes out/mockup/rear_texture.svg and .png; prints how far flat doors leave the belly's curve, triangles and CLIP lines.
import os
_m3 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rear_mockup3.py")).read()
exec(_m3[:_m3.index("for title, fn, fixed in IDEAS: clip")])
COL.update(bronze=("#7a4a21", 1.6), warm=("#b07a3f", 1.6), blue=("#4f7da3", 1.6), rib=("#c2185b", 1.5), rim=("#444", 2.4))
VX, AFT_, FORE_, T = (.18, .3775, .575, .7725, .97), (-7.72, -7.95), (-6.70, -6.47), .014
end_y = lambda x, e: e[1] + (e[0] - e[1])*abs(x - VX[2])/(VX[4] - VX[2])

class Flat:                                                 # one flat door: the plane nearest the belly under its outline
    def __init__(self, k):
        self.x0, self.x1 = VX[k] + .0015, VX[k+1] - .0015; pts = []
        for i in range(5):
            x = self.x0 + (self.x1 - self.x0)*(.03 + .94*i/4); y0, y1 = end_y(x, AFT_) + .02, end_y(x, FORE_) - .02
            for j in range(13):
                h = under_.ray_cast(Vector((x, y0 + (y1 - y0)*j/12, -3)), Z)[0]
                if h: pts.append(h)
        A = [[1, p.x, p.y] for p in pts]; M = Matrix([[sum(a[r]*a[c] for a in A) for c in range(3)] for r in range(3)])
        self.k = M.inverted() @ Vector([sum(a[r]*p.z for a, p in zip(A, pts)) for r in range(3)])
        self.off = max(abs(self.z(p.x, p.y) - p.z) for p in pts); self.n = Vector((-self.k[1], -self.k[2], 1)).normalized()
        c = [(x, end_y(x, e) + g) for x, e, g in ((self.x0, AFT_, .002), (self.x1, AFT_, .002), (self.x1, FORE_, -.002), (self.x0, FORE_, -.002))]
        self.plate = loft([self.ring(c, 0), self.ring(c, T)], "rim", caps=True)
    def z(self, x, y): return self.k[0] + self.k[1]*x + self.k[2]*y
    def ring(self, pts, up): return [Vector((x, y, self.z(x, y))) + self.n*up for x, y in pts]
    def bounds(self, x, m): return end_y(x, AFT_) + m, end_y(x, FORE_) - m
    def raised(self, pts, high, kind, bevel=.004):          # a low block on the inner face with sloped sides
        c = [sum(q[i] for q in pts)/len(pts) for i in (0, 1)]; r = max(math.hypot(x - c[0], y - c[1]) for x, y in pts); s = 1 - bevel/r
        p = loft([self.ring(pts, T + .0003), self.ring([(c[0] + (x - c[0])*s, c[1] + (y - c[1])*s) for x, y in pts], T + high)], kind, caps=True); return p
DOORS = [Flat(k) for k in range(4)]
def tiles(d, k):                                            # A: big tiles with pointed ends; the doors nearest the middle of the blast are hottest
    a, b, m = d.x0 + .014, d.x1 - .014, (d.x0 + d.x1)/2; n, out = 6, []
    lo, hi = d.bounds(m, .018); cuts = [lo + (hi - lo)*i/n for i in range(n + 1)]
    def line(i, x):
        if i in (0, n): return d.bounds(x, .018)[i > 0]
        return cuts[i] + .035*(1 - 2*abs(x - m)/(b - a)) - .0175
    for i in range(n):
        lower = [(x, line(i, x) + (.0035 if i else 0)) for x in (a, m, b)]; upper = [(x, line(i + 1, x) - (.0035 if i < n-1 else 0)) for x in (b, m, a)]
        out.append(d.raised(lower + upper, .004, "blue" if k in (1, 2) and i in (2, 3) else "warm" if k in (1, 2) or i in (2, 3) else "bronze"))
    return out
def ribs(d, k):                                             # B: long pressed beads, two side by side, broken once along the door
    out, w = [], (d.x1 - d.x0); r = .017
    for f in (.30, .70):
        x = d.x0 + w*f; y0, y1 = d.bounds(x, .06); ym = (y0 + y1)/2
        for p, q in ((y0, ym - .03), (ym + .03, y1)):
            out.append(d.raised([(x, p), (x + r, p + r), (x + r, q - r), (x, q), (x - r, q - r), (x - r, p + r)], .004, "rib", .007))
    return out
def comb(d, k):                                             # C: whole hexagons only, so the border stays clean
    R_, out = .030, []; dx, dy = R_*math.sqrt(3), R_*1.5; j = 0; y = -8.0
    while y < -6.4:
        x = d.x0 + .014 + dx/2 + (dx/2 if j % 2 else 0)
        while x < d.x1:
            h = [(x + (R_ - .0025)*math.sin(math.pi*i/3), y + (R_ - .0025)*math.cos(math.pi*i/3)) for i in range(6)]
            if all(d.x0 + .010 < p < d.x1 - .010 and d.bounds(p, .012)[0] < q < d.bounds(p, .012)[1] for p, q in h): out.append(d.raised(h, .003, "rib", .003))
            x += dx
        y += dy; j += 1
    return out
HIGH, DEG, LAG = (False, False, True, True), (88, 88, 80, 70), (.05, .10, .05, 0)
MOVE = [swing(d.plate, hi, a) for d, hi, a in zip(DOORS, HIGH, DEG)]
def pose_(h, k): return MOVE[k](min(1, max(0, (h - LAG[k])/.9)))
def doors_(h, detail=None): return [p.at(pose_(h, k)) for k, d in enumerate(DOORS) for p in [d.plate] + (detail[k] if detail else [])]
SETS = [(t, [fn(d, k) for k, d in enumerate(DOORS)]) for t, fn in (("A: heat tiles", tiles), ("B: pressed ribs", ribs), ("C: honeycomb", comb))]
print("FLAT doors leave the belly's curve by at most " + ", ".join("%.0f mm" % (d.off*1000) for d in DOORS) + " (inner to outer)")
for t, s in SETS: print("TRIANGLES %-16s %d for the whole jet" % (t, 2*sum(len(f) - 2 for ps in s for p in ps for f in p.f)))
print("TOUCH flat doors %.1f degrees nose up" % touch([q for p in doors_(1) for q in p.v]))
clip("flat doors", lambda h: doors_(h), [])

def both_(ps): return ps + [mirror(p) for p in ps]
for k, d in enumerate(DOORS):                               # gentler ways to be flat-ish: straight across but following the belly along its length, or two flat halves
    worst = {}
    for parts in (1, 2, 40):
        dev = 0
        for i in range(parts):
            pts = []
            for u in range(5):
                x = d.x0 + (d.x1 - d.x0)*(.03 + .94*u/4); y0, y1 = end_y(x, AFT_) + .02, end_y(x, FORE_) - .02
                for j in range(7):
                    h = under_.ray_cast(Vector((x, y0 + (y1 - y0)*(i + j/6)/parts, -3)), Z)[0]
                    if h: pts.append((x - d.x0, j/6, h.z))
            A = [[1, q[0], q[1]] for q in pts]; M = Matrix([[sum(a[r]*a[c] for a in A) for c in range(3)] for r in range(3)]); c_ = M.inverted() @ Vector([sum(a[r]*q[2] for a, q in zip(A, pts)) for r in range(3)])
            dev = max(dev, max(abs(c_[0] + c_[1]*q[0] + c_[2]*q[1] - q[2]) for q in pts))
        worst[parts] = round(dev*1000)
    print("FLATNESS door", k + 1, "off the curve in mm: one plate", worst[1], " two flat halves", worst[2], " straight across only", worst[40])
svg = []; text(svg, 40, 56, "Vent door surfaces: flat doors, three inside patterns", 38, "bold")
text(svg, 40, 96, "The inside only shows with the doors open. Patterns stand 3 to 4 mm proud. In A the colours are the metals: dark bronze, lighter bronze, heat-blued steel nearest the blast.", 24)
hide = [p for p in SCENE if p is not BODY]
for i, (t, s) in enumerate(SETS):
    cx = 415 + i*833; text(svg, cx - 390, 160, t, 30, "bold")
    view(svg, doors_(0, s), (0, 0, 1), (1, 0, 0), (VX[2], -7.21, 0), 520, cx, 395, (400, 220))
    shape = SCENE + WALLS + doors_(1, s) + [mirror(p) for p in doors_(1, s) + WALLS]
    view(svg, shape, (.72, -.52, -.46), (0, 0, 1), (.30, -7.22, -1.10), 520, cx, 900, (400, 265))
for y, s in ((640, "inside faces of one engine's four doors, laid flat (nose to the left)"), (1190, "open in the hover, from behind and below")): text(svg, 25, y, s, 22)
text(svg, 25, 1250, "Outside, shut, from behind and below", 30, "bold")
for i, (label, ds) in enumerate((("now: two doors on the belly's curve", [inner, outer]), (f"four flat doors: up to {max(d.off for d in DOORS)*1000:.0f} mm off the curve, so the belly round them is eased to meet them", doors_(0)))):
    cx = 625 + i*1250; view(svg, SCENE + both_(ds), (.30, -.55, -.78), (0, 0, 1), (0, -7.4, -.85), 330, cx, 1530, (590, 235)); text(svg, cx - 580, 1795, label, 23)
save("rear_texture", svg, 2500, 1820)
