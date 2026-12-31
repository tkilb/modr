# The belly (owner, 2026-12-28: "B3T", tools/belly_smooth_mockup.py): a flat floor, one crisp line a side, a side profile that is deepest behind the
# intakes, and one smooth run from the rear bay to the nozzles. It replaces the creased one (v82, v83). Run from build.py on the welded skin,
# before the openings are cut: every point of the underside moves to the height belly_z_at() gives.
import numpy as np
VENT_Y = -6.47                                               # the vents' front points
PROFILE = [(-8.2, 0), (-7.0, .09), (-5.6, .063), (-3.6, -.077), (-1.2, -.187), (.6, -.22), (2.2, -.154), (3.8, -.055), (5.4, 0)]      # (y, how far the floor moves up)
TAIL_Y0 = -4.6                                               # from here aft the floor runs in one curve to the nozzles, leaving at TAIL_SLOPE (skin.py)
VALLEY = ((0, -.012, .085), (.18, -.012, .050), (.36, -.010, 0))      # the floor across: x, height, and what the hollow between the engines adds
BLEND_Y0, BLEND_Y1 = -7.20, Y_END                            # it turns into the paddles' own curve between these
# the line a side: from the vents' corner straight to the front bay, then inwards on one curve to the crease along the nose's chin. Straight on
# it climbed the lower facet behind the intake lip, across every other line there (owner, 2026-12-30)
# the curve starts right ahead of the main gear's doors and bends evenly all the way: from y -.6 it bulged below the side bay (owner, 2026-12-30)
LINE_Y0, LINE_Y1, CHIN_X, CHIN_SLOPE = -2.9, 3.05, .800, -.09
def edge_x(y):
    if y <= LINE_Y0: return max(.70, .70 + .053*(y - VENT_Y))
    L = LINE_Y1 - LINE_Y0; t = (y - LINE_Y0)/L
    if t >= 1: return CHIN_X + CHIN_SLOPE*(y - LINE_Y1)
    return (2*t**3 - 3*t*t + 1)*(.70 + .053*(LINE_Y0 - VENT_Y)) + (t**3 - 2*t*t + t)*L*.053 + (3*t*t - 2*t**3)*CHIN_X + (t**3 - t*t)*L*CHIN_SLOPE
def corner_x(y): return FACE_X(y) + CANT(y)*(LOW_Z(y) + .52)     # the body's lower outside corner, which stays
_flat = tree(body)
def flat_z(x, y): return _flat.ray_cast(Vector((x + 2e-4, y + 1e-4, -3)), Vector((0, 0, 1)))[0].z
def _reach(x, y):                                            # past the nose's side: the height where it still has an underside
    while x > 0 and not _flat.ray_cast(Vector((x + 2e-4, y + 1e-4, -3)), Vector((0, 0, 1)))[0]: x -= .02
    return flat_z(max(x, .012), y)
_ys, _xs = np.arange(Y_END, 5.9, .02), np.arange(0, .92, .02)
def _soft_y(a, s): return np.array([(w := np.exp(-.5*((_ys - y)/s)**2)) @ a/w.sum() for y in _ys])
def _at_y(a): return lambda y: float(np.interp(y, _ys, a))
_hinge = _at_y(_soft_y(np.array([_reach(.63, y) for y in _ys]), .25)); _dz = _at_y(_soft_y(np.interp(_ys, *zip(*PROFILE)), .45))
_Z = np.array([[_reach(max(x, .012), y) for x in _xs] for y in _ys]); _Z = _soft_y(_Z, .12)      # the skin without its creases, for the nose
_all = np.concatenate([_Z[:, :0:-1], _Z], 1); _ax = np.concatenate([-_xs[:0:-1], _xs])
_Z = np.stack([(w := np.exp(-.5*((_ax - x)/.05)**2)) @ _all.T/w.sum() for x in _xs], 1)
def _nose(x, y):
    u, v = min(x/.02, len(_xs) - 1.001), min(max((y - _ys[0])/.02, 0), len(_ys) - 1.001); i, j = int(u), int(v); a, b = u - i, v - j
    return (_Z[j, i]*(1 - a) + _Z[j, i+1]*a)*(1 - b) + (_Z[j+1, i]*(1 - a) + _Z[j+1, i+1]*a)*b
