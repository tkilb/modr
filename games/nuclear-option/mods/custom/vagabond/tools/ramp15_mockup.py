# Before and after side wires: hinge housing, same length, belly rising at 15 degrees to the housing's underside. Never saves the model.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/ramp15_mockup.py
import bpy, bmesh, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADD, BEND, KEEL, SLOPE = 0, -6.6, -1.17, math.tan(math.radians(15))
TAIL = ("vfin", "boom", "hood", "keel", "wall_mid")        # moved aft as they are
def read(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if o.name.startswith(("body", "belly_aft", "bay_door_rear", "nacelle", "vent_door")):
        for i in range(50):                                # enough cross-sections to bend
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -4.6 - i*.09, 0), plane_no=(0, 1, 0))
    bm.verts.index_update()
    out = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return out
SKIP = ("fan_", "liner", "missile", "store", "liftFan")
before = {o.name: read(o) for o in bpy.context.scene.collection.all_objects if o.type == "MESH" and not o.name.startswith(SKIP)}
exit_y = max(p.y for n, (v, _) in before.items() if n.startswith("hood") for p in v)
aft = min(p.y for p in before["belly_aft"][0]); exit_z = min(p.z for p in before["belly_aft"][0] if p.y < aft + .02)
old_exit_z = exit_z
low = [p for p in before["keel1"][0]]; face = max(p.y for p in low)
exit_z = min(p.z for p in low if p.y > face - .02)          # the lower hinge block's underside
start = (aft - ADD) + (exit_z - KEEL)/SLOPE                 # where the 15 degree rise has to begin
def ramp(y): return KEEL + max(0.0, start - y)*SLOPE
def move(n, p):
    if n.startswith(TAIL): return p - Vector((0, ADD, 0))
    if not n.startswith(("body", "belly_aft", "bay_door_rear", "nacelle", "vent_door")) or p.y > -4.6: return p
    y = p.y if p.y > BEND else BEND + (p.y - BEND)*(BEND - (aft - ADD))/(BEND - aft)
    z = max(p.z, min(exit_z, ramp(y))) if p.z < -.3 and abs(p.x) < 1.05 else p.z
    if n.startswith(("belly_aft", "vent_door")) and p.y <= BEND + .01:      # the panel follows the new line, keeping its chamfer
        flat = KEEL + (old_exit_z - KEEL)*max(0.0, BEND - p.y)/(BEND - aft)
        z = ramp(y) + max(0.0, p.z - flat)
    return Vector((p.x, y, z))
after = {n: ([move(n, p) for p in v], f) for n, (v, f) in before.items()}
def box(x0, x1, y0, y1, z0, z1):
    v = [Vector((x, y, z)) for y in (y1, y0) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    return v, [[0, 1, 2, 3], [7, 6, 5, 4]] + [[i, i+4, (i+1) % 4 + 4, (i+1) % 4] for i in range(4)]
for s_ in ("1", "-1"):                                     # the hinge housing: a block behind each paddle, a side plate each side
    ends = {}
    for n in ("hood", "keel"):
        v = after[n + s_][0]; y = max(p.y for p in v); fr = [p for p in v if p.y > y - .02]
        x0, x1, z0, z1 = min(p.x for p in fr), max(p.x for p in fr), min(p.z for p in fr), max(p.z for p in fr)
        ends[n] = (y, x0, x1, z0, z1); after[f"hinge_{n}{s_}"] = box(x0, x1, y - .01, y + .22, z0, z1)
    y, x0, x1, _, zt = ends["hood"]; zb = ends["keel"][3]
    for k, (a, b) in enumerate(((x0 - .025, x0), (x1, x1 + .025))):
        after[f"hinge_cheek{k}{s_}"] = box(a, b, y - .2, y + .22, zb + .02, zt - .02)

stores = [p for o in bpy.context.scene.collection.all_objects if o.name.startswith("missile_rear") for p in [o.matrix_world @ v.co for v in o.data.vertices]]
clear = min(p.z - (ramp(p.y) + .025) for p in stores)
end = [p for p in after["belly_aft"][0]]; ya = min(p.y for p in end); za = min(p.z for p in end if p.y < ya + .02)
print(f"ANGLE built {math.degrees(math.atan2(za - KEEL, start - ya)):.0f}")
print(f"RAMP starts {start:.2f}, bay back end shallower by {ramp(-6.52) - KEEL:.2f}, rear stores clear the door by {clear:.2f}")

def lines(vs, polys, d):
    e = {}
    for f in polys:
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((tuple(round(c, 3) for c in vs[a]), tuple(round(c, 3) for c in vs[b])))); e.setdefault(k, []).append(n)
    for (a, b), ns in e.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(25) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield Vector(a), Vector(b)
def colour(n):
    return ("#2b8a3e" if n.startswith(("hood", "keel")) else "#0c8599" if n.startswith("vent_door") else "#1c4ed8" if n.startswith("bay_door")
            else "#d9480f" if n.startswith("wall_mid") else "#c2185b" if n == "belly_aft" else "#7048e8" if n.startswith("hinge") else "#666")
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1900" height="1220"><rect width="100%" height="100%" fill="white"/>']
for row, (title, shape) in enumerate((("BEFORE (side, nose right)", before), ("AFTER", after))):
    ty = 50 + row*540
    svg.append(f'<text x="30" y="{ty}" font-family="sans-serif" font-size="34">{title}</text>')
    for n, (vs, polys) in shape.items():
        if n.startswith(("wing", "gear", "wheel", "well", "canopy")) or "wheel" in n.lower() or "gear" in n.lower(): continue
        c = colour(n)
        for a, b in lines(vs, polys, Vector((1, 0, 0))):
            if max(a.y, b.y) > -2.5: continue
            (x1, y1), (x2, y2) = [(1860 - (-2.5 - p.y)*250, ty + 250 - p.z*250) for p in (a, b)]
            svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{1 if c == "#666" else 2.4}"/>')
os.makedirs(os.path.join(ROOT, "out", "mockup"), exist_ok=True)
open(os.path.join(ROOT, "out", "mockup", "ramp15.svg"), "w").write("".join(svg) + "</svg>")
