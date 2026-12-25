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

# Vagrant-style intakes: a boxy duct standing off the body, raked mouth, flat sides, a sharp shelf on top
# intakes grown out of the body (as on the F-35): the inner side is buried in the fuselage, the top face runs off it
# to an outer edge that carries the nose chine aft. Station: y, peak (x, z), outer point (x, z), lower corner (x, z).
BURIED = .80
def intake(y, xp, zp, xo, zo, xl, zl, s, rake=0.0, inset=0.0):
    c = [(xp-.3*inset, zp-inset), (xo-1.6*inset, zo), (xl-inset, zl+inset), (BURIED, zl+inset), (BURIED, zp-inset)]
    lead = [.0, .38, .10, -.22, -.22]                         # the outer point leads the mouth
    pts, rk = _poly(c, [16, 14, 14, 6, 10]), _poly([(v, 0) for v in lead], [16, 14, 14, 6, 10])
    return [(s*x, y + rake*r[0], z) for (x, z), r in zip(pts, rk)]
for s in (1, -1):
    mouth = (3.7, 1.09, .03, 1.63, -.23, 1.45, -.67)
    D = [mouth, (3.0, 1.10, .13, 1.67, -.22, 1.50, -.72), (1.9, 1.08, .19, 1.69, -.20, 1.54, -.76),
         (0.8, 1.05, .20, 1.66, -.18, 1.54, -.77), (-0.85, 1.05, .14, 1.64, -.15, 1.52, -.74), (-2.0, 1.00, .02, 1.34, -.13, 1.16, -.50)]
    rings = [intake(*d, s, rake=max(0, 1-i/14)) for i, d in enumerate(spline(D, 10))]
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
