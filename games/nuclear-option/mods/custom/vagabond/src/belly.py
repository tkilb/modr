# The belly (owner, 2026-12-28: "B3T", tools/belly_smooth_mockup.py): a flat floor, one crisp line a side, a side profile that is deepest behind the
# intakes, and one smooth run from the rear bay to the nozzles. It replaces the creased one (v82, v83). Run from build.py on the welded skin,
# before the openings are cut: every point of the underside moves to the height belly_z_at() gives.
import numpy as np
VENT_Y = -6.47                                               # the vents' front points
PROFILE = [(-8.2, 0), (-7.0, .09), (-5.6, .063), (-3.6, -.077), (-1.2, -.187), (.6, -.22), (2.2, -.154), (3.8, -.055), (5.4, 0)]      # (y, how far the floor moves up)
TAIL_Y0 = -4.6                                               # from here aft the floor runs in one curve to the nozzles, leaving at TAIL_SLOPE (skin.py)
VALLEY = ((0, -.012, .085), (.18, -.012, .050), (.36, -.010, 0))      # the floor across: x, height, and what the hollow between the engines adds
BLEND_Y0, BLEND_Y1 = -7.20, Y_END                            # it turns into the paddles' own curve between these
def edge_x(y): return max(.70, .70 + .053*(y - VENT_Y))      # the line a side; it ends on the vents' corner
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
    e0, e1 = 3.05, VENT_Y; line = [((edge_x(e0), e0), (.70, e1)), ((.70, e1), (.70, Y_END))]
    cuts = line + [((x, 5.4), (x, Y_END)) for x in (.0, .36)] + [((x, -4.3), (x, Y_END)) for x in (.06, .12, .18, .24, .30, .42, .50, .58)] + [((x, 5.4), (x, 1.5)) for x in (.06, .12, .18, .24, .30, .42, .48, .54, .60, .66)]
    cuts += [((-.72, y), (.72, y)) for y in np.arange(2.98, 5.4, .08)]
    bm = bmesh.new(); bm.from_mesh(body.data); bm.normal_update(); was_open = sum(e.is_boundary for e in bm.edges)
    for (x0, y0), (x1, y1) in cuts:
        across = y0 == y1; d = Vector((x1 - x0, y1 - y0, 0)).normalized(); lo, hi = min(y0, y1), max(y0, y1)
        for g in ((1, -1) if x0 > 0 and not across else (1,)):
            no, co = Vector((d.y, -g*d.x, 0)), Vector((g*x0, y0, 0)); fs = []
            for f in bm.faces:
                if f.normal.z > -.12: continue
                c = f.calc_center_median()
                if c.z > -.4 or abs(c.x) > (.75 if across else 1.6) or not across and not lo - .01 < c.y < hi + .02: continue
                q = [(v.co - co).dot(no) for v in f.verts]
                if min(q) < -1e-4 and max(q) > 1e-4: fs.append(f)
            if fs: bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-4, plane_co=co, plane_no=no)
    def low(v): return abs(v.co.x) < 1.5 and Y_END - 1e-4 < v.co.y < 5.4 and v.co.z < -.4 and any((h := _flat.ray_cast(Vector((v.co.x + dx, max(v.co.y, Y_END) + 1e-4, -3)), Vector((0, 0, 1)))[0]) and abs(v.co.z - h.z) < .004 for dx in (0, 2e-4, -2e-4))
    was = {v: v.co.z for v in bm.verts if low(v)}; moved = [belly_z_at(*v.co) for v in was]
    for v, z in zip(was, moved): v.co.z = z
    bm.normal_update()
    for e in bm.edges:                                       # the only sharp line left is the one a side; the lower corner keeps its own
        if len(e.link_faces) != 2 or not all(v in was for v in e.verts) or all(abs(v.co.x) > corner_x(v.co.y) - 2e-3 for v in e.verts): continue
        turn = math.degrees(e.calc_face_angle(0))
        if all(v.co.y < e0 + .01 and abs(abs(v.co.x) - edge_x(v.co.y)) < 8e-4 for v in e.verts): e.smooth = turn < 4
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
_whole_skin = body.data.copy(); _whole_skin.name = "belly shading"; _shade_n = [Vector(n.vector) for n in _whole_skin.corner_normals]
_shade_t = BVHTree.FromPolygons([v.co for v in _whole_skin.vertices], [list(p.vertices) for p in _whole_skin.polygons])
from mathutils.interpolate import poly_3d_calc
def shade_belly(objects):
    for o in objects:
        me = o.data; nor = [Vector(n.vector) for n in me.corner_normals]; n_ = 0
        for p in me.polygons:
            c = p.center
            if p.normal.z > -.3 or c.z > -.42 or not Y_END < c.y < 5.4 or abs(c.x) > corner_x(c.y) - 1e-3: continue
            got = {}
            for li in p.loop_indices:
                q = me.vertices[me.loops[li].vertex_index].co; q = q.lerp(c, min(.45, .012/max((c - q).length, 1e-6))); at, fn, k, dist = _shade_t.find_nearest(q)
                if dist > .008 or fn.dot(p.normal) < .85: break
                f = _whole_skin.polygons[k]; w = poly_3d_calc([_whole_skin.vertices[i].co for i in f.vertices], at); n = sum((_shade_n[l]*a for l, a in zip(f.loop_indices, w)), Vector())
                if n.length < .5: break
                got[li] = n.normalized()
            else:
                n_ += 1
                for li, n in got.items(): nor[li] = n
        me.normals_split_custom_set(nor)
        if o is body: print("MESH belly shading on", n_, "body faces")
