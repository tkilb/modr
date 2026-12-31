# The middle of the airframe as one real skin (owner, 2026-12-26: no surfaces left inside, parts that can break off).
# Every cross-section is one outline: spine, intake shoulder, wing root, side bay face, belly. It replaces the body's own skin
# from Y_FORE back to the nozzles (Y_END) and is welded to it in front. The wing is a separate closed part from the flat rib at X_JOINT
# outwards, sharing the rib's points. Final coordinates; runs before the openings are cut.
import numpy as np
Y_FORE, Y_END, X_JOINT = 2.95, BELLY_END, 2.2
MOUTH = 3.7
def _table(keys): return lambda y: mono(keys, y)
# planform: the leading edge runs into the intake lip as one curve, y at x
_edge_y = _table([(1.58, 3.7), (1.70, 2.6), (1.90, 1.2), (2.075, .4), (2.29, -.17), (2.55, -.4027), (2.75, -.5595), (3.0, -.7554)])
def lead_y(x): return _edge_y(x) if x < 2.75 else smooth(x, LE) if x < 5.75 else lerp(x, LE)
def lead_x(y):                                              # its inverse: how far out the skin reaches at y
    if y >= lead_y(1.58): return 1.58
    if y <= lead_y(6.0): return 6.0
    a, b = 1.58, 6.0
    for _ in range(40):
        m = (a + b)/2
        if lead_y(m) > y: a = m
        else: b = m
    return (a + b)/2
_tail_y = _table([(1.34, -8.1), (1.38, -7.3), (1.44, -6.8), (1.53, -6.46), (1.65, -6.24), (1.8, -6.09), (2.0, -5.972), (2.2, lerp(2.2, TE)), (2.4, lerp(2.4, TE))])
def trail_y(x): return lerp(x, TE) if x >= 2.2 else _tail_y(x)     # the trailing edge turns aft into the shelf that carries the fin
def trail_x(y):
    a, b = 1.34, 6.0
    if y <= trail_y(a): return a
    for _ in range(40):
        m = (a + b)/2
        if trail_y(m) < y: a = m
        else: b = m
    return (a + b)/2
_edge_z = _table([(1.58, -.06), (1.70, -.07), (1.90, -.095), (2.2, -.128)])
def middle(x, y):                                           # the wing's mid height; it climbs to the lip along the free edge
    z = -.12 - .02*max(x - 1.8, 0) - .11*ease((-5.9 - y)/1.3)*ease((2.2 - x)/.5)
    return z if x >= 2.2 else z + (_edge_z(max(x, 1.58)) - z)*(1 - ease((lead_y(max(x, 1.58)) - y)/2.0))
def half_thick(x, y):
    a, b = lead_y(max(x, 1.58)), trail_y(x)
    t = max(0.0, min(1.0, (a - y)/(a - b)))
    blunt = ease((x - 1.9)/2.2)                             # a sharp chine ahead, rounding into the wing's own leading edge
    lip_ = ease((min(a, .35) - y)/1.6)                      # paper thin behind the intake lip, then swelling at an even rate
    f = foil(t)*(blunt + (1 - blunt)*(lip_ + (math.sqrt(t/(t + .15)) - lip_)*ease((x - 1.8)/.5)))
    b = lerp(x, TE)
    room = BULGE*(1 - ease((x - 1.7)/1.7))*(1 - (1 - max(0.0, min(1.0, (y - b)/(-4.15 - b))))**2.0)*ease((-.3 - y)/3.1)     # the folded main wheel
    return ((lerp(x, thick)*f/2)**8 + room**8)**.125        # one flows into the other: no line where they meet
def wing_top(x, y): return middle(x, y) + half_thick(x, y)
def wing_low(x, y): return middle(x, y) - half_thick(x, y)

END_X = _table([(-5.95, 1.55), (-5.5, 2.05), (-4.6, 2.75), (-3.6, 3.05), (-2.6, 3.1), (-1.0, 3.1)])           # where the shelf lands on the wing
SHELF_Z = _table([(-6.0, -.30), (-5.55, .14), (-5.0, .23), (-4.0, .27), (-2.5, .24), (-1.0, .23), (1.0, .225), (2.6, .20), (3.7, .141)])  # height at x 1.05
# side face at z -.52: one long shallow taper from the intake to the nozzles, never more than 5 degrees (owner: no slope that jets out)
FACE_X = _table([(-8.1, 1.0), (-7.0, 1.085), (-6.0, 1.11), (-4.5, 1.135), (-3.2, 1.17), (-2.05, 1.235), (1.3, 1.468), (2.5, 1.49), (3.7, 1.418)])
_low_z = _table([(-8.1, -.58), (-7.4, -.685), (-7.0, -.745), (-4.4, -.868), (2.4, -.80), (3.7, -.74)])                         # its lower corner
def LOW_Z(y):                                               # behind the main gear it climbs to the nozzles in one even curve: it dipped to
    if not -7.4 < y < -4.4: return _low_z(y)                # y -6 and then turned up at once, a hard bend (owner, 2026-12-30)
    t = (-4.4 - y)/3.0; return (2*t**3 - 3*t*t + 1)*-.868 - (t**3 - 2*t*t + t)*3.0*.011 + (3*t*t - 2*t**3)*-.685 + (t**3 - t*t)*3.0*.150
CANT = _table([(-8.1, .06), (-7.0, .20), (-6.0, .32), (-3.3, .34), (-2.2, .30), (2.4, .30), (3.7, .353)])
_old = [body, scene.collection.objects["body_deck"], belly_aft]
_bodyT = BVHTree.FromPolygons([v.co for o in _old for v in o.data.vertices],
                              [[i + sum(len(q.data.vertices) for q in _old[:k]) for i in p.vertices] for k, o in enumerate(_old) for p in o.data.polygons])
def _down(t, x, y):
    h = t.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0]; return h.z if h else None
def _up(t, x, y):
    h = t.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0]; return h.z if h else None
# the skin ends on the paddles' own curve, so belly, hinge line and paddle run on as one surface
_lid, _sole = tree(hoods[0][0]), tree(keels[0][0])
_px = [v.co.x for v in keels[0][0].data.vertices if v.co.y > HINGE_FACE - .02]; _px = (min(_px) + .003, max(_px) - .003)
def paddle_z(x, low):
    p = min(max(x, _px[0]), _px[1]); z = (_up if low else _down)(_sole if low else _lid, p, HINGE_FACE - .004)
    return z + (.025 if low else -.025)*(1 - min(1.0, x/_px[0])**2)          # a soft valley between the engines
def towards_paddle(y): return ease((-6.9 - y)/(-6.9 - Y_END))
def _old_top(x, y):                                         # the shape so far, seen from above and from below
    at = max(y, Y_END + 1e-3); z = _down(_bodyT, x, at); k = towards_paddle(y)*(1 - ease((x - .98)/.12)) if y < -6.9 else 0
    if y < -4 and x < 1: z += (sum(_down(_bodyT, abs(x + d), at) for d in (-.06, -.04, -.02, 0, .02, .04, .06))/7 - z)*ease(-4 - y)*(1 - ease((x - .85)/.15))   # rounds the humps' edges
    return z + (paddle_z(x, False) - z)*k if k else z
def old_top(x, y):                                          # a pimple on each shoulder ahead of the vents, pressed flat (owner)
    z = _old_top(x, y); w = ease(1 - abs(x - .82)/.3)*ease(1 - abs(y + 4.65)/.7)
    if w: z += (sum(_old_top(min(x + .05*i, 1.12), y + .08*j) for i in range(-3, 4) for j in range(-3, 4))/49 - z)*w
    return z
_pimpled = old_top
def old_top(x, y):                                          # the engine humps rose as two lumps ahead of the panels (owner, 2026-12-30): eased along y
    z = _pimpled(x, y); w = ease(1 - abs(x - .8)/.55)*ease(1 - abs(y + 5.25)/1.8)
    if w: z += (sum(_pimpled(x, y + .12*j) for j in range(-12, 13))/25 - z)*w
    return z
def old_low(x, y):
    z = _up(_bodyT, x, max(y, Y_END + 1e-3)); k = towards_paddle(y)
    return z + (paddle_z(x, True) - low_drop(x) - _up(_bodyT, x, Y_END + 1e-3))*k if k else z
