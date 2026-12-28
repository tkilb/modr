# The main gear (legs, wheels, rams, doors) against the airframe, stores and each other over the whole retraction.
_mine = [d for d, *_ in main_doors]; _own = {d.name for d in _mine}; _main_hits, _near = {}, {}
_fixed = [(o.name, tree(o, o.matrix_world.copy())) for o in scene.collection.objects if o.type == "MESH" and o.name not in GEAR and o.name not in _own]
def _hit(a, b, q): _main_hits.setdefault((a, b), []).append(round(100*q, 1))
# parts of one leg that are joined, so they touch by design
JOINED = {frozenset(p) for p in (("leg", "strut"), ("strut", "wheel"), ("leg", "link_up"), ("strut", "link_low"), ("link_up", "link_low"),
                                 ("ram_cyl", "ram_rod"), ("ram_rod", "leg"), ("ram_cyl", "ram_mount"))}
def _verts(o): m = o.matrix_world; return [m @ o.data.vertices[i].co for i in {i for p in o.data.polygons for i in p.vertices}]      # the body has thousands of loose points
def _gap(a, ta, b, tb): return 0.0 if ta.overlap(tb) else min(min(tb.find_nearest(v)[3] for v in _verts(a)), min(ta.find_nearest(v)[3] for v in _verts(b)))
for k in range(201):
    q = k/200; main_doors_pose(q); main_legs_pose(q); bpy.context.view_layer.update(); ts = {d.name: tree(d, d.matrix_world.copy()) for d in _mine}
    for a, t in ts.items():
        for b, u in _fixed:
            if t.overlap(u): _hit(a, b, q)
    for s in (1, -1):
        leg = {p: tree(core[f"main_{p}{s}"], core[f"main_{p}{s}"].matrix_world.copy()) for p in MAIN_PARTS}
        for p, t in leg.items():
            for b, u in list(ts.items()) + _fixed:
                if t.overlap(u): _hit(f"main_{p}{s}", b, q)
        for i, a in enumerate(MAIN_PARTS):
            for b in MAIN_PARTS[i+1:]:
                if frozenset((a, b)) not in JOINED and leg[a].overlap(leg[b]): _hit(f"main_{a}{s}", f"main_{b}{s}", q)
        g = [f"well_door{x}{s}" for x in ("", "_side")]
        for i, a in enumerate(g):
            for b in g[i+1:]:
                if ts[a].overlap(ts[b]): _hit(a, b, q)
    if k % 10 == 0 or 12 < k < 17:                           # (the wing door's edge passes the post at 7 %) nearest approach, right side, corner points against faces
        for a in ("main_wheel1", "main_leg1", "main_strut1", "main_ram_cyl1", "well_door_side1"):
            o = bpy.data.objects[a]; ta = tree(o, o.matrix_world.copy())
            for b in [n for n in ("body", wings[0].name, "well_door1", "well_door_side1") if n != a]:
                p = bpy.data.objects[b]; m_ = _gap(o, ta, p, tree(p, p.matrix_world.copy())); _near[a, b] = min(_near.get((a, b), (9, 0)), (m_, q))
for n, t in _fixed:                                          # the wells against what is around them
    if n.startswith("fan_duct_bay_well") and "nose" not in n and "seal" not in n:
        for b, u in _fixed:
            if not b.startswith(("fan_duct_bay_well", "body", "wing", "well_door")) and t.overlap(u): _hit(n, b, 0)
for k in range(24):                                          # weapon bay doors opening past the lowered gear
    pose(0, k/23, 0); bpy.context.view_layer.update()
    for a in _mine + [core[n] for n in MAIN["L"] + MAIN["R"]]:
        for d, *_ in bay_doors:
            if tree(a, a.matrix_world.copy()).overlap(tree(d, d.matrix_world.copy())): _hit(a.name, d.name, k/23)
pose(0); bpy.context.view_layer.update()
for (a, b), v in _main_hits.items(): print("CLIP", a, "vs", b, "at % ", v[0], "to", v[-1], f"({len(v)} steps)"); hits[a, b] = v
print("GEAR main legs, doors and wells: hits", len(_main_hits))
print("GEAR main nearest, cm:", ", ".join(f"{a}/{b} {100*m:.1f} at {q:.0%}" for (a, b), (m, q) in sorted(_near.items(), key=lambda z: z[1][0])))
# folded and shut: can any line of sight reach the well or the gear? 5 mm rays; a seal, strip, door or skin must come first
pose(0, 0, 1); bpy.context.view_layer.update(); _v, _f, _in = [], [], []
for o in scene.collection.objects:
    if o.type != "MESH" or o.name.startswith(("missile", "store", "pylon")): continue
    deep = o.name.startswith("main_") or o.name in [f"fan_duct_bay_well{r}{s}" for r in ("", "roof") for s in (1, -1)]
    for p in o.data.polygons: _f.append([i + len(_v) for i in p.vertices]); _in.append(deep)
    _v += [o.matrix_world @ v.co for v in o.data.vertices]
_t = BVHTree.FromPolygons(_v, _f)
for s in (1, -1):
    r = {}
    for n, d in (("below", (0, 0, 1)), ("outboard 45", (-1, 0, 1)), ("outboard 20", (-1, 0, .36)), ("front", (-.4, -1, .8)), ("rear", (-.4, 1, .8))):
        d = Vector((d[0]*s, d[1], d[2])).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); at_ = {}
        for i in range(-240, 241):
            for j in range(-240, 241):
                h = _t.ray_cast(Vector((s*1.65, MAIN_Y, -.5)) + (u*(i + .27) + w*(j + .31))*.005 - d*2.2, d)
                if h[0] and _in[h[2]]: c = (round(h[0].x, 1), round(h[0].y, 1)); at_[c] = at_.get(c, 0) + 1
        r[n] = round(sum(at_.values())*.25, 1), sorted(at_, key=lambda c: -at_[c])[:2]
    print("GEAR main wells seen past the shut doors, cm2,", "right" if s > 0 else "left", r)
pose(0); bpy.context.view_layer.update()
