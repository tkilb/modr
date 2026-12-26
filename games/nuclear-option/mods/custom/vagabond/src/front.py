# Front end: faceted chined nose, two Vagrant-style side intakes, no central intake.
def section(y, w, top, bot, z, pu=1.7, pl=2.2, n=48):
    pts = []
    for i in range(n+1):
        c = math.cos(math.pi*i/n); pts.append((w*c, y, z + top*max(0, 1-abs(c)**pu)**0.95))
    for i in range(1, n):
        c = -math.cos(math.pi*i/n); pts.append((w*c, y, z - bot*max(0, 1-abs(c)**pl)**0.7))
    return pts
front = []
# The canopy is the Vortex's own, single seat. It is in `core`, so it is left out of the in-game mesh: there the
# game supplies it (unity/Editor/VagabondMod.cs, which places it to match). Lowered and tipped to seat on our nose.
CANOPY_DROP, CANOPY_TILT, CANOPY_AT = .211, .017, 4.76        # drop at y = CANOPY_AT, extra drop per metre forward
for p in stock("smallfighter1"):
    if p["name"] in ("canopy", "canopyFrame"):
        v = [(x, y, z - CANOPY_DROP - CANOPY_TILT*(y - CANOPY_AT)) for x, y, z in p["v"]]
        # prouder, with a shorter and steeper windscreen (owner, 2026-12-26); the frame's lower edge stays put
        v = [(x, 5.0 + (y - 5.0)*.86 if y > 5.0 else y, z + .10*max(0.0, min(1.0, (z + .05)/.5))) for x, y, z in v]
        core[p["name"]] = mesh(p["name"], v, p["f"], GLASS if p["name"] == "canopy" else TRIM)

def _poly(corners, steps):                             # points along a closed outline, a fixed number per edge
    out = []
    for (p, q), k in zip(zip(corners, corners[1:] + corners[:1]), steps):
        out += [(p[0] + (q[0]-p[0])*i/k, p[1] + (q[1]-p[1])*i/k) for i in range(k)]
    return out
def facet(y, w, top, bot, z):                          # stealth section: flat faces, one hard chine, softly rounded elsewhere
    pts = _poly([(w, 0), (.42*w, .82*top), (0, top), (-.42*w, .82*top), (-w, 0), (-.72*w, -.92*bot), (0, -bot), (.72*w, -.92*bot)],
                [18, 6, 6, 18, 14, 10, 10, 14])
    n = len(pts)
    for _ in range(3):
        pts = [p if i in (0, 48) else tuple((pts[i-1][k] + 2*p[k] + pts[(i+1) % n][k])/4 for k in (0, 1)) for i, p in enumerate(pts)]
    return [(x, y, z + h) for x, h in pts]

# F-35 style intakes (owner approved the wires, 2026-12-26): no slot against the body, a bump ahead of the mouth
# (build.py), a raked mouth and one canted side that widens along the chine and tapers to the tail. Stations in final
# coordinates: y, inner top (x, z), outer chine (x, z), lower corner (x, z), inner bottom (x, z).
BURIED = .80
INTAKE = [(3.7, 1.00, .16, 1.58, -.06, 1.34, -.74, .92, -.86), (2.6, 1.05, .30, 1.68, -.08, 1.45, -.84, .92, -.98),
          (1.0, 1.05, .32, 1.70, -.10, 1.47, -.88, .92, -1.05), (-1.5, 1.05, .26, 1.61, -.12, 1.39, -.84, .90, -1.02),
          (-3.0, 1.00, .12, 1.30, -.14, 1.13, -.66, .85, -.90), (-3.9, .95, .05, 1.19, -.15, 1.07, -.55, .80, -.75),
          (-4.6, .90, .00, 1.10, -.15, 1.00, -.45, .80, -.62)]
def unstretched(y):                                       # build.py stretches the airframe after this file runs
    return y if y >= 1.4 else y + 2.6 if y <= -4.6 else 1.4 - (1.4 - y)*3.4/6.0
def intake(y, xp, zp, xo, zo, xl, zl, xb, zb, s, rake=0.0, inset=0.0):
    c = [(xp-.3*inset, zp-inset), (xo-1.6*inset, zo), (xl-inset, zl+inset), (xb, zb+inset), (BURIED, zb+inset), (BURIED, zp-inset)]
    lead, n = [-.15, .40, -.30, -.45, -.45, -.15], [14, 16, 10, 4, 10, 6]     # the chine corner leads the mouth
    pts, rk = _poly(c, n), _poly([(v, 0) for v in lead], n)
    return [(s*x, unstretched(y + rake*r[0]), z) for (x, z), r in zip(pts, rk)]
for s in (1, -1):
    mouth = INTAKE[0]
    rings = [intake(*d, s, rake=max(0, 1-i/10)) for i, d in enumerate(spline(INTAKE, 10))]
    front.append(grid(f"cheek{s}", rings, SKIN, caps=(False, True), sharp=25))
    lip = intake(*mouth, s, 1.0); inner = intake(3.69, *mouth[1:], s, 1.0, .06); back = intake(2.5, *mouth[1:], s, .3, .10)
    front.append(grid(f"lip{s}", [lip, inner], TRIM, caps=(False, False), sharp=25))
    front.append(grid(f"throat{s}", [inner, back], DARK, caps=(False, True), sharp=25))

def chine_strip(keys, lip=None):
    for s in (1, -1):
        pts = [(s*(k[1]+0.006), k[0], k[4]) for k in keys]
        if lip: pts.append((s*(lip[0]+0.006), lip[1], lip[2]))
        cu = bpy.data.curves.new("chine", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.012
        sp = cu.splines.new("POLY"); sp.points.add(len(pts)-1)
        for q, c in zip(sp.points, pts): q.co = (*c, 1)
        cu.materials.append(GLOW); scene.collection.objects.link(bpy.data.objects.new("chine", cu))