def smax(a, b, r):                                          # the higher of two lines, rounded where they cross
    h = max(0.0, 1 - abs(a - b)/r) if r > 1e-4 else 0.0
    return max(a, b) + h*h*r/4
def _cubic(rise, p, q):                                     # a grid's value between its points, without kinks at its lines; 0 outside
    i, j = math.floor(p), math.floor(q)
    if not (1 <= i < rise.shape[0] - 2 and 1 <= j < rise.shape[1] - 2): return 0.0
    w = lambda t: ((-t**3 + 2*t*t - t)/2, (3*t**3 - 5*t*t + 2)/2, (-3*t**3 + 4*t*t + t)/2, (t**3 - t*t)/2)
    return float(np.array(w(p - i)) @ rise[i-1:i+3, j-1:j+3] @ np.array(w(q - j)))
LIFT_D, LIFT_X, LIFT_Y, _lift = .04, 1.20, -3.30, None
def lift(x, y): return 0.0 if _lift is None else _cubic(_lift, (x - LIFT_X)/LIFT_D, (y - LIFT_Y)/LIFT_D)     # see _blend_root
def _shelf_line(y):                                          # the shoulder at y: one straight line from the spine out to the edge or the wing
    edge = lead_x(y); k = ease((-.25 - y)/1.25)
    x_end = edge if k == 0 else -smax(-(edge - .28*k), -END_X(y), .5*k)
    x_aim = x_end - .45*k; z_edge = middle(edge, y)
    z_aim = z_edge + (wing_top(x_aim, y) - z_edge)*k if k else z_edge
    return edge, x_end, k, x_aim, z_aim, (z_aim - SHELF_Z(y))/(x_aim - 1.05)
def shelf_line(y):                                          # the leading edge turns its corner sharply, which creased the
    line = _shelf_line(y); w = ease(1 - abs(y + .25)/1.3)   # shelf (owner): its tilt changes over a longer stretch there
    soft = sum((5 - abs(i))*_shelf_line(y + .15*i)[5] for i in range(-4, 5))/25 if w else line[5]
    return line + ((soft - line[5])*w,)
def shoulder(x, y, line):                                   # shelf and wing together, without the body
    edge, x_end, k, x_aim, z_aim, slope, ease_off = line
    w = wing_top(x, y); shelf = z_aim + slope*(x - x_aim) + ease_off*(x - 1.05)*ease((edge - x)/.5)
    # ahead of its corner the wing's round nose broke through the shelf in a lump beside the edge, sank under it and came up again: a dent
    # (owner, 2026-12-30). It now comes up once, from the corner on
    z = smax(shelf, w if w < shelf else shelf + (w - shelf)*ease((-.15 - y)/.6), .10*k*ease((edge - x)/.25))   # round where it lands on the wing too: no ridge (owner)
    return w + (z - w)*ease((y - lerp(x, TE))/.9) + lift(x, y)          # closed along the trailing edge
def body_top(x, y):
    lim = 1.0 if y > -3.6 else 1.12
    if x <= lim: return old_top(x, y)
    a, b = old_top(lim - .06, y), old_top(lim, y); return b + (b - a)/.06*(x - lim)
def radius(y, line):                                        # as round as the body's slope has room for
    spare = max(body_top(.52 + i*.03, y) - shoulder(.52 + i*.03, y, line) for i in range(12))
    return min(.22, .92*max(0.0, spare))*(1 - .6*ease((y - 1.4)/2.2))*(1 - ease((-5.4 - y)/.55))     # tighter towards the intake lip, but never sharp
def cross(inside, a, b):                                    # the point between a (outside) and b (inside) on the body's skin
    for _ in range(24):
        m = (a + b)/2
        if inside(m): b = m
        else: a = m
    return (a + b)/2
def by_wheel(y): return max(0.0, min(1.0, (1.0 - y)/4.4))**1.5     # the side face's top edge comes down to the wheel well in one long line
def low_line(y):                                            # corners of the underside: J under the wing, B, and the facet's slope to the belly
    f, c, zb = FACE_X(y), CANT(y), LOW_Z(y); face = lambda z: f + c*(z + .52)
    zj = -.28
    if y > MOUTH - 1.3: zj = middle(lead_x(y), y) + (-.28 - middle(lead_x(y), y))*ease((MOUTH - y)/.5 + .5)
    k = by_wheel(y); z0 = zj
    for _ in range(3): zj = z0 + (-smax(-zj, -wing_low(face(zj), min(y, -3.4)), .02) - z0)*k if k else zj
    m = ease((MOUTH - y)/2.6)
    mouth_slope = .47; xa = .665                            # as steep as further aft: it lands on the body's lower corner, one flat face from lip to bay
    belly = old_low(xa, y); aft_slope = (zb - belly)/(face(zb) - xa)
    return (min(face(zj), 1.2) if y < -5.4 else face(zj), zj), (face(zb), zb), mouth_slope + (aft_slope - mouth_slope)*m, belly
def facet_end(y, B, slope, at=lambda x: 0.0):              # where the lower facet meets the belly
    if y <= 0: return .665                                  # from here aft the whole lower corner is this skin's own
    def inside(x):
        z = _up(_bodyT, x, y + at(x)); return z is not None and z < B[1] + slope*(x - B[0]) - 1e-5
    x = B[0]
    while x > .665 and not inside(x): x -= .01
    return .665 if x <= .665 else cross(inside, x + .01, x)
N_TOP, N_OUT, N_LOW, N_FACE, N_FACET = 20, 34, 12, 5, 9
def facet_steps(y):                                         # its points: closer together inboard near the intake lip, where it is rounded into the body
    p = 1 + .8*ease((y - 1.2)/1.5); return [1 - (1 - i/N_FACET)**p for i in range(N_FACET + 1)]
# the flat belly under the bays rounds into the nose's over a long stretch: over a short one it showed as a bump (owner)
FLAT_Y, FLAT_K = 1.2, (_up(_bodyT, .3, 1.2) - _up(_bodyT, .3, -1.0))/2.2
def belly_z(x, y):
    if y <= FLAT_Y: return old_low(x, y)
    level = _up(_bodyT, min(x, .6), FLAT_Y); g = ease((y - FLAT_Y)/(Y_FORE - FLAT_Y))
    return (level + FLAT_K*(y - FLAT_Y))*(1 - g) + _up(_bodyT, x, Y_FORE)*g
# the fin's seat: a flat band square to it, along the shelf that grows out of the wing root's trailing edge (owner: the Ifrit's way)
SEAT_X = 1.105                                              # its inner edge
def plane(x): return .12 + (SEAT_U - (x - 1.38)*ALONG[0])/ALONG[1]
def seat_top(x, y):
    if x < SEAT_X: return seat_top(SEAT_X, y) - .45*(SEAT_X - x)      # a gentle slope down to the deck: a steep one stood edge on to the fin and folded under it
    return smax(plane(x), wing_top(x, y), .06)
def skin_top(x, y, line, r):
    b = body_top(x, y); z = smax(b, shoulder(x, y, line), r); t = ease((-5.1 - y)/1.4)
    return z + (smax(b, seat_top(x, y), .06) - z)*t if t else z
END_B = low_line(Y_END)[1]
# behind the wheel well the side face's top edge runs out to the chine on one curve, level with its neighbours at both ends: any
# step in its direction shows as a smudge on the face (owner)
# it starts right behind the wheel well: from y -5.45 it turned too sharply, a dent under the wing root (owner, 2026-12-30)
RUN_A, RUN_B = -4.70, -7.15
def _chine(y): x = trail_x(y); return x - .012, wing_low(x, y) - .010
def run_out(y):
    t = (RUN_A - y)/(RUN_A - RUN_B); d = .02; L = RUN_A - RUN_B
    a, a1, b, b1 = low_line(RUN_A)[0], low_line(RUN_A + d)[0], _chine(RUN_B), _chine(RUN_B - d)
    return tuple((2*t**3 - 3*t*t + 1)*a[i] + (t**3 - 2*t*t + t)*L*(a[i] - a1[i])/d + (3*t*t - 2*t**3)*b[i] + (t**3 - t*t)*L*(b1[i] - b[i])/d for i in (0, 1))
