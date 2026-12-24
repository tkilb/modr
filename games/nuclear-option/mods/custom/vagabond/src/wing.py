# One watertight blended wing per side: nose strake -> Ifrit-style planform, tips at +-6.55 m.
def lerp(x, pts):
    if x <= pts[0][0]: return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b: return p + (q-p)*(x-a)/(b-a)
    return pts[-1][1]
# leading edge as (span, y): starts at the intake shoulder instead of running up the nose
LE = [(1.2, 3.0), (1.6, 2.3), (2.1, 1.72), (2.75, 1.25), (6.35, -1.12), (6.55, -1.4)]
TE = [(0, -3.55), (1.8, -3.65), (2.75, -4.2), (6.35, -2.65), (6.55, -2.5)]
def smooth(u, pts, d=0.16): return sum(lerp(u + d*k/4, pts) for k in range(-4, 5))/9
thick = [(0, .30), (1.2, .40), (1.8, .34), (2.8, .20), (4.5, .12), (6.55, .05)]
u0 = 1.2
us = sorted(set([round(u0 + i*(6.55-u0)/90, 3) for i in range(91)] + [2.75, 6.35]))
def mid_z(u, y): return -0.12 - 0.02*max(u-1.8, 0)
wings = []
for s in (1, -1):
    rings = []
    for u in us:
        le, te = (smooth(u, LE) if u < 6.3 else lerp(u, LE)), lerp(u, TE)
        ts = [(1-math.cos(math.pi*i/48))/2 for i in range(49)]
        def pt(t, side):
            y = le + (te-le)*t
            return (s*u, y, mid_z(u, y) + side*lerp(u, thick)*foil(t)/2)
        rings.append([pt(t, 1) for t in ts] + [pt(t, -1) for t in ts[-2:0:-1]])
    wings.append(grid(f"wing{'R' if s > 0 else 'L'}", rings, SKIN))
for o in wings:
    bm = bmesh.new(); bm.from_mesh(o.data)
    print("MESH", o.name, "open edges", sum(1 for e in bm.edges if not e.is_manifold), "faces", len(bm.faces)); bm.free()
