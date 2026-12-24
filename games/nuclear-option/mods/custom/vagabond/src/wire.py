# quick top and side line drawing (WIRE=1 ./build.sh): gear down, gear folded, bay doors, lift fan
def _lines(o, view):
    d = Vector((0, 0, 1)) if view == "top" else Vector((1, 0, 0))
    vs = [o.matrix_world @ v.co for v in o.data.vertices]; edges = {}
    for p in o.data.polygons:
        f = list(p.vertices); n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.length > 1e-12: n.normalize()
        for a, b in zip(f, f[1:] + f[:1]): edges.setdefault((min(a, b), max(a, b)), []).append(n)
    for (a, b), ns in edges.items():
        if len(ns) != 2 or ns[0].angle(ns[1], 0) > math.radians(35) or (ns[0].dot(d) > 0) != (ns[1].dot(d) > 0): yield vs[a], vs[b]
K, W = 80, 1600
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="1500"><rect width="100%" height="100%" fill="white"/>']
def _draw(o, view, col, wide):
    px = lambda v: (W - 60 - (8.2 - v.y)*K, 520 - v.x*K if view == "top" else 1230 - v.z*K)
    for a, b in _lines(o, view):
        (x1, y1), (x2, y2) = px(a), px(b)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{wide}"/>')
pose(0); bpy.context.view_layer.update()
for view in ("top", "side"):
    for o in scene.collection.objects:
        if o.type != "MESH" or o.name.startswith(("fan_duct_bay", "fan_duct_throat", "liner")): continue
        if o.name in GEAR: _draw(o, view, "#1a7f37", 1.2)
        elif o.name.startswith(("missile", "store")): _draw(o, view, "#1c7ed6", 0.8)
        elif o.name.startswith("bay_door"): _draw(o, view, "#d9480f", 1.4)
        elif o.name.startswith("well_door"): _draw(o, view, "#0c8599", 1.4)
        elif o.name.startswith(("fan_", "liftFan")): _draw(o, view, "#7048e8", 1.0)
        else: _draw(o, view, "#777", 0.8)
pose(0, 0, 1); bpy.context.view_layer.update()
for view in ("top", "side"):
    for n in GEAR: _draw(core[n], view, "#c2185b", 1.2)
svg.append(f'<line x1="0" x2="{W}" y1="{1230 - GROUND*K}" y2="{1230 - GROUND*K}" stroke="#000" stroke-dasharray="10 8"/>')
for x, y, t, col in [(30, 40, "TOP (nose right)", "#000"), (30, 960, "SIDE", "#000"), (520, 40, "gear down", "#1a7f37"),
                     (760, 40, "gear folded", "#c2185b"), (1000, 40, "weapon bay doors", "#d9480f"), (1240, 40, "lift fan", "#7048e8"), (1360, 40, "missiles", "#1c7ed6"), (1480, 40, "wheel doors", "#0c8599")]:
    svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="24" fill="{col}">{t}</text>')
open(os.path.join(ROOT, "out", "wire.svg"), "w").write("".join(svg) + "</svg>")