# the wing root's underside: straight across from the wing (or, further aft, the trailing edge) to the side face's top edge
def under_ends(y):
    out = min(lead_x(y), X_JOINT, trail_x(y)); E = (out, wing_low(out, y)); top = middle(out, y)
    if (out >= lead_x(y) - 1e-9 or out >= trail_x(y) - 1e-9) and top - E[1] < 1e-6: E = (out, top)
    J = low_line(y)[0]
    if y < RUN_A: J = run_out(y) if y > RUN_B else (E[0] - .012, E[1] - .010)
    return E, J
def under_line(x, y, E, J):
    z = E[1] + (J[1] - E[1])*(E[0] - x)/(E[0] - J[0])
    if J[0] < x < E[0] and y <= lead_y(1.75):               # the wing root's own underside, rounded into the line to the side face
        soft = .12*min(1.0, (x - J[0])/.25, (E[0] - x)/.25)*(1 - ease((-1.8 - y)/1.0))
        low = -smax(-z, -wing_low(x, y), soft)
        z += (low - z)*(1 - ease((-5.2 - y)/.8))*max(by_wheel(y), ease((x - J[0])/.8))
    return z
# where the trailing edge starts to curve into the body the straight lines fold, and they meet the wing at an angle: a light patch
# with a sharp edge, seen from below (owner, 2026-12-30). They now leave the wing level with it, and the fold is averaged out fore
# and aft over a stretch that narrows to nothing at the wing, the trailing edge and the side face, so all three stay put
FOLD_Y = trail_y(X_JOINT)
def rib_angle(y):                                           # how much steeper the line is than the wing where they meet
    y = max(y, FOLD_Y + .01); E, J = under_ends(y); d = .01
    return (E[1] - under_line(E[0] - d, y, E, J))/d - (wing_low(X_JOINT + d, y) - wing_low(X_JOINT, y))/d
def under_z(x, y, E, J):
    if not (y < -4.6 and J[0] < x < E[0]): return under_line(x, y, E, J)
    def level(q):
        u = X_JOINT - x; k = max(0.0, 1 - u/.6)**2*ease((-4.6 - q)/.4)*ease((q - trail_y(x))/.12)
        return under_line(x, q, *under_ends(q)) + (rib_angle(q)*u*k if k else 0)
    reach = min(.35, .95*(y - trail_y(x)), (x - J[0])/.2, (X_JOINT - x)/.6)*ease((-4.6 - y)/.5)
    if reach < 1e-3: return level(y)
    return sum((6 - abs(i))*level(y + reach*i/6) for i in range(-5, 6))/36
def _bent(z0, free, on, stiff, hold):                       # how far the free heights of a grid move to lie as one bent sheet between the rest
    import numpy as np
    nx, ny = z0.shape; num = -np.ones((nx, ny), int); num[free] = range(free.sum()); n = int(free.sum()); A = np.zeros((n, n)); b = np.zeros(n)
    def bend(terms, k):                                     # one bending term, squared, added to the balance
        if not all(0 <= i < nx and 0 <= j < ny and on[i, j] for i, j, _ in terms): return
        known = sum(c*z0[i, j] for i, j, c in terms if not free[i, j]); own = [(num[i, j], c) for i, j, c in terms if free[i, j]]
        for p, c in own:
            b[p] -= k*c*known
            for q, e in own: A[p, q] += k*c*e
    for i in range(nx):
        for j in range(ny):
            bend([(i, j-1, 1), (i, j, -2), (i, j+1, 1)], stiff[0]); bend([(i-1, j, 1), (i, j, -2), (i+1, j, 1)], stiff[2])
            bend([(i, j, 1), (i+1, j, -1), (i, j+1, -1), (i+1, j+1, 1)], 2*stiff[1])
    A[range(n), range(n)] += hold; b += hold*z0[free]
    rise = np.zeros((nx, ny)); rise[free] = np.linalg.solve(A, b) - z0[free]
    return rise
# where the shoulder runs out onto the wing its tilt, its end and its rounding each start and stop at their own y: bands across the skin and a
# dent by the leading edge's corner (owner, 2026-12-30). What is shorter than about two metres is smoothed out of the two together; the
# wing's round nose, the body's side of it and all from the main wheel aft stay put
def _blend_root():
    nx, ny = 62, 116; z0 = np.zeros((nx, ny)); free = np.zeros((nx, ny), bool); on = np.zeros((nx, ny), bool)
    for j in range(ny):
        y = LIFT_Y + j*LIFT_D; line = shelf_line(y)
        for i in range(nx):
            x = LIFT_X + i*LIFT_D; gap = lead_y(x) - y; on[i, j] = gap > .02
            if not on[i, j]: continue
            z0[i, j] = shoulder(x, y, line)
            free[i, j] = 2 <= i < nx - 2 and 2 <= j < ny - 2 and gap > .10 + .10*ease((x - 2.2)/.4)
    rise = _bent(z0, free, on, (1.0, 1.0, 1.0), 4e-4)*np.array([ease((j - 2)*LIFT_D/1.1) for j in range(ny)])     # runs out slowly aft
    print("MESH shoulder and wing root blended, moved %.0f to %.0f mm" % (1000*rise.min(), 1000*rise.max()))
    return rise
_lift = _blend_root()
# behind the leading edge's corner the underside climbed 60 mm just inside the rib and flattened out right at it: a straight line from
# below (owner, 2026-12-30). From the side face to the inner pylon root and wing are one bent sheet; the edge, the side face and all
# from the main wheel's door aft stay put. The grid has a line on the rib and one where the wing starts, as the old skin folds there
LEVEL_D, LEVEL_X, LEVEL_Y = .04, X_JOINT - 21*.04, lead_y(X_JOINT) - 75*.04
def _level():
    import numpy as np
    nx, ny = 38, 101; z0 = np.zeros((nx, ny)); free = np.zeros((nx, ny), bool); on = np.zeros((nx, ny), bool)
    for j in range(ny):
        y = LEVEL_Y + j*LEVEL_D; E, J = under_ends(y)
        for i in range(nx):
            x = LEVEL_X + i*LEVEL_D; on[i, j] = J[0] < x and y < lead_y(x) - .03
            if not on[i, j]: continue
            z0[i, j] = wing_low(x, y) if x >= X_JOINT - 1e-6 else under_z(x, y, E, J)
            free[i, j] = 2 <= i < nx - 2 and 2 <= j < ny - 2 and x > J[0] + .08 and y < lead_y(x) - .12
    rise = _bent(z0, free, on, (1.0, 1.0, 1.0), 1e-6)
    print("MESH underside behind the leading edge's corner laid anew, moved %.0f to %.0f mm" % (1000*rise.min(), 1000*rise.max()))
    return rise
_rise = _level()
def level(x, y):                                            # what that adds to the underside's height
    p, q = (x - LEVEL_X)/LEVEL_D, (y - LEVEL_Y)/LEVEL_D; i, j = math.floor(p), math.floor(q)
    if not (0 <= i < _rise.shape[0] - 1 and 0 <= j < _rise.shape[1] - 1): return 0.0
    p -= i; q -= j; return _rise[i, j]*(1-p)*(1-q) + _rise[i+1, j]*p*(1-q) + _rise[i, j+1]*(1-p)*q + _rise[i+1, j+1]*p*q