def _bend(u, s): return u*math.erf(u/(s*1.41421)) + s*.79788*math.exp(-.5*(u/s)**2)      # |u|, rounded by s
def _floor(x, y):                                            # inside the line: straight across, with the rounded hollow aft
    h, e = _hinge(y) + .004, edge_x(y); g = ease((-5.2 - y)/1.4); v = ease((-5.6 - y)/1.5); z = h - .012 + .034*x/e
    if not g: return z
    p = [(a, h + b + c*v) for a, b, c in VALLEY] + [(e, h + .022)]; s = [(q[1] - r[1])/(q[0] - r[0]) for r, q in zip(p, p[1:])]
    kinks = [(0, 2*s[0])] + [(g_*p[i][0], s[i] - s[i-1]) for i in (1, 2) for g_ in (1, -1)]; f = lambda x, r: sum(k/2*(_bend(x - a, r) if r else abs(x - a)) for a, k in kinks)
    return z + (p[3][1] + f(x, .07) - f(e, .07) - z)*g        # it meets the line exactly
def _beside(y): return 1 - ease((y - 1.7)/1.4)               # beside the nose and the intake lips only the bottom is touched, fading out to _side(y),
def _side(y): return .62 + .16*ease((3.6 - y)/.7) + .22*ease((2.9 - y)/.7)      # which stays inside the lips
def _whole(x, y, z):                                         # everything but the tail's run
    e, xc = edge_x(y), corner_x(y); near = 1 - ease((x - .30)/(_side(y) - .30))*(1 - _beside(y)); aft = 1 - ease((BLEND_Y0 - y)/(BLEND_Y0 - BLEND_Y1))
    h = _hinge(y) + .026; t = _floor(x, y) if x <= e else h + (LOW_Z(y) - h)*(x - e)/(xc - e)
    fore, trunk = ease((4.4 - y)/2.8), ease((3.0 - y)/2.2); w = near*aft*(fore + (trunk - fore)*ease((x - .45)/.35))
    k = ease((5.4 - y)/.7)*near*(1 - ease((x - .55)/.15))*aft
    base = z + (_nose(x, y) - z)*k if k else z
    return base*(1 - w) + t*w + _dz(y)*(1 - ease((x - .72)/max(xc - .72, .05)))*near*(aft if y < -7.2 else 1)
_zc = np.array([_whole(.36, y, flat_z(.36, y)) for y in _ys]); _L = TAIL_Y0 - Y_END; _i0 = int(round((TAIL_Y0 - _ys[0])/.02))
_u = np.clip((TAIL_Y0 - _ys)/_L, 0, 1); _g0 = (_zc[_i0 + 3] - _zc[_i0 - 3])/.12
_run = (2*_u**3 - 3*_u**2 + 1)*np.interp(TAIL_Y0, _ys, _zc) + (_u**3 - 2*_u**2 + _u)*(-_L*_g0) + (3*_u**2 - 2*_u**3)*_zc[0] + (_u**3 - _u**2)*(_L*TAIL_SLOPE)
_tail = _at_y(np.where(_ys < TAIL_Y0, _run - _zc, 0))
def belly_z_at(x, y, z):                                     # the new height of a point of the skin at height z
    x = abs(x); xc = corner_x(y)
    if x >= xc - 1e-4: return z
    return _whole(x, y, z) + _tail(y)*(1 - ease((x - .72)/max(xc - .72, .05)))
