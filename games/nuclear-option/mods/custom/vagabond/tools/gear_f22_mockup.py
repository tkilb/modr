# Wires of an F-22 style main gear: legs splayed from the fuselage side, swinging out and back into the wing root
# with the wheels flat. The legs are schematic. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_f22_mockup.py
import bpy, math, os, re, itertools
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R, WIDE, STRUT = 0.34, 0.21, 0.07                  # the Vagrant's wheel; strut radius
GROUND, COM_Y, WHEEL_Y, TRACK = -1.97, -2.3, -3.5, 2.19

objs = [o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"]
skip = r"gear|wheel|^missile|^store|^pylon|^fan_|^liner|^liftFan"
frame = {o.name: ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
         for o in objs if not re.search(skip, o.name) or re.search(r"well_door", o.name)}
tris = []
for o in objs:
    if re.search(skip, o.name) and not re.search(r"well_door", o.name): continue
    o.data.calc_loop_triangles()
    for t in o.data.loop_triangles:
        c = [o.matrix_world @ o.data.vertices[i].co for i in t.vertices]
        if max(p.x for p in c) > .8 and min(p.y for p in c) < -1 and max(p.y for p in c) > -7: tris.append(c)

def heights(x, y):
    out = []
    for a, b, c in tris:
        d = (b.y-c.y)*(a.x-c.x) + (c.x-b.x)*(a.y-c.y)
        if abs(d) < 1e-12: continue
        u = ((b.y-c.y)*(x-c.x) + (c.x-b.x)*(y-c.y)) / d; w = ((c.y-a.y)*(x-c.x) + (a.x-c.x)*(y-c.y)) / d
        if u >= 0 and w >= 0 and u+w <= 1: out.append(u*a.z + w*b.z + (1-u-w)*c.z)
    return out

def ring(centre, axis, radius, n=24):
    u = axis.orthogonal().normalized(); v = axis.cross(u).normalized()
    return [centre + (u*math.cos(i*math.tau/n) + v*math.sin(i*math.tau/n))*radius for i in range(n)]

def poke(points):
    worst = 0
    for p in points:
        h = heights(p.x, p.y)
        worst = max(worst, 9 if not h else max(p.z - max(h), min(h) - p.z))
    return worst

best = None
down = Vector((TRACK, WHEEL_Y, GROUND + R))
for px, pz, fx, ahead in itertools.product((1.0, 1.15, 1.3), (-.25, -.15, -.05), (2.15, 2.25, 2.35), (-1, 1)):
    pivot = Vector((px, WHEEL_Y, pz))
    y = heights(fx, WHEEL_Y + ahead*1.2)
    if not y: continue
    fz = (max(y) + min(y)) / 2
    rest = (down - pivot).length_squared - (fx-px)**2 - (fz-pz)**2
    if rest < 0: continue
    folded = Vector((fx, WHEEL_Y + ahead*math.sqrt(rest), fz))
    pts = [q + Vector((0, 0, s*WIDE/2)) for s in (-1, 1) for q in ring(folded, Vector((0, 0, 1)), R, 16)]
    pts += [pivot.lerp(folded, t/8) + Vector((0, 0, s*STRUT)) for t in range(2, 9) for s in (-1, 1)]
    score = (round(poke(pts), 2), ahead)
    if best is None or score < best[0]: best = (score, pivot, folded)
(score, ahead), pivot, folded = best
print("MOCKUP pivot", [round(c, 2) for c in pivot], "folded wheel", [round(c, 2) for c in folded], "leg", round((down-pivot).length, 2),
      "pokes out", score, "m, swings", "forward" if ahead > 0 else "back")

def gear(side, up):
    m = lambda v: Vector((v.x*side, v.y, v.z))
    end = folded if up else down
    axle = Vector((0, 0, 1)) if up else Vector((1, 0, 0))
    out = []
    for off in (-WIDE/2, WIDE/2):
        for rad in (R, R*.5):
            c = ring(end + axle*off, axle, rad); out += [(m(a), m(b)) for a, b in zip(c, c[1:] + c[:1])]
    a, b = ring(end - axle*WIDE/2, axle, R, 8), ring(end + axle*WIDE/2, axle, R, 8)
    out += [(m(p), m(q)) for p, q in zip(a, b)]
    hub = end - axle*(WIDE/2 + .03)
    along = (hub - pivot).normalized(); c0, c1 = ring(pivot, along, STRUT, 8), ring(hub, along, STRUT, 8)
    out += [(m(p), m(q)) for p, q in zip(c0, c1)]
    brace = pivot + Vector((0, .55 if not up else .3, 0))
    out += [(m(brace), m(pivot.lerp(hub, .55))), (m(pivot), m(brace)), (m(hub), m(end))]
    return out

# nose gear: moved back to just ahead of the fan, retracting forward into the well it already has
NOSE_NOW, NOSE_NEW = 4.6, 3.5
nose = [([o.matrix_world @ v.co for v in o.data.vertices], [list(q.vertices) for q in o.data.polygons])
        for o in objs if re.search(r"(gear|wheel)_F", o.name)]
top_z = max(v.z for vs, _ in nose for v in vs)
def nose_gear(y, up=False):
    pivot_n = Vector((0, y, top_z))
    m = Matrix.Translation(pivot_n) @ Matrix.Rotation(math.radians(90 if up else 0), 4, "X") @ Matrix.Translation(-pivot_n)
    return [([m @ (v + Vector((0, y - NOSE_NOW, 0))) for v in vs], f) for vs, f in nose]
def draw_nose(view, px, shape, col, wide=1.4):
    d = {"top": Vector((0, 0, 1)), "side": Vector((1, 0, 0)), "front": Vector((0, 1, 0))}[view]
    for vs, polys in shape:
        for a, b in lines(vs, polys, d): line(px(a), px(b), col, wide)

def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]): e.setdefault((min(a, b), max(a, b)), []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0):
            yield vs[a], vs[b]