def section(y):                                             # right half of one cross-section, spine to belly, in named runs
    line = shelf_line(y); r = radius(y, line); out = min(line[0], X_JOINT, trail_x(y))
    x_in = 1.2
    while x_in > .52 and body_top(x_in, y) - shoulder(x_in, y, line) < r: x_in -= .01
    if x_in > .52: x_in = cross(lambda x: body_top(x, y) - shoulder(x, y, line) >= r, x_in + .01, x_in)
    x_in += (min(x_in, .90) - x_in)*ease((-5.2 - y)/.85)
    top = [(x, skin_top(x, y, line, r) if x > .6 else old_top(x, y)) for x in (x_in*i/N_TOP for i in range(N_TOP + 1))]
    far = [x_in + (out - x_in)*(1 - (1 - i/N_OUT)**1.6) for i in range(N_OUT + 1)]
    outer = [(x, skin_top(x, y, line, r)) for x in far]
    outer[0] = top[-1]
    if out >= line[0] - 1e-9 or out >= trail_x(y) - 1e-9: outer[-1] = (out, middle(out, y))
    J, B, slope, _ = low_line(y); E = (out, wing_low(out, y))
    if outer[-1][1] - E[1] < 1e-6: E = outer[-1]
    if y < RUN_A: J = run_out(y) if y > RUN_B else (E[0] - .012, E[1] - .010)
    under = []
    for i in range(N_LOW + 1):
        t = (1 - (1 - i/N_LOW)**1.0)**1.5; x = E[0] + (J[0] - E[0])*t; z = E[1] + (J[1] - E[1])*t
        if 0 < i < N_LOW: z = under_z(x, y, E, J)
        under.append((x, z + level(x, y) if i < N_LOW else z))
    face = [(J[0] + (B[0] - J[0])*i/N_FACE, J[1] + (B[1] - J[1])*i/N_FACE) for i in range(N_FACE + 1)]
    xc, zc = facet_foot(y) if y > FLAT_Y else (.665, belly_z(.665, y))
    facet_ = [(B[0] + (xc - B[0])*t, B[1] + (zc - B[1])*t) for t in facet_steps(y)]
    if y > FLAT_Y:                                          # the lip's rounding into the body runs out along it
        (x0, _, z0), (x1, _, z1) = scoops[-1][2][0], scoops[-1][2][-1]; k = ease((y - FLAT_Y)/(Y_FORE - FLAT_Y))
        facet_ = [(x, z + k*(q[2] - z0 - (z1 - z0)*(q[0] - x0)/(x1 - x0))) for (x, z), q in zip(facet_, scoops[-1][2])]
    if y < -6.9: facet_ = [(x, z + (paddle_z(x, True) - low_drop(x) - END_B[1] - (paddle_z(.665, True) - low_drop(.665) - END_B[1])*(END_B[0] - x)/(END_B[0] - .665))*towards_paddle(y)) if 0 < i < N_FACET else (x, z) for i, (x, z) in enumerate(facet_)]
    xs = [xc + (.64 - xc)*i/3 for i in range(1, 4)] + [.64*(1 - i/13) for i in range(1, 14)]
    off = zc - belly_z(xc, y)
    belly = [(xc, zc)] + [(x, belly_z(x, y) + off*max(0.0, (x - .64)/(xc - .64))**2) for x in xs]
    return [top, outer, [outer[-1], under[0]], under, face, facet_, belly]
def _span(a, b, step):
    n = max(1, round(abs(b - a)/step)); return [a + (b - a)*i/n for i in range(n + 1)]
_y0, _y1 = lead_y(X_JOINT), trail_y(X_JOINT)
_nose = [_y0 - d for d in (.008, .024, .046, .08, .125)]
ROWS = _span(Y_FORE, _y0, .075) + _nose + _span(_nose[-1] - .06, _y1, .075) + _span(_y1 - .05, Y_END, .07)

# the intake's outer skin from the raked mouth back to the first cross-section: its inner edges end on the body's side, which is
# the duct's inner wall
def scoop(y, f, inset=0.0):                                 # [top, side, bottom], each [(x, y, z)]; f: how much of the rake
    line = shelf_line(y); edge = line[0]; z_e = middle(edge, y); slope = line[5]
    J, B, sl, _ = low_line(y)
    E = (edge - 1.6*inset, z_e); B = (B[0] - inset, B[1] + inset); J = (J[0] - inset*1.3, J[1])
    lead_top = lambda x: f*(-.15 + .55*(x - 1.0)/(edge - 1.0))     # one straight line, swept back on up the body's side
    z_top = lambda x: z_e + slope*(x - edge) - inset*max(0.0, min(1.0, (E[0] - x)/.2)) + (slope*1.6*inset)*0
    if inset: z_top = lambda x, a=z_top: min(a(x), z_e + (a(E[0] - .2) - z_e)*(E[0] - x)/.2) if x > E[0] - .2 else a(x)
    r = 0.0 if inset else radius(y, line)                   # the skin runs up the body's side in a round fillet and ends level with it
    def in_top(x):
        z = _down(_bodyT, x, y + lead_top(x)); return z is not None and z > z_top(x) + r
    x = min(1.3, E[0])
    while not in_top(x): x -= .01
    x = cross(in_top, x + .01, x)
    far = [x + (E[0] - x)*(1 - (1 - i/N_OUT)**1.6) for i in range(N_OUT + 1)]
    top = [(p, y + lead_top(p), smax(body_top(p, y + lead_top(p)), z_top(p), r) if r and p < 1.25 else z_top(p)) for p in far]; top[-1] = (E[0], y + lead_top(E[0]), z_e)
    pts = [(E[0] + (J[0] - E[0])*(i/N_LOW)**1.5, z_e + (J[1] - z_e)*(i/N_LOW)**1.5) for i in range(N_LOW + 1)]
    pts += [(J[0] + (B[0] - J[0])*i/N_FACE, J[1] + (B[1] - J[1])*i/N_FACE) for i in range(1, N_FACE + 1)]
    side = [(px, y + f*(.40 - .70*(z_e - pz)/(z_e - B[1])), pz) for px, pz in pts]
    lead_low = lambda x: f*(-.30 - .15*min(1.0, (B[0] - x)/.42))
    xc = facet_end(y, B, sl, lead_low); flat = lambda x: B[1] + sl*(x - B[0]); r = 0.0
    if not inset:                                           # rounded into the body's lower corner as well: it ends level with the body on this line
        xc = .785 - .012*ease(f); r = max(0.0, flat(xc) - _up(_bodyT, xc, y + lead_low(xc)))
    def on_low(x):
        b = _up(_bodyT, x, y + lead_low(x)) if r and x < xc + .3 else None
        return flat(x) if b is None else -smax(-b, -flat(x), r)
    low = [(x, y + lead_low(x), on_low(x)) for x in (B[0] + (xc - B[0])*t for t in facet_steps(y))]
    return [top, side, low]
SCOOP_ROWS = [(MOUTH - (MOUTH - Y_FORE)*i/11, (1 - i/11)**1.4) for i in range(12)]     # the rake fades out: no step at the first cross-section
scoops = [scoop(y, f) for y, f in SCOOP_ROWS]
def facet_foot(y):                                          # the lower facet's inner edge: it leaves the lip's in the same direction, so
    (xa, ya, _), (x0, y0, z0) = scoops[-2][2][-1], scoops[-1][2][-1]       # no band shows across the facet where the two join
    L = Y_FORE - FLAT_Y; t = (Y_FORE - y)/L; h = (2*t**3 - 3*t*t + 1, (t**3 - 2*t*t + t)*L/(ya - y0), 3*t*t - 2*t**3)
    x = h[0]*x0 + h[1]*(x0 - xa) + h[2]*.665; at = lambda y, x, z: (low_line(y)[1][1] - z)/(low_line(y)[1][0] - x)
    a, b = at(Y_FORE, x0, z0), at(FLAT_Y, .665, belly_z(.665, FLAT_Y)); B = low_line(y)[1]
    return x, B[1] - (a + (b - a)*ease(t))*(B[0] - x)       # the same slope all along, so the edge never hangs below the belly
sections = {y: section(y) for y in ROWS}

