# The wing's planform and thickness, tips at +-6.0 m; skin.py builds the wing root and the wings from them.
def lerp(x, pts):
    if x <= pts[0][0]: return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b: return p + (q-p)*(x-a)/(b-a)
    return pts[-1][1]
# planform between the F-22, F-15 and VT-7: short strake, ~38 deg leading edge, gentle forward-swept trailing edge
# (span, y) in final, already stretched coordinates
LE = [(1.2, 1.4), (2.1, -.05), (5.8, -2.95), (6.0, -3.25)]
TE = [(0, -6.0), (1.9, -6.0), (5.8, -4.65), (6.0, -4.5)]
def smooth(u, pts, d=0.16): return sum(lerp(u + d*k/4, pts) for k in range(-4, 5))/9
thick = [(0, .30), (1.2, .40), (1.8, .34), (2.8, .20), (4.5, .12), (6.0, .05)]
def ramp(x, a, b): t = min(1.0, max(0.0, (x - a)/(b - a))); return t*t*(3 - 2*t)
BULGE = 0.27                             # half depth of the wing root where the main gear folds
def flat(x, a, b): return min(1.0, max(0.0, (x - a)/(b - a)))     # straight ramp: a flat face, not a dome
wings = []                               # built in skin.py, which shapes the wing root and the wing together