def sculpt():
    e0, e1 = 3.05, VENT_Y; bends = [e0 + (LINE_Y0 - e0)*i/48 for i in range(49)]
    curve = [((edge_x(a), a), (edge_x(b), b)) for a, b in zip(bends, bends[1:])]; line = curve + [((edge_x(LINE_Y0), LINE_Y0), (.70, e1)), ((.70, e1), (.70, Y_END))]
    cuts = line + [((x, 5.4), (x, Y_END)) for x in (.0, .36)] + [((x, -4.3), (x, Y_END)) for x in (.06, .12, .18, .24, .30, .42, .50, .58)] + [((x, 5.4), (x, 1.5)) for x in (.06, .12, .18, .24, .30, .42, .48, .54, .60, .66)]
    cuts += [((-.72, y), (.72, y)) for y in np.arange(2.98, 5.4, .08)]
    bm = bmesh.new(); bm.from_mesh(body.data); bm.normal_update(); was_open = sum(e.is_boundary for e in bm.edges)
    for cut_ in cuts:
        (x0, y0), (x1, y1) = cut_; bent = cut_ in curve; across = y0 == y1; d = Vector((x1 - x0, y1 - y0, 0)).normalized(); lo, hi = min(y0, y1), max(y0, y1)
        for g in ((1, -1) if x0 > 0 and not across else (1,)):
            no, co = Vector((d.y, -g*d.x, 0)), Vector((g*x0, y0, 0)); fs = []
            for f in bm.faces:
                if f.normal.z > -.12: continue
                c = f.calc_center_median()
                if c.z > -.4 or abs(c.x) > (.75 if across else 1.6) or not across and not (lo < c.y <= hi if bent else lo - .01 < c.y < hi + .02): continue
                q = [(v.co - co).dot(no) for v in f.verts]
                if min(q) < -1e-4 and max(q) > 1e-4: fs.append(f)
            if fs: bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-6 if bent else 1e-4, plane_co=co, plane_no=no)
    on_line = lambda v: LINE_Y0 - .03 < v.co.y < e0 + .01 and v.co.z < -.4 and abs(abs(v.co.x) - edge_x(v.co.y)) < 1.5e-3
    bmesh.ops.remove_doubles(bm, verts=list(filter(on_line, bm.verts)), dist=1.5e-3)     # each face was cut on its own chord
    for f in bm.faces[:]:                                    # a face the cut only touched has both points but no edge between them: a gap in the line
        ends = [v for v in f.verts if on_line(v)]
        if len(ends) == 2 and f.normal.z < -.12 and not bm.edges.get(ends): bmesh.utils.face_split(f, *ends)
    # the skin's own lines run almost along this one and cross it: slivers, which shade as little spikes (owner, 2026-12-30). A point beside the
    # line joins the line's own point next to it
    from mathutils.kdtree import KDTree
    off_line = lambda v: abs(abs(v.co.x) - edge_x(v.co.y)); under = [v for v in bm.verts if v.co.z < -.4 and Y_END - 1e-4 < v.co.y < .8 and off_line(v) < .010]
    own = [v for v in under if off_line(v) < 3e-4]; kd = KDTree(len(own)); onto = {}
    for i, v in enumerate(own): kd.insert(v.co, i)
    kd.balance()
    for v in set(under) - set(own):
        _, i, d = kd.find(v.co)
        if d < .013 and (abs(v.co.y - Y_END) < 1e-4) == (abs(own[i].co.y - Y_END) < 1e-4): onto[v] = own[i]
    bmesh.ops.weld_verts(bm, targetmap=onto); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=list({e for v in own if v.is_valid for e in v.link_edges}))
    print("MESH belly: points drawn onto the line", len(onto))
    def low(v): return abs(v.co.x) < 1.5 and Y_END - 1e-4 < v.co.y < 5.4 and v.co.z < -.4 and any((h := _flat.ray_cast(Vector((v.co.x + dx, max(v.co.y, Y_END) + 1e-4, -3)), Vector((0, 0, 1)))[0]) and abs(v.co.z - h.z) < .004 for dx in (0, 2e-4, -2e-4))
    was = {v: v.co.z for v in bm.verts if low(v)}; moved = [belly_z_at(*v.co) for v in was]
    for v, z in zip(was, moved): v.co.z = z
    bm.normal_update()
    for e in bm.edges:                                       # the only sharp line left is the one a side; the lower corner keeps its own
        if len(e.link_faces) != 2 or not all(v in was for v in e.verts) or all(abs(v.co.x) > corner_x(v.co.y) - 2e-3 for v in e.verts): continue
        turn = math.degrees(e.calc_face_angle(0))
        if all(v.co.y < e0 + .01 and abs(abs(v.co.x) - edge_x(v.co.y)) < 4e-3 for v in e.verts): e.smooth = turn < 4 + 40*ease((max(v.co.y for v in e.verts) - 2.0)/.8)     # it fades out where the intake lip is rounded in
        elif any(abs(v.co.z - was[v]) > 1e-3 for v in e.verts): e.smooth = turn < 40
    d = [v.co.z - z for v, z in was.items()]
    print("MESH belly: open edges", sum(e.is_boundary for e in bm.edges), "before", was_open, "| moved %.3f to %.3f m" % (min(d), max(d)), "| faces", len(bm.faces))
    bm.to_mesh(body.data); bm.free()