# the wing, from the rib outwards, with the same points on the rib
_ts = [(_y0 - y)/(_y0 - _y1) for y in ROWS if _y1 - 1e-9 <= y <= _y0 + 1e-9]
_us = [X_JOINT + (5.8 - X_JOINT)*i/42 for i in range(43)] + [5.87, 5.94, 6.0]
for s_ in (1, -1):
    rings = []
    for u in _us:
        a, b = lead_y(u), trail_y(u); up_, low_ = [], []
        for t in _ts:
            y = a + (b - a)*t; end_ = t < 1e-9 or t > 1 - 1e-9
            z = shoulder(u, y, shelf_line(y)); k = ease((-5.1 - y)/1.4)      # aft it turns into the wing's own skin, as the body does (skin_top): else a crease on the rib
            up_.append((s_*u, y, middle(u, y) if end_ else z + (wing_top(u, y) - z)*k))
            if not end_: low_.append((s_*u, y, wing_low(u, y) + level(u, y)))
        rings.append(up_ + low_[::-1])
    o = grid("wingR" if s_ > 0 else "wingL", rings, SKIN); wings.append(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    print("MESH", o.name, "open edges", sum(1 for e in bm.edges if not e.is_manifold), "faces", len(bm.faces)); bm.to_mesh(o.data); bm.free()

_first = sections[Y_FORE]                                   # the first cross-section and the scoop's last are the same points
_first[1] = [(x, z) for x, _, z in scoops[-1][0]]; _first[2] = [_first[1][-1]]*2
_first[3] = [(x, z) for x, _, z in scoops[-1][1][:N_LOW + 1]]; _first[4] = [(x, z) for x, _, z in scoops[-1][1][N_LOW:]]
_first[5] = [(x, z) for x, _, z in scoops[-1][2]]

# take the old skin out and weld the new one in
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, Y_FORE, 0), plane_no=(0, 1, 0), dist=1e-5)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < Y_FORE], context="FACES")
for o in _old[1:]: bpy.data.objects.remove(o)
def body_ring(y):                                           # right half of the body's own cut edge, spine to belly
    pts = {(round(v.co.x, 5), round(v.co.z, 5)) for v in bm.verts if abs(v.co.y - y) < 1e-4 and v.co.x > -1e-4}
    pts = sorted(pts, key=lambda p: -math.atan2(p[1] + .3, max(p[0], 0.0)))
    assert abs(pts[0][0]) < 1e-3 and abs(pts[-1][0]) < 1e-3, "body ring does not start on the centre line"
    return pts
def split_at(p, y):                                         # the body's cut edge gets a point where the new skin leaves it
    for s_ in (1, -1):
        q = Vector((s_*p[0], y, p[1])); best = None
        for e in bm.edges:
            a, b = (v.co for v in e.verts)
            if abs(a.y - y) > 1e-4 or abs(b.y - y) > 1e-4: continue
            d = b - a; t = max(0.0, min(1.0, (q - a).dot(d)/max(d.length_squared, 1e-12))); gap = (a + d*t - q).length
            if best is None or gap < best[0]: best = (gap, e, t)
        gap, e, t = best
        assert gap < 2e-3, f"skin misses the body by {gap:.4f} at {p}"
        near = min(e.verts, key=lambda v: (v.co - q).length)
        if (near.co - q).length < 1e-3: near.co = q
        else: bmesh.utils.edge_split(e, e.verts[0], t)[1].co = q
# the intake's skin and the body are one skin along the fillets' edges, above and below: the edge is drawn into the body's faces, and the
# strip of body that is now behind the skin, down to inside the lip, is taken out
_in = [scoop(MOUTH - .01, 1.0, .06)] + [scoop(y, f, .06 - .02*i/11) for i, (y, f) in enumerate(SCOOP_ROWS) if i]
SEAMS = [([q[0][0] for q in scoops], [q[0][0] for q in _in]), ([q[2][-1] for q in scoops], [q[2][-1] for q in _in])]
_seam_points = {}                                           # side and seam: the edge's points on the body, in order
def join_scoop(s_, low):
    from mathutils.geometry import delaunay_2d_cdt
    _seam, _under = SEAMS[low]; way, on_body = (-1, _up) if low else (1, _down)
    fs = [f for f in bm.faces if way*f.normal.z > .15 and all(.45 < s_*v.co.x < 1.12 and Y_FORE - 1e-4 < v.co.y < 3.9 and (v.co.z < -.55 if low else v.co.z > -.02) for v in f.verts)]
    fs = [f for f in fs if abs(on_body(_bodyT, *f.calc_center_median().xy) - f.calc_center_median().z) < .003]
    ring_ = [(s_*x, y) for x, y, _ in _seam + _under]            # only what the strip can touch: the rest keeps its four-sided faces
    box_ = lambda q, g: (min(a for a, _ in q) - g, max(a for a, _ in q) + g, min(b for _, b in q) - g, max(b for _, b in q) + g)
    spans = [box_(ring_[i:i+2] + ring_[len(_seam) + i:len(_seam) + i + 2], .002) for i in range(len(_seam) - 1)]
    meets = lambda a, b: a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]
    fs = [f for f in fs if any(meets(box_([v.co.xy for v in f.verts], 0), q) for q in spans)]
    vs = list({v for f in fs for v in f.verts}); at = {v: i for i, v in enumerate(vs)}; es = list({e for f in fs for e in f.edges})
    loop = [Vector((s_*x, max(y, Y_FORE), z)) for x, y, z in _seam + _under[::-1]]; n = len(vs)
    co, ed, fa, ov, oe, of = delaunay_2d_cdt([v.co.xy for v in vs] + [p.xy for p in loop], [tuple(at[v] for v in e.verts) for e in es] + [(n + i, n + (i + 1) % len(loop)) for i in range(len(loop))],
        [[at[v] for v in f.verts][::way] for f in fs], 3, 1e-5)          # it wants its faces anticlockwise from above
    def behind(p):                                          # inside the strip
        hit = False
        for a, b in zip(loop, loop[1:] + loop[:1]):
            if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (b.x - a.x)*(p.y - a.y)/(b.y - a.y): hit = not hit
        return hit
    new, on_seam = [], []
    def along(p):                                           # how far along the seam a point lies, or None
        for k in range(len(_seam) - 1):
            a, b = loop[k].xy, loop[k+1].xy; t = (p - a).dot(b - a)/(b - a).length_squared
            if -1e-3 < t < 1 + 1e-3 and (a.lerp(b, t) - p).length < 5e-5: return k + t
    for p, o in zip(co, ov):
        old = next((vs[i] for i in o if i < n), None); k = along(p)
        if old is not None: v = old
        else:
            own = next((loop[i - n] for i in o if n <= i < n + len(_seam)), None)
            v = bm.verts.new(own if own is not None else (p.x, p.y, on_body(_bodyT, p.x, p.y)))
        new.append(v)
        if k is not None: on_seam.append((k, v))
    sharp_ = [any(k < len(es) and not es[k].smooth for k in o) for o in oe]; look = [(f.material_index, f.smooth) for f in fs]
    bmesh.ops.delete(bm, geom=fs, context="FACES_ONLY")
    cut_ = 0
    for f, o in zip(fa, of):
        src_ = [k for k in o if k < len(fs)]
        if not src_: continue
        if behind(sum((co[i] for i in f), Vector((0, 0)))/len(f)): cut_ += 1; continue
        q = bm.faces.new([new[i] for i in f]); q.material_index, q.smooth = look[src_[0]]; q.normal_update()
        if way*q.normal.z < 0: q.normal_flip()
    for (i, j), hard in zip(ed, sharp_):
        e = bm.edges.get((new[i], new[j]))
        if e: e.smooth = not hard
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if e.is_wire], context="EDGES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    _seam_points[s_, low] = [(k, v.co.copy()) for k, v in sorted(on_seam, key=lambda q: q[0]) if v.is_valid]
    print("MESH intake skin joined to the body", ("above", "below")[low] + ": faces under it taken out", cut_, "points along the seam", len(on_seam))
_ct, _cb = _first[1][0], _first[5][-1]
split_at(_ct, Y_FORE); split_at(_cb, Y_FORE)
ring = body_ring(Y_FORE); near = lambda ring, p: min(range(len(ring)), key=lambda i: math.dist(ring[i], p))
_first[0] = ring[:near(ring, _ct)] + [_ct]; _first[6] = [_cb] + ring[near(ring, _cb) + 1:]
# the tail end: the last cross-section gets corners at the exits' sides, then runs on as three prongs that taper to the fins' ends:
# one between the nozzles and one shelf outside each, so every paddle sits between two walls of the body
X_IN, X_OUT = .168, .972
_last = sections[ROWS[-1]]
def corner(run, x):                                         # that run of the outline gets a point at x
    i = next(i for i in range(len(run) - 1) if min(run[i][0], run[i+1][0]) <= x <= max(run[i][0], run[i+1][0]))
    (xa, za), (xb, zb) = run[i], run[i+1]; p = (x, za + (zb - za)*(x - xa)/((xb - xa) or 1))
    run[:] = [q for q in run[:i+1] if abs(q[0] - x) > .004 or q is run[0]] + [p] + [q for q in run[i+1:] if abs(q[0] - x) > .004 or q is run[-1]]
    return p
