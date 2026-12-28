# The nose leg and its doors against the airframe, the main gear and each other: whole retraction, steering, and the doors that open near them.
_nd = [d for d, *_ in well_doors]; _nn = {d.name for d in _nd}; _nh, _nnear = {}, {}
def _nhit(a, b, at): _nh.setdefault((a, b), []).append(at)
NJOINED = {frozenset("nose_" + n for n in p) for p in (("leg", "light"), ("leg", "strut"), ("strut", "wheel"), ("leg", "link_up"), ("strut", "link_low"), ("link_up", "link_low"), ("leg", "brace_up"), ("brace_up", "brace_low"))}
_t = lambda o: tree(o, o.matrix_world.copy())
def _nself(at, ts):
    for i, a in enumerate(NOSE):
        for b in NOSE[i+1:]:
            if frozenset((a, b)) not in NJOINED and ts[a].overlap(ts[b]): _nhit(a, b, at)
pose(0); bpy.context.view_layer.update()
_nfix = [(o.name, _t(o)) for o in scene.collection.objects if o.type == "MESH" and o.name not in GEAR and o.name not in _nn and o.name not in _own]
for k in range(201):
    q = k/200; pose(0, 0, q); bpy.context.view_layer.update(); at = f"{q:.1%}"; ts = {n: _t(core[n]) for n in NOSE}; td = {d.name: _t(d) for d in _nd}
    for a, t in list(ts.items()) + list(td.items()):
        for b, u in _nfix:
            if t.overlap(u): _nhit(a, b, at)
        if a in ts:
            for b, u in td.items():
                if t.overlap(u): _nhit(a, b, at)
    if td[_nd[0].name].overlap(td[_nd[1].name]): _nhit(_nd[0].name, _nd[1].name, at)
    _nself(at, ts)
    if k % 10 == 0:
        for a in NOSE:
            for o in _nd + [bpy.data.objects[n] for n in ("body", "fan_duct")]:
                m_ = _gap(core[a], ts[a], o, _t(o)); key = (a, o.name.rstrip("-1")); _nnear[key] = min(_nnear.get(key, (9, 0)), (m_, q))
pose(0); bpy.context.view_layer.update(); _near_fix = [(n, u) for n, u in _nfix if n.startswith(("body", "fan_", "bay_door"))]; td = {d.name: _t(d) for d in _nd}; _free = []
for e in (NDROOP, 0, -.02, -.04, -.08):                      # steering: hanging, standing and squashed. A limit to report, not a CLIP: nothing steers in the model
    lim = {}
    for sg, side in ((1, "one way"), (-1, "other way")):
        for g in range(0, 61, 2):
            nose_leg_pose(0, e, sg*g); bpy.context.view_layer.update(); ts = {n: _t(core[n]) for n in NOSE}; _nself(f"steer {sg*g}, strut {e*100:+.0f} cm", ts)
            bad = [f"{a}/{b}" for a, t in ts.items() for b, u in list(td.items()) + _near_fix if t.overlap(u)]
            if bad: lim[side] = f"{g - 2} ({bad[0]})"; break
        else: lim[side] = "60"
    _free.append(f"{e*100:+.0f} cm: {lim['one way']}, {lim['other way']}")
for k in range(24):                                          # lift fan and weapon bay doors opening past the lowered gear
    pose(k/23, k/23, 0); bpy.context.view_layer.update(); td = [(d.name, _t(d)) for d in [door_L, door_R] + [d for d, *_ in bay_doors]]
    for a in _nd + [core[n] for n in NOSE]:
        t = _t(a)
        for b, u in td:
            if t.overlap(u): _nhit(a.name, b, f"doors {k/23:.0%}")
pose(0); bpy.context.view_layer.update()
for (a, b), v in _nh.items(): print("CLIP nose", a, "vs", b, "at", v[0], "to", v[-1], f"({len(v)} steps)"); hits[a, b] = v
print("GEAR nose leg and doors: hits", len(_nh), "| lowest point of the open doors %.3f m above the ground" % (min(v.z for d in _nd for v in _verts(d)) - GROUND))
print("GEAR nose steering, free degrees each way by strut length (tested to 60):", "; ".join(_free))
print("GEAR nose nearest, cm:", ", ".join(f"{a}/{b} {100*m:.1f} at {q:.0%}" for (a, b), (m, q) in sorted(_nnear.items(), key=lambda z: z[1][0])[:9]))
