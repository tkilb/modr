# F-35-style front: slim chined nose, two cheek intakes with bumps, flat belly, no central intake.
def section(y, w, top, bot, z, pu=1.7, pl=2.2, n=48):
    pts = []
    for i in range(n+1):
        c = math.cos(math.pi*i/n); pts.append((w*c, y, z + top*max(0, 1-abs(c)**pu)**0.95))
    for i in range(1, n):
        c = -math.cos(math.pi*i/n); pts.append((w*c, y, z - bot*max(0, 1-abs(c)**pl)**0.7))
    return pts
front = []
# one-piece bubble canopy, sunk into the nose: (y, half width, height, base z)
C = [(6.35, .02, .01, .0), (5.8, .36, .24, -.01), (5.0, .52, .46, .16), (4.2, .52, .53, .25), (3.5, .38, .36, .50), (3.0, .05, .04, .68)]
front.append(grid("glass", [section(y, w, t, .12, z, 2.2) for y, w, t, z in spline(C)], GLASS, sharp=60))

def duct(y, x, z, hw, hh, s, rake=0.0, n=64):
    out = []
    for i in range(n):
        a = 2*math.pi*i/n; ca, sa = math.cos(a), math.sin(a)
        dx = hw*math.copysign(abs(ca)**0.45, ca); dz = hh*math.copysign(abs(sa)**0.45, sa)
        out.append((s*(x+dx+0.16*dz), y + rake*(dz/hh) - rake*0.45*(dx/hw), z+dz))
    return out
for s in (1, -1):
    mouth = (3.7, 1.14, -.30, .36, .43)
    D = [mouth, (3.0, 1.17, -.31, .43, .49), (1.9, 1.17, -.31, .45, .49), (0.8, 1.10, -.29, .39, .43), (-0.5, .92, -.22, .20, .24)]
    rings = [duct(*d, s, rake=0.32*max(0, 1-i/14)) for i, d in enumerate(spline(D, 10))]
    front.append(grid(f"cheek{s}", rings, SKIN, caps=(False, True)))
    lip = duct(*mouth, s, .32); inner = duct(3.69, 1.14, -.30, .29, .35, s, .32); back = duct(2.6, 1.08, -.30, .23, .27, s, .1)
    front.append(grid(f"lip{s}", [lip, inner], TRIM, caps=(False, False)))
    front.append(grid(f"throat{s}", [inner, back], DARK, caps=(False, True)))
    bump = []                                               # diverterless intake bump ahead of the lip
    for i in range(1, 20):
        t = i/20; y = 5.3 - 1.85*t; r = math.sin(math.pi*t)**1.3
        bump.append([(s*(0.85 + 0.17*r*math.cos(2*math.pi*j/32)), y, -0.30 + 0.30*r*math.sin(2*math.pi*j/32)) for j in range(32)])
    front.append(grid(f"bump{s}", bump, SKIN))
def chine_strip(keys):
    for s in (1, -1):
        pts = [(s*(k[1]+0.006), k[0], k[4]) for k in keys]
        cu = bpy.data.curves.new("chine", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.012
        sp = cu.splines.new("POLY"); sp.points.add(len(pts)-1)
        for q, c in zip(sp.points, pts): q.co = (*c, 1)
        cu.materials.append(GLOW); scene.collection.objects.link(bpy.data.objects.new("chine", cu))