_c1 = corner(_last[0], X_IN); _c2 = corner(_last[0] if _last[0][-1][0] > X_OUT else _last[1], X_OUT)
_c3 = corner(_last[5], X_OUT); _c4 = corner(_last[6], X_IN)
_rim = [p for k, run in enumerate(_last) for i, p in enumerate(run) if not (k and i == 0)]
_rim = [p for i, p in enumerate(_rim) if i == 0 or p != _rim[i-1]]
i1, i2, i3, i4 = (_rim.index(c) for c in (_c1, _c2, _c3, _c4))
def stitch(faces, a, b):                                    # a, b: lists of points; triangles or quads between them
    if len(a) == len(b):
        faces += [(a[i], a[i+1], b[i+1], b[i]) for i in range(len(a) - 1)]; return
    def frac(p):
        out_ = [0.0]
        for u, v in zip(p, p[1:]): out_.append(out_[-1] + math.dist(u, v))
        return [q/max(out_[-1], 1e-9) for q in out_]
    fa, fb, i, j = frac(a), frac(b), 0, 0
    while i < len(a) - 1 or j < len(b) - 1:
        if j == len(b) - 1 or i < len(a) - 1 and fa[i+1] <= fb[j+1]: faces.append((a[i], a[i+1], b[j])); i += 1
        else: faces.append((a[i], b[j+1], b[j])); j += 1
faces, creases_ = [], []
stations = [(y, [[(x, y, z) for x, z in run] for run in sections[y]]) for y in sorted(sections, reverse=True)]
for (ya, A), (yb, B_) in zip(stations, stations[1:]):
    for a, b in zip(A, B_): stitch(faces, a, b)
    for k in (1, 2, 3, 4, 5, 6): creases_.append((A[k][0], B_[k][0]))
    if yb > .5: creases_.pop()                              # belly.py draws the belly's line a side; here it would be a second one
    creases_.pop(-6 if yb <= .5 else -5)                    # the shoulder flows out of the spine
for A, B_ in zip(scoops, scoops[1:]):
    for a, b in zip(A, B_): stitch(faces, a, b)
    creases_ += [(A[1][0], B_[1][0]), (A[1][N_LOW], B_[1][N_LOW]), (A[2][0], B_[2][0])]
for s_ in (1, -1): join_scoop(s_, 0); join_scoop(s_, 1)
def prong(ring, tip, y1, keep, n=14):                       # ring shrinks onto tip as it runs aft; keep: what is left of it at the end
    rows_ = [[(tip[0] + (x - tip[0])*kx, Y_END + (y1 - Y_END)*t, tip[1] + (z - tip[1])*kz) for x, z in ring]
             for t in (i/n for i in range(n + 1)) for kx, kz in [[1 - (1 - q)*t for q in keep]]]
    for a, b in zip(rows_, rows_[1:]): stitch(faces, a, b)
    return rows_
HOLE = (.196, .944, EXIT_Z - .185, EXIT_Z + .185)
# the divider between the nozzles, level with the fins' ends (owner: flush, not boxy, stealthy): deck and belly run on into it without
# a kink, flat faces slope from a centre panel to a crisp edge down each side, and its thin end has cut corners like the paddles'
_wall = [HOLE[3] + (HOLE[2] - HOLE[3])*i/6 for i in range(7)]
TAIL_W, TAIL_TIP, TAIL_EDGE, TAIL_CUT = .150, .065, .005, .85     # half widths before and after the cut corners, half thickness, the cut
def divider(top, wall, low, n=20):
    zt, zb = top[0][1], low[-1][1]; L = Y_END - FIN_END; rows_ = []
    rise = TAIL_SLOPE*L                                      # the belly's own slope, carried on
    for t in (i/n for i in range(n + 1)):
        zu = zt + (EXIT_Z + TAIL_EDGE - zt)*t**1.6; zd = zb + rise*t + (EXIT_Z - TAIL_EDGE - zb - rise)*t*t
        w = X_IN + (TAIL_W - X_IN)*min(1, t/TAIL_CUT); w += (TAIL_TIP - w)*max(0, (t - TAIL_CUT)/(1 - TAIL_CUT))
        mid = (zu + zd)/2; h = max(0, 1 - t/TAIL_CUT); old = 1 - ease(t/.3)      # the side walls close to one edge where the corners start
        def face(pts, z0, z, x0):                        # flat out to x0, then one slope down to the side's edge
            edge_ = mid + (z - mid)*h + (TAIL_EDGE if z > mid else -TAIL_EDGE)*(1 - h)
            return [(x*w/X_IN, z + (q - z0)*old + (edge_ - z)*max(0.0, (x - x0)/(X_IN - x0))) for x, q in pts]
        up_, dn_ = face(top, zt, zu, top[_ip][0]), face(low, zb, zd, low[_iq][0])
        side = [(w, up_[-1][1] + (dn_[0][1] - up_[-1][1])*(z - top[-1][1])/(low[0][1] - top[-1][1])) for x, z in wall]
        rows_.append([(x, Y_END - L*t, z) for x, z in up_ + side + dn_])
    for a, b in zip(rows_, rows_[1:]): stitch(faces, a, b)
    return rows_
_low = _rim[i4:]; _ip, _iq = (min(range(1, len(r) - 1), key=lambda i: abs(r[i][0] - .09)) for r in (_rim[:i1+1], _low))
_mid = divider(_rim[:i1+1], [(X_IN, z) for z in _wall], _low)
_side = prong(_rim[i2:i3+1] + [_rim[i2]], (1.20, plane(1.20)), -8.72, (.14, .14))
faces += [tuple(_mid[-1]), tuple(_side[-1][:-1])]
for rows_, ks in ((_mid, (_ip, i1, i1 + 8, i1 + 8 + _iq)), (_side, (0, i3 - i2))):
    creases_ += [(a[k], b[k]) for a, b in zip(rows_, rows_[1:]) for k in ks]
at_end = lambda p: (p[0], Y_END, p[1])                      # the wall round each engine's exit
for run, z in ((_rim[i1:i2+1], HOLE[3]), (_rim[i3:i4+1], HOLE[2])):
    faces += [(at_end(a), at_end(b), (b[0], Y_END, z), (a[0], Y_END, z)) for a, b in zip(run, run[1:])]
faces += [((a, Y_END, HOLE[2]), (b, Y_END, HOLE[2]), (b, Y_END, HOLE[3]), (a, Y_END, HOLE[3])) for a, b in ((HOLE[1], X_OUT),)]
faces.append(tuple([(X_IN, Y_END, z) for z in _wall[::-1]] + [(HOLE[0], Y_END, HOLE[3]), (HOLE[0], Y_END, HOLE[2])]))
index = {}
def vert(p, s_):
    q = (round(s_*p[0], 5) + 0.0, round(p[1], 5), round(p[2], 5))
    if q not in index: index[q] = bm.verts.new(q)
    return index[q]
for s_ in (1, -1):
    for f in faces:
        vs = []
        for p in (f if s_ > 0 else f[::-1]):
            v = vert(p, s_)
            if v not in vs: vs.append(v)
        if len(vs) > 2 and not bm.faces.get(vs): bm.faces.new(vs)
    for a, b in creases_:
        e = bm.edges.get((vert(a, s_), vert(b, s_))) if vert(a, s_) is not vert(b, s_) else None
        if e: e.smooth = False
for (s_, low), points in _seam_points.items():              # the intake's edge gets the points it lacks, then the two are one
    ends_ = [vert(p, s_) for p in SEAMS[low][0]]
    for k, (a, b) in enumerate(zip(ends_, ends_[1:])):
        for q, p in points:
            if not k + 1e-3 < q < k + 1 - 1e-3: continue
            e = bm.edges.get((a, b)); d = b.co - a.co; a = bmesh.utils.edge_split(e, a, min(max((p - a.co).dot(d)/d.length_squared, .01), .99))[1]; a.co = p
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if any((v.co - p).length < 3e-4 for _, p in points)], dist=3e-4)
bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.y - Y_FORE) < 1e-3], dist=1.5e-4)
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
inner = lambda e: all(abs(v.co.y - Y_FORE) < 1e-3 and _cb[1] - .01 < v.co.z < _ct[1] + .01 and abs(v.co.x) > .6 for v in e.verts)
opened = [e for e in bm.edges if e.is_boundary and all(Y_END + 1e-3 < v.co.y <= Y_FORE + 1e-3 or v.co.y < Y_END - 1e-3 for v in e.verts) and not inner(e)]
print("MESH skin faces", len(faces)*2, "open edges at the welds", len(opened), "edges shared by 3 faces",
      sum(1 for e in bm.edges if len(e.link_faces) > 2 and not all(abs(v.co.y - Y_FORE) < 1e-3 for v in e.verts)))