K, W, H = 95, 1800, 3650
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="white"/>']
def line(a, b, col, wide=1.0, dash=""):
    svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{wide}" stroke-dasharray="{dash}"/>')
def text(x, y, s, col="#000", size=28):
    svg.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="sans-serif" font-size="{size}" fill="{col}">{s}</text>')
def draw(view, px, only=None):
    d = {"top": Vector((0, 0, 1)), "side": Vector((1, 0, 0)), "front": Vector((0, 1, 0))}[view]
    for n, (vs, polys) in frame.items():
        door = re.search(r"bay_door", n)
        for a, b in lines(vs, polys, d): line(px(a), px(b), "#f08c00" if door else "#aaa", 1.0 if door else .6)
def legs(px, up, col, wide):
    for s in (1, -1):
        for a, b in gear(s, up): line(px(a), px(b), col, wide)

DOWN, UP = "#c2185b", "#1c7ed6"
front = lambda v: (900 + v.x*K*1.35, 360 - v.z*K*1.35)
text(30, 50, "FRONT"); text(180, 50, "gear down", DOWN); text(360, 50, "folded", UP); text(500, 50, "doors", "#f08c00")
draw("front", front); draw_nose("front", front, nose_gear(NOSE_NEW), DOWN); legs(front, False, DOWN, 2.0); legs(front, True, UP, 1.6)
line((0, 360 - GROUND*K*1.35), (W, 360 - GROUND*K*1.35), "#000", 1.5, "10 8")
side = lambda v: (W - 80 - (8.2 - v.y)*K, 900 - v.z*K)
text(30, 700, "SIDE (nose right)"); draw("side", side); legs(side, False, DOWN, 2.0)
draw_nose("side", side, nose_gear(NOSE_NOW), "#1a7f37"); draw_nose("side", side, nose_gear(NOSE_NEW), DOWN); draw_nose("side", side, nose_gear(NOSE_NEW, True), UP)
text(600, 700, "nose gear now", "#1a7f37")
line((0, 900 - GROUND*K), (W, 900 - GROUND*K), "#000", 1.5, "10 8")
for y0, up, title in ((1850, False, "TOP, gear down"), (3050, True, "TOP, folded")):
    top = lambda v: (W - 80 - (8.2 - v.y)*K, y0 - v.x*K)
    text(30, y0 - 580, title); draw("top", top); legs(top, up, UP if up else DOWN, 2.0)
    draw_nose("top", top, nose_gear(NOSE_NEW, up), UP if up else DOWN)
    cx, cy = top(Vector((0, COM_Y, 0)))
    svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="none" stroke="#000" stroke-width="3"/>'); text(cx + 16, cy - 10, "weight")
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "gear_f22.svg"), "w").write("".join(svg) + "</svg>")
