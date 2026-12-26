# Wires of the belly from below: the Ifrit's doors, ours now, and ours in the Ifrit's layout. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/bay_mockup.py
#   magick out/mockup/bays.svg out/mockup/bays.png
import bpy, math, os, pickle, re
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The Ifrit's end shapes, read off its doors, on our half width. An end is (centre, middle of each half, outer corner)
H = .63
def end(c, m, o): return [(-H, o), (-H/2, m), (0, c), (H/2, m), (H, o)]
def bay(aft, fore): return aft + fore[::-1]
FAN = bay(end(1.53, 1.66, 1.49), end(2.94, 3.08, 2.87))
FRONT = bay([(-H, -2.09), (0, -2.37), (H, -2.09)], end(1.50, 1.63, 1.46))   # one point aft, 28 cm (Ifrit 48: stores would catch)
REAR = bay(end(-6.09, -6.28, -6.04), end(-2.41, -2.27, -2.45))                # a point on each door half
SIDE = [(-2.0, -.31), (.80, -.31), (1.15, -.52), (.80, -.73), (-2.0, -.73), (-2.15, -.52)]   # (y, z), places unchanged
def inside(x, y, pts):
    n = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > y) != (by > y) and x < ax + (bx-ax)*(y-ay)/(by-ay): n = not n
    return n
objs = [o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"]
def verts(o): return [o.matrix_world @ v.co for v in o.data.vertices]
for tag, pts in (("front", FRONT), ("rear", REAR)):         # stores that would reach past the new doors' outline
    for o in objs:
        if o.name.startswith("missile_" + tag):
            out = [p for p in verts(o) if not inside(p.x, p.y, pts)]
            print("STORE", o.name, "outside the doors:", len(out))
def edges(vs, faces, deg=25):
    e = {}
    for f in faces:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            k = tuple(sorted((tuple(round(q, 3) for q in vs[a]), tuple(round(q, 3) for q in vs[b])))); e.setdefault(k, []).append(n)
    return [(Vector(a), Vector(b)) for (a, b), ns in e.items() if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(deg)]
def of(names): return [s for o in objs if o.name.startswith(names) for s in edges(verts(o), [list(p.vertices) for p in o.data.polygons])]
ifrit = [p for p in pickle.load(open(os.path.join(ROOT, "stock", "multirole1.pkl"), "rb")) if re.search("weaponDoor|sideBayDoor|gearDoor_F", p["name"])]
ifrit = [s for p in ifrit for s in edges([Vector(v) for v in p["v"]], p["f"], 40)]
S, PW, PH = 105, 1400, 480
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{3*PH + 260}"><rect width="100%" height="100%" fill="white"/>']
def to(x, y, row): return (PW/2 - (y + 1.2)*S, row*PH + 270 + x*S)          # seen from below, nose left
def line(a, b, c, w=1.5): svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{w}"/>')
def draw(segs, row, c, w=1.5):
    for p, q in segs:
        if abs(p.x) < 2.0 and abs(q.x) < 2.0 and -7.2 < p.y < 5.2 and -7.2 < q.y < 5.2: line(to(p.x, p.y, row), to(q.x, q.y, row), c, w)
def loop(pts, row, c, w=3):
    for a, b in zip(pts, pts[1:] + pts[:1]): line(to(*a, row), to(*b, row), c, w)
def label(row, t): svg.append(f'<text x="30" y="{row*PH + 40}" font-family="sans-serif" font-size="28">{t}</text>')
label(0, "Ifrit, the game's own doors (from below, nose left)")
draw(ifrit, 0, "#222", 1.4)
label(1, "Vagabond now")
draw(of("missile_"), 1, "#cfcfcf", .6); draw(of(("bay_door", "fan_door_L", "fan_door_R", "well_door_nose")), 1, "#222", 1.8)
label(2, "Proposed: Ifrit layout, side bays unchanged (grey: stores and lift fan)")
draw(of("missile_"), 2, "#cfcfcf", .6); draw(of(("bay_door_side", "well_door_nose")), 2, "#222", 1.8)
loop([(.625*math.cos(a/24*math.pi), 2.31 + .625*math.sin(a/24*math.pi)) for a in range(48)], 2, "#999", 1)
for pts in (FAN, FRONT, REAR):
    loop(pts, 2, "#c2185b")
    ys = sorted(y for x, y in pts if x == 0)
    line(to(0, ys[0], 2), to(0, ys[-1], 2), "#c2185b", 2)
label(3, "Proposed side bay ends, from the side (nose left); position unchanged")
def sv(y, z): return (PW/2 - (y + 1.2)*S, 3*PH + 140 - (z + .52)*S*1.6)
for pts, c in ((SIDE, "#c2185b"), ([(-2.15, -.52), (1.15, -.52)], "#c2185b")):
    for a, b in zip(pts, pts[1:] + pts[:1]): line(sv(*a), sv(*b), c, 2.5)
for p, q in of("missile_side1"): line(sv(p.y, p.z), sv(q.y, q.z), "#cfcfcf", .6)
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "bays.svg"), "w").write("".join(svg) + "</svg>")