for e in opened[:12]: print("OPEN", [tuple(round(c, 3) for c in v.co) for v in e.verts])
bm.normal_update()
for e in bm.edges:                                          # the corners round the exits
    if len(e.link_faces) != 2 or min(v.co.y for v in e.verts) > Y_END + 1e-3: continue
    across = all(abs(v.co.y - Y_END) < 1e-3 for v in e.verts)   # where the ends' straight cuts start: a crisp line, not a smudge
    if e.calc_face_angle() > math.radians(6 if across else 35): e.smooth = False
bm.to_mesh(body.data); bm.free()

# the lip and the duct, both ending on the body's side
def duct_wall(y, a, b, n=10):                               # the body's side between two heights, seen from outside
    out_ = []
    for i in range(n + 1):
        z = a[1] + (b[1] - a[1])*i/n; h = _bodyT.ray_cast(Vector((2.5, y, z)), Vector((-1, 0, 0)))[0]
        out_.append((h.x, y, z) if 0 < i < n and h else (a[0], y, a[1]) if i == 0 else (b[0], y, b[1]))
    return out_
for s_ in (1, -1):
    flat_list = lambda parts: [(s_*x, y, z) for run in parts for x, y, z in run]
    def sheet(name, rows_, m, sharp=25, cap=False):
        v = [p for r in rows_ for p in r]; n = len(rows_[0])
        f = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(len(rows_) - 1) for j in range(n - 1)]
        if cap: f.append(tuple(range((len(rows_) - 1)*n, len(rows_)*n)))
        return mesh(name, v, f, m, sharp)
    mouth_, lip_, back_ = scoop(MOUTH, 1.0), scoop(MOUTH - .01, 1.0, .06), scoop(Y_FORE, 0.0, .08)
    # where the lip runs out in its upper fillet its front face drops straight onto the body, so it tapers off without a break
    drop = lambda p, q: (p[0], p[1] - .003, _down(_bodyT, p[0], p[1] - .003) - .004) if p[0] < lip_[0][0][0] else q
    foot_ = [[drop(p, q) for p, q in zip(mouth_[0], lip_[0])], *lip_[1:]]
    sheet(f"lip{s_}", [flat_list(mouth_), flat_list(foot_)], TRIM)
    sheet(f"throat{s_}", [flat_list(lip_), flat_list(back_)], DARK)
    end_ = scoop(2.3, 0.0, .10)
    loops = []
    for part, y in ((back_, Y_FORE), (end_, 2.3)):
        a, b = part[0][0], part[2][-1]; loops.append(flat_list(part) + [(s_*x, y, z) for x, y, z in duct_wall(y, (b[0], b[2]), (a[0], a[2]))])
    sheet(f"throat_back{s_}", loops, DARK, cap=True)
# the engine casings stay inside the skin
_new = tree(body)
for s_ in (1, -1):
    for v in scene.collection.objects[f"nacelle{s_}"].data.vertices:
        v.co.y = max(v.co.y, Y_END + .006); lo, hi = _up(_new, v.co.x, v.co.y), _down(_new, v.co.x, v.co.y)
        if lo is None or hi is None: continue
        room = .13 if .62 < abs(v.co.x) and -7.45 < v.co.y < -6.55 else .012
        if v.co.y > -6.55: lo = max(lo, -.42)                # and above the rear bay's roof
        v.co.z = min(max(v.co.z, lo + room), hi - .012)

# the skin ahead of the fin plinths (owner, 2026-12-30: ripples, then a crease beside the hatch): the shelf dives to the fin's seat within
# half a metre and flattens out again. Between the hatch, the wing root and the plinth its heights are laid anew as one bent
# sheet, stiffest fore and aft, that leaves the skin around it level and without a step
def _fair(x0, x1, y0, y1, stiff=(1.0, .5, .12), hold=1e-5, name="ahead of the plinths", fade=0):      # fade: over how long a stretch it runs out at the front
    import numpy as np
    me = body.data; t_ = tree(body); d = .03
    nx, ny = round((x1 - x0)/d) + 5, round((y1 - y0)/d) + 5            # two rows of the old skin all round
    at = lambda i, j: (x0 + (i - 2)*d, y0 + (j - 2)*d)
    z0 = np.zeros((nx, ny)); free = np.zeros((nx, ny), bool); on = np.zeros((nx, ny), bool)
    for i in range(nx):
        for j in range(ny):
            x, y = at(i, j); z = _down(t_, x, y); inside = y > trail_y(x) + .10
            on[i, j] = z is not None and y > trail_y(x) + .02; z0[i, j] = z if on[i, j] else 0
            free[i, j] = on[i, j] and inside and 2 <= i < nx - 2 and 2 <= j < ny - 2
    rise = _bent(z0, free, on, stiff, hold)
    if fade: rise *= np.array([ease((y1 - y0 - (j - 2)*d)/fade) for j in range(ny)])
    most = 0
    for v in me.vertices:
        x, y, z = abs(v.co.x), v.co.y, v.co.z; p, q = (x - x0)/d + 2, (y - y0)/d + 2; i, j = math.floor(p), math.floor(q)
        if not (0 <= i < nx - 1 and 0 <= j < ny - 1) or y < trail_y(x) + .02: continue
        top = _down(t_, v.co.x, y)
        if top is None or top - z > .004: continue           # the upper skin only
        p -= i; q -= j; r = rise[i, j]*(1-p)*(1-q) + rise[i+1, j]*p*(1-q) + rise[i, j+1]*(1-p)*q + rise[i+1, j+1]*p*q
        v.co.z = z + r; most = max(most, abs(r))
    me.update(); print("MESH skin %s laid anew, moved at most %.0f mm" % (name, 1000*most))
_fair(.98, 2.0, -7.0, -4.1, (1.0, .6, .3), 1e-6)

# the all-moving V fins: a straight root, the lower front corner cut at 45 degrees, standing just off the skin that rises to meet it
def _fin_at(u):                                             # leading, trailing (final y) and thickness scale at u
    a, b = next(((a, b) for a, b in zip(K, K[1:]) if u <= b[0]), (K[-2], K[-1])); t = (u - a[0])/(b[0] - a[0])
    le, te, k = (a[i] + (b[i] - a[i])*t for i in (1, 2, 3)); return S(le), S(te), k
def _cut_y(u): return FIN_CUT_Y + (u - FIN_ROOT)
_u0, _u1 = FIN_ROOT, 1.5                                    # where the cut meets the leading edge
for _ in range(40):
    _um = (_u0 + _u1)/2
    if _cut_y(_um) < _fin_at(_um)[0]: _u0 = _um
    else: _u1 = _um
_us = sorted([FIN_ROOT, _u0] + [u for a, b in zip(K, K[1:]) for i in range(1, 13) for u in [a[0] + (b[0] - a[0])*i/12] if u > FIN_ROOT + .02 and abs(u - _u0) > .02])
_fin = [(u, min(_fin_at(u)[0], _cut_y(u)), *_fin_at(u)[1:]) for u in _us]
_new = tree(body)
for s_ in (1, -1):
    def place(u, y, h, s=s_): return (s*(1.38 + u*ALONG[0] - h*ALONG[1]), y, .12 + u*ALONG[1] + h*ALONG[0])
    surface(f"vfin{s_}", _fin, .13, SKIN, place)