sculpt()
_skin = tree(body)
def belly_at(x, y): return _skin.ray_cast(Vector((x + 2e-4, y, -3)), Vector((0, 0, 1)))[0].z
for s_, (sole, x0, x1, lb) in LOW_BLOCKS.items():             # the lower hinge blocks share the skin's own end points, so the two meet without a slit or a step
    bpy.data.objects.remove(scene.collection.objects[f"lip_hinge_low{s_}"]); a, b = x0 - .005, x1 + .005; rings = []
    xs = sorted({round(v.co.x, 5) for v in body.data.vertices if abs(v.co.y - Y_END) < 1e-4 and a + .002 < v.co.x < b - .002 and abs(v.co.z - belly_at(v.co.x, Y_END + 5e-4)) < .002})
    for x in [a] + xs + [b]:
        z = sole.ray_cast(Vector((min(max(x, x0 + .002), x1 - .002), HINGE_FACE - .004, -2)), Vector((0, 0, 1)))[0].z
        rings.append([(x, HINGE_FACE - .001, z), (x, Y_END, belly_at(x, Y_END + 5e-4)), (x, Y_END, lb), (x, HINGE_FACE - .001, lb)])
    grid(f"lip_hinge_low{s_}", rings, SKIN, sharp=20); print("MESH lower hinge block", s_, "shares", len(xs), "points with the skin")
print("MESH belly at x .36:", " ".join("%.1f:%.3f" % (y, belly_at(.36, y)) for y in (5, 4, 3, 2, 1, 0, -1, -2, -3, -4, -5, -6, -6.5, -7, -7.5, -8, -8.07)))
for n_, a_, b_ in (("front bay", -2.09, 1.46), ("rear bay", -6.04, -2.45)):
    _q = np.arange(a_, b_, .1); _p = np.array([belly_at(.63, y) for y in _q]); print("MESH belly", n_, "skin at the hinges off straight by %.0f mm" % (1000*np.abs(_p - np.polyval(np.polyfit(_q, _p, 1), _q)).max()))
print("MESH belly to the engine duct over the vents, least depth %.3f m" % min(EXIT_Z - HH - .025 - belly_at(x, y) for x in (.25, .353, .527, .70, .9) for y in (-6.75, -6.9, -7.1, -7.3, -7.5, -7.7)))
# the doors cut from this skin carry its shading on, so no seam or flat patch shows on the shut belly
_whole_skin = body.data.copy(); _whole_skin.name = "belly shading"
for p in _whole_skin.polygons: p.use_smooth = True           # else each face hands on one flat direction, and the doors show it as steps
_whole_skin.update(); _shade_n = [Vector(n.vector) for n in _whole_skin.corner_normals]
_shade_t = BVHTree.FromPolygons([v.co for v in _whole_skin.vertices], [list(p.vertices) for p in _whole_skin.polygons])
from mathutils.interpolate import poly_3d_calc
def one_a_fan(me, nor):      # one normal to each smooth fan round a point: Blender makes an edge sharp where they differ, and the body showed it as stripes
    up = list(range(len(me.loops))); beside = {}
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for p in me.polygons:
        ls = list(p.loop_indices)
        for a, b in zip(ls, ls[1:] + ls[:1]):
            e = me.loops[a].edge_index
            if me.edges[e].use_edge_sharp: continue
            for li in (a, b): up[root(li)] = root(beside.setdefault((e, me.loops[li].vertex_index), li))
    fans = {}
    for i in range(len(up)): fans.setdefault(root(i), []).append(i)
    for loops in fans.values():
        n = sum((nor[i] for i in loops), Vector()).normalized()
        for i in loops: nor[i] = n
