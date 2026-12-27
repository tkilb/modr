# Wires of the main gear moved forward and out, against where it is now. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_mockup.py
import bpy, math, os, re
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW_Y, MORE_OUT = -3.5, 0.33                     # main wheel station, and how much further out than now
GROUND, COM_Y, FOLD, DROP = -1.97, -2.3, 96, 0.2   # src/gear.py; COM_Y is where it belongs, near the wing's quarter chord; the game still has -0.59

objs = [o for o in bpy.context.scene.collection.all_objects if o.type == "MESH"]
gear = {o.name: ([v.co.copy() for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
        for o in objs if re.search(r"(gear|wheel)", o.name, re.I) and not re.search(r"door|well|seal|light", o.name, re.I)}
frame = {o.name: ([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
         for o in objs if o.name not in gear and not o.name.startswith(("missile", "store", "pylon", "fan_", "liner", "liftFan"))}

def mid(vs, i): return (min(v[i] for v in vs) + max(v[i] for v in vs)) / 2
def side(name): return "L" if re.search(r"_L(_|\d|$)", name) else "R" if re.search(r"_R(_|\d|$)", name) else "F"
wheel = {s: next(v for n, (v, _) in gear.items() if re.search(rf"wheel_{s}(\.\d+)?$", n)) for s in "LRF"}
now_y, nose_y = mid(wheel["L"], 1), mid(wheel["F"], 1)

def moved(dy, out):
    return {n: ([v + Vector((math.copysign(out, mid(wheel[side(n)], 0)), dy, 0)) if side(n) != "F" else v for v in vs], f)
            for n, (vs, f) in gear.items()}

def folded(shape):
    def turn(p, axis, deg): return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p)
    out = {}
    for s, twist in (("L", 90), ("R", -90)):
        legs = [n for n in shape if side(n) == s]
        strut = shape[next(n for n in legs if re.search(r"sprung1|R_sprung", n) and "unsprung" not in n)][0]
        top = max(v.z for v in strut); high = [v for v in strut if v.z > top - .12]
        mount = sum(high, Vector()) / len(high)
        low = shape[next(n for n in legs if "unsprung" in n)][0]
        leg = Matrix.Translation((0, 0, -DROP)) @ turn(mount, "X", FOLD)
        for n in legs:
            m = leg @ turn(Vector((mid(low, 0), mid(low, 1), 0)), "Z", twist) if re.search(r"wheel|unsprung", n) else leg
            out[n] = ([m @ v for v in shape[n][0]], shape[n][1])
    return out

def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]): e.setdefault((min(a, b), max(a, b)), []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0):
            yield vs[a], vs[b]

K, W, H = 75, 1800, 2550
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="white"/>']
def line(a, b, col, wide=1.0, dash=""):
    svg.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{wide}" stroke-dasharray="{dash}"/>')
def text(x, y, s, col="#000", size=26):
    svg.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="sans-serif" font-size="{size}" fill="{col}">{s}</text>')
def draw(shapes, view, px, col, wide):
    d = {"top": Vector((0, 0, 1)), "side": Vector((1, 0, 0)), "front": Vector((0, 1, 0))}[view]
    for vs, polys in shapes.values():
        for a, b in lines(vs, polys, d): line(px(a), px(b), col, wide)
def airframe(view, px):
    for n, shape in frame.items():
        door = re.search(r"bay_door|well_door", n)
        draw({n: shape}, view, px, "#f08c00" if door else "#b0b0b0", 1.0 if door else .6)

NOW, NEW = "#1a7f37", "#c2185b"
new = moved(NEW_Y - now_y, MORE_OUT)
top = lambda v: (W - 150 - (8.0 - v.y)*K*1.25, 560 - v.x*K*1.25)
text(30, 50, "TOP, gear down (nose right)"); text(520, 50, "now", NOW); text(620, 50, "suggested", NEW); text(820, 50, "doors", "#f08c00")
airframe("top", top); draw(gear, "top", top, NOW, 1.2); draw(new, "top", top, NEW, 1.6)
for shape, col in ((gear, NOW), (new, NEW)):           # the wheels' triangle, against the centre of mass
    pts = [Vector((mid(shape[n][0], 0), mid(shape[n][0], 1), 0)) for s in "FLR" for n in shape if re.search(rf"wheel_{s}(\.\d+)?$", n)]
    for a, b in zip(pts, pts[1:] + pts[:1]): line(top(a), top(b), col, 1.6, "10 7")
cx, cy = top(Vector((0, COM_Y, 0)))
ox, oy = top(Vector((0, -0.59, 0)))
svg.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="11" fill="none" stroke="#999" stroke-width="3"/>'); text(ox + 16, oy + 30, "in game now", "#777")
svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="none" stroke="#000" stroke-width="3"/>'); text(cx + 16, cy - 12, "weight, where it belongs")

low = lambda v: (W - 150 - (8.0 - v.y)*K*1.25, 1600 - v.z*K*1.25)
text(30, 1240, "SIDE, gear down (dashed line is the ground)")
airframe("side", low); draw(gear, "side", low, NOW, 1.2); draw(new, "side", low, NEW, 1.6)
line((0, 1600 - GROUND*K*1.25), (W, 1600 - GROUND*K*1.25), "#000", 1.5, "10 8")

fold = lambda v: (W - 150 - (8.0 - v.y)*K*1.25, 2250 - v.x*K*1.25)
text(30, 1890, "TOP, main gear folded, suggested position")
for n, shape in frame.items():
    if re.search(r"bay_door|well_door|wing", n): draw({n: shape}, "top", fold, "#f08c00" if "door" in n else "#b0b0b0", 1.0)
draw(folded(new), "top", fold, NEW, 1.6); draw(folded(gear), "top", fold, NOW, .8)
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "gear.svg"), "w").write("".join(svg) + "</svg>")
print("MOCKUP mains now y", round(now_y, 2), "x", round(abs(mid(wheel["L"], 0)), 2), "-> y", NEW_Y, "x", round(abs(mid(wheel["L"], 0)) + MORE_OUT, 2), "nose y", round(nose_y, 2))