# under each fin the body's own skin swells up to just below the root (owner, 2026-12-30: no boxy support). The swelling is as wide as the
# fin is thick, so the one runs on into the other, and spreads into the skin in a hollow curve on both sides. In front it carries the shoulder's
# line on, behind it narrows with the tail. Nothing rises above the root's own plane, which the fin turns in, so it swings clear
_up_root = FIN_ROOT - .006
_half_at = lambda y: .13*K[0][3]*foil(min(1.0, max(0.0, (_fin[0][1] - y)/(_fin[0][1] - _fin[0][2]))))/2      # half the fin's thickness at its root
_out_to = _table([(-8.72, .012), (-8.53, .085), (-8.36, .135), (-8.19, .19), (-7.9, .225), (-7.0, .235), (-6.3, .25), (-5.5, .32)])       # how far it spreads,
_in_to = _table([(-8.72, .012), (-8.53, .06), (-8.36, .095), (-8.19, .13), (-8.07, .165), (-7.3, .30), (-6.6, .38), (-5.5, .38)])                      # outboard and inboard
def swell(y, h):                                            # 1 right under the fin, 0 where the skin stays as it is
    core = sum((7 - abs(i))*_half_at(y + .06*i) for i in range(-6, 7))/49 + .004     # the fin's blunt nose would show as a pimple
    reach = max(_in_to(y) if h > 0 else _out_to(y), core + .005); q = min(1.0, max(0.0, (abs(h) - core)/(reach - core)))
    return (1 - q)**2*(1 + (2 - 1.4*ease((-6.0 - y)/.8))*q)*ease((-5.55 - y)/.6)*ease((y + 8.72)/.32)     # a round crest ahead of the fin
bm = bmesh.new(); bm.from_mesh(body.data); bm.normal_update()
for s_ in (1, -1):
    way = Vector((s_*ALONG[0], 0, ALONG[1])); side = Vector((-s_*ALONG[1], 0, ALONG[0])); mid = Vector((s_*1.38, 0, .12))
    uh = lambda p: ((p - mid).dot(way), (p - mid).dot(side))
    def under_fin(f):
        c = f.calc_center_median(); u, h = uh(c)
        if not (-8.8 < c.y < -5.3 and s_*c.x > .6): return False
        hit = _new.ray_cast(c + way*.6, -way)[0]; return hit is not None and (hit - c).length < .012 and -8.73 < c.y < -5.4 and s_*c.x > .7 and -.34 < h < .44 and -.9 < u < .1 and f.normal.dot(way) > .05
    # the skin it grows from, without the shelf's corner and the step down to the deck: they would show through as dents
    H0, W0, D0 = -.42, -8.90, .03; low_ = np.full((34, 124), np.nan)
    for i in range(34):
        for j in range(124):
            hit = _new.ray_cast(mid + side*(H0 + D0*i) + way*.5 + Vector((0, W0 + D0*j, 0)), -way)[0]
            if hit is not None and uh(hit)[0] > -.7: low_[i, j] = uh(hit)[0]
    has = (~np.isnan(low_)).astype(float); low_ = np.nan_to_num(low_)
    for ax, sig in ((0, .055), (1, .09)):
        g = np.exp(-.5*(np.arange(-9, 10)*D0/sig)**2); f_ = lambda a: np.apply_along_axis(lambda r: np.convolve(r, g, "same"), ax, a); low_, has = f_(low_), f_(has)
    low_ /= np.maximum(has, 1e-9)
    fs = [f for f in bm.faces if under_fin(f)]
    for co, no in [(mid + side*(.025*i), side) for i in range(-12, 17)] + [(Vector((0, -5.5 - .05*i, 0)), Vector((0, 1, 0))) for i in range(65)]:
        cut_ = bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no, dist=1e-4)
        fs = [g for g in cut_["geom"] if isinstance(g, bmesh.types.BMFace)]
    most, raised = 0, set()
    for v in {v for f in fs for v in f.verts}:
        u, h = uh(v.co); w = swell(v.co.y, h)
        if w <= 0 or u >= _up_root: continue
        base = u + (_cubic(low_, (h - H0)/D0, (v.co.y - W0)/D0) - u)*ease(w/.3); rise = min(base + (_up_root - base)*w, _up_root) - u
        if abs(rise) > 1e-5: v.co += way*rise; most = max(most, rise); raised.add(v)
    for e in {e for v in raised for e in v.link_edges}:
        if e.calc_face_angle(9) < math.radians(50 if any(v in raised for v in e.verts) else 10): e.smooth = True
    bm.normal_update()
    for e in bm.edges:                                      # old creases of the seat that now lie on the swelling
        c = (e.verts[0].co + e.verts[1].co)/2
        if e.smooth or len(e.link_faces) != 2 or not (-8.72 < c.y < -5.5 and s_*c.x > .8): continue
        u, h = uh(c)
        if -_out_to(c.y) + .01 < h < _in_to(c.y) + .01 and -.5 < u and all(f.normal.dot(way) > .2 for f in e.link_faces) and e.calc_face_angle(9) < math.radians(35): e.smooth = True
    print("MESH skin under the fin raised by at most %.0f mm, points %d" % (1000*most, len(raised)))
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=[e for e in bm.edges if e.calc_length() < 1e-5])
bm.to_mesh(body.data); bm.free(); _new = tree(body)

# the 27 mm cannon, 540 rounds: a slim fairing drawn out of the skin on the right shoulder, the muzzle set back in its front, like the
# Revoker's (owner, 2026-12-26). The barrel is level and parallel to the centre line, so it shoots where the nose points
GUN_X, GUN_Z, GUN_TOP, GUN_W, GUN_AFT, GUN_FORE = 1.07, .250, .335, .15, 1.0, 3.32
def gun_shape(x, y, z):                                     # the skin's height with the fairing on it
    q = min(1.0, abs(x - GUN_X)/GUN_W)
    return z + max(0.0, GUN_TOP - z)*(1 - q*q)**1.5*ease((y - GUN_AFT)/1.1)*ease((GUN_FORE + .10 - y)/.12)
bm = bmesh.new(); bm.from_mesh(body.data)
on_skin = lambda p: abs((_down(_new, p.x, p.y) or -9) - p.z) < .006
def near_gun(f):
    c = f.calc_center_median(); r = max((v.co.xy - c.xy).length for v in f.verts)
    return abs(c.x - GUN_X) < GUN_W + r and GUN_AFT - r < c.y < GUN_FORE + .1 + r and c.z > -.05 and f.normal.z > .1 and on_skin(c)
def slice_(fs, co, no): bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
for i in range(-9, 10): slice_([f for f in bm.faces if near_gun(f)], (GUN_X + GUN_W*i/9, 0, 0), (1, 0, 0))
for y in [GUN_AFT + .06*i for i in range(38)] + [GUN_FORE - .02 + .012*i for i in range(11)]: slice_([f for f in bm.faces if near_gun(f)], (0, y, 0), (0, 1, 0))
for v in [v for v in bm.verts if abs(v.co.x - GUN_X) < GUN_W and GUN_AFT < v.co.y < GUN_FORE + .1 and on_skin(v.co)]:
    v.co.z = gun_shape(v.co.x, v.co.y, v.co.z)
    for e in v.link_edges: e.smooth = True
BORE = .046
front_ = lambda f: GUN_FORE - .03 < f.calc_center_median().y < GUN_FORE + .1 and abs(f.calc_center_median().x - GUN_X) < .1 and f.calc_center_median().z > GUN_Z - .09
ring_ = [(math.cos(2*math.pi*(i + .5)/16), math.sin(2*math.pi*(i + .5)/16)) for i in range(16)]
for c, q in ring_: slice_([f for f in bm.faces if front_(f)], (GUN_X + BORE*c, 0, GUN_Z + BORE*q), (c, 0, q))
bm.normal_update()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if front_(f) and all((f.calc_center_median().x - GUN_X)*c + (f.calc_center_median().z - GUN_Z)*q < BORE for c, q in ring_)], context="FACES")
_port = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x - GUN_X) < .06 and GUN_FORE - .05 < v.co.y < GUN_FORE + .12 and v.co.z > .18 for v in e.verts)]
print("MESH gun port edges", len(_port))
pv = [tuple(v.co) for e in _port for v in e.verts]
mesh("gun_port", pv + [(x, GUN_FORE - .45, z) for x, _, z in pv], [(i, i+1, i+1+len(pv), i+len(pv)) for i in range(0, len(pv), 2)], INSIDE)
bm.to_mesh(body.data); bm.free()
grid("gun_muzzle", [[(GUN_X + r*math.cos(math.pi*i/8), y, GUN_Z + r*math.sin(math.pi*i/8)) for i in range(16)] for y, r in ((GUN_FORE - .44, .030), (GUN_FORE - .02, .030), (GUN_FORE - .02, .019), (GUN_FORE - .3, .019))], METAL)
