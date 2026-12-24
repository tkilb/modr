# One watertight blended wing per side: nose strake -> Ifrit-style planform, tips at +-6.0 m.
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
u0 = 1.2
us = sorted(set([round(u0 + i*(6.0-u0)/90, 3) for i in range(91)] + [2.1, 5.8]))
def ramp(x, a, b): t = min(1.0, max(0.0, (x - a)/(b - a))); return t*t*(3 - 2*t)
BULGE = 0.27                             # half depth of the wing root where the main gear folds
def flat(x, a, b): return min(1.0, max(0.0, (x - a)/(b - a)))     # straight ramp: a flat face, not a dome
def gear_room(u, y): return BULGE * (1 - flat(u, 1.9, 3.3)) * flat(y, -6.0, -5.55) * (1 - flat(y, -3.6, -1.0))
def mid_z(u, y): return -0.12 - 0.02*max(u-1.8, 0)
wings = []
for s in (1, -1):
    rings = []
    for u in us:
        le, te = (smooth(u, LE) if u < 5.75 else lerp(u, LE)), lerp(u, TE)
        ts = [(1-math.cos(math.pi*i/48))/2 for i in range(49)]
        def pt(t, side):
            y = le + (te-le)*t
            return (s*u, y, mid_z(u, y) + side*max(lerp(u, thick)*foil(t)/2, gear_room(u, y)))
        rings.append([pt(t, 1) for t in ts] + [pt(t, -1) for t in ts[-2:0:-1]])
    wings.append(grid(f"wing{'R' if s > 0 else 'L'}", rings, SKIN))
for o in wings:
    bm = bmesh.new(); bm.from_mesh(o.data)
    print("MESH", o.name, "open edges", sum(1 for e in bm.edges if not e.is_manifold), "faces", len(bm.faces)); bm.free()