def shade_belly(objects):
    for o in objects:
        me = o.data; nor = [Vector(n.vector) for n in me.corner_normals]; n_ = 0      # the vent doors were pressed up to 23 mm off this skin: at 8 mm some of their faces were left out and showed as steps
        for p in me.polygons:
            c = p.center
            if p.normal.z > -.3 or c.z > -.42 or not Y_END < c.y < 5.4 or abs(c.x) > corner_x(c.y) - 1e-3: continue
            got = {}
            for li in p.loop_indices:
                q = me.vertices[me.loops[li].vertex_index].co; q = q.lerp(c, min(.45, .012/max((c - q).length, 1e-6))); at, fn, k, dist = _shade_t.find_nearest(q)
                if dist > (.026 if o.name.startswith('vent_') else .008) or fn.dot(p.normal) < .85: break
                f = _whole_skin.polygons[k]; w = poly_3d_calc([_whole_skin.vertices[i].co for i in f.vertices], at); n = sum((_shade_n[l]*a for l, a in zip(f.loop_indices, w)), Vector())
                if n.length < .5: break
                got[li] = n.normalized()
            else:
                n_ += 1
                for li, n in got.items(): nor[li] = n
        if o is body: one_a_fan(me, nor)
        me.normals_split_custom_set(nor)
        if o is body: print("MESH belly shading on", n_, "body faces")
# where the intake's skin is joined to the body (join_scoop in skin.py) and where the skin swells up under the fins the cut faces are uneven, and
# their shading with them: there each point takes the mean direction of the skin round it. (x0, x1, y0, y1, from below, how far round it)
JOINS = ((.64, .96, 2.02, 3.36, True, .09), (.60, 1.02, 2.80, 3.62, False, .09), (.90, 1.75, -8.70, -5.30, False, .07))
def soften_joins(edge=.07):
    from mathutils.kdtree import KDTree
    me = body.data; nor = [Vector(n.vector) for n in me.corner_normals]; loops, hard = {}, set()
    for l in me.loops: loops.setdefault(l.vertex_index, []).append(l.index)
    for e in me.edges:
        if e.use_edge_sharp: hard.update(e.vertices)
    for x0, x1, y0, y1, low, reach in JOINS:
        side = lambda n: n.z < -.1 if low else n.z > (-.35 if y1 < 0 else .1)     # the swelling's outer flank is steep
        near = [(p.center.copy(), p.normal*p.area) for p in me.polygons if side(p.normal) and x0 - reach < abs(p.center.x) < x1 + reach and y0 - reach < p.center.y < y1 + reach and (p.center.z < -.55) == low]
        kd = KDTree(len(near))
        for i, (c, _) in enumerate(near): kd.insert(c, i)
        kd.balance()
        for v in me.vertices:
            x, y, z = abs(v.co.x), v.co.y, v.co.z
            if not (x0 < x < x1 and y0 < y < y1 and (z < -.55) == low) or v.index in hard or v.index not in loops: continue
            own = nor[loops[v.index][0]]; k = ease(min(x - x0, x1 - x, y - y0, y1 - y)/edge)
            if not side(own): continue
            n = sum((near[i][1]*(1 - (d/reach)**2)**2 for _, i, d in kd.find_range(v.co, reach) if near[i][1].normalized().dot(own) > .6), Vector())
            if n.length < 1e-9: continue
            n = own.lerp(n.normalized(), k).normalized()
            for i in loops[v.index]: nor[i] = n
    me.normals_split_custom_set(nor)
