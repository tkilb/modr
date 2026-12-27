# Round 2 wires (PLAN_REAR_VTOL.md): big belly vents, three ways to shut the nozzles (N1 to N3), roll vents under the wings.
# Never saves the model. Builds on tools/rear_mockup.py's option C.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/rear_mockup2.py
# Writes out/mockup/rear_{n1,n2,n3,shut,wing}.svg and .png, and prints CLIP lines for the whole movement.
import os
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rear_mockup.py")).read()
exec(_src[:_src.index("# ---- does it clip?")])
exec(_src[_src.index("# ---- drawing"):_src.index("VIEWS = (")])

# ---- the duct inside (new: the model has none ahead of y -7.63) and the shaft down to the vent
DX0, DX1, TOP, FLOOR, D0, D1, F0, F1 = .23, .91, -.13, -.45, -6.38, -8.12, -6.72, -7.80      # D: duct ends, F: opening in its floor
def quad(*p): return Part([Vector(q) for q in p], [tuple(range(len(p)))], "fix")
def flat(x0, x1, y0, y1, z): return quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
duct = [flat(DX0, DX1, D1, D0, TOP), flat(DX0, DX1, F0, D0, FLOOR), flat(DX0, DX1, D1, F1, FLOOR)] + \
       [quad((x, D0, TOP), (x, D1, TOP), (x, D1, FLOOR), (x, D0, FLOOR)) for x in (DX0 - .004, DX1 + .004)]
duct2 = [flat(DX0, DX1, F1, D0, TOP), duct[1]] + duct[3:]        # N2: the last 32 cm is open top and bottom, where the shutters stow
def duct_for(key): return duct2 if key == "n2" else duct
XM = (VX0 + VX1)/2
low_ring = [Vector((x, y, under(x, y) + .012)) for x, y in ((VX0, AFT[0]), (XM, AFT[1]), (VX1, AFT[0]), (VX1, FORE[0]), (XM, FORE[1]), (VX0, FORE[0]))]
top_ring = [Vector((x, y, FLOOR - .004)) for x, y in ((DX0, F1), (XM, F1), (DX1, F1), (DX1, F0), (XM, F0), (DX0, F0))]
shaft = loft([top_ring, low_ring], "fix")

# ---- vent: doors as in C, and vanes that lie flat behind them and stand up as they open
def vane2(y):
    xs = [VX0 + .035 + i*(VX1 - VX0 - .07)/10 for i in range(11)]; skin_ = [under(x, y) for x in xs]
    pivot = Vector((0, y, max(max(skin_), max(under(x, y - .32) for x in xs)) + .05))
    p = loft([[Vector((x, y + dy, z + dz)) for dy, dz in ((-.006, .03), (.006, .03), (.006, .15), (-.006, .15))] for x, z in zip(xs, skin_)], "new", caps=True)
    return lambda d: p.at(about(pivot, X, -84*(1 - d)))     # flat: the lower edge folded aft
vanes2 = [vane2(-6.80 - i*.17) for i in range(5)]
def vent(d): return [p.at(door(p, x, a)(d)) for p, x, a in zip(doorsC, (VX0, VX1), (88, 70))] + [v(d) for v in vanes2]

# ---- how the duct is blocked
def block(x0, x1, y0, y1, z0, z1): return loft([[Vector((x, y, z)) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))] for x in (x0, x1)], "new", caps=True)
RAMP_LEN = F0 - F1 - .01; RAMP_DEG = math.degrees(math.asin((TOP - FLOOR - .03)/RAMP_LEN))
def ramp(b):                                                # N1: the duct's floor, hinged at its aft edge, front edge up to the ceiling
    m = about(Vector((0, F1, FLOOR)), X, RAMP_DEG*b); e = .006
    return [block(DX0 + e, DX1 - e, F1, F1 + RAMP_LEN, FLOOR - .012, FLOOR).at(m)] + \
           [block(DX0 + .11 + i*.23 - .012, DX0 + .11 + i*.23 + .012, F1 + .03, F1 + RAMP_LEN - .12, FLOOR + .001, FLOOR + .014).at(m) for i in range(3)]
def slats(b):                                               # N2, N3: the floor is six slats that turn upright
    n, w = 6, (F0 - F1)/6
    return [block(DX0 + .006, DX1 - .006, F1 + w*i + .004, F1 + w*(i+1) - .004, FLOOR - .005, FLOOR + .005).at(about(Vector((0, F1 + w*(i + .5), FLOOR)), X, 88*b)) for i in range(n)]
LID_Y, LID_R, LID_TURN, LID_SPAN = -7.905, .220, 58, 48
def lid(sg, b):                                             # N2: one shutter, a slice of a cylinder with a saw-tooth edge
    n = 12; rows = []; xs = [DX0 + .006 + i*(DX1 - DX0 - .012)/n for i in range(n+1)]
    for r in (LID_R, LID_R - .010):
        for j in range(7):
            rows.append([(x, r, (sg*(5 if i % 2 else -5) + .6)*(1 - j/6) + LID_SPAN*j/6) for i, x in enumerate(xs)])
    pts = [[Vector((x, LID_Y - r*math.cos(math.radians(a + LID_TURN*(1 - b))), AXIS_Z + sg*r*math.sin(math.radians(a + LID_TURN*(1 - b))))) for x, r, a in row] for row in rows]
    return loft([pts[i] for i in range(7)] + [pts[i] for i in range(13, 6, -1)] + [pts[0]], "new", closed=False)
def beak(p, deg=20):                                        # the KR-67 paddles, turned until the tips meet
    return [part(n + "1", "new").at(about(Vector((0, -8.145, AXIS_Z + sg*.17)), X, sg*deg*p)) for n, sg in (("hood", 1), ("keel", -1))]
TEETH, TOOTH, MEET = 5, .075, -8.70                          # N3: teeth per paddle, half their length, where the two edges cross
skins = {1: part("hood1").tree(), -1: part("keel1").tree()}
def toothed(sg):
    n = TEETH*2; x0, x1 = .178, .962; rows = []
    for i in range(n + 1):
        x = x0 + (x1 - x0)*i/n; u = max(.20, min(.94, x)); long = MEET + (-TOOTH if (i % 2) == (sg > 0) else TOOTH) + .008
        o = skins[sg].ray_cast(Vector((u, -8.17, AXIS_Z + sg*2)), -Z*sg)[0].z; tip = AXIS_Z + sg*.235
        rows.append([Vector((x, -8.155, o)), Vector((x, long, tip + sg*.004)), Vector((x, long, tip - sg*.004)), Vector((x, -8.155, AXIS_Z + sg*.185))])
    return loft(rows, "new", caps=True)
TEETH_PARTS = {sg: toothed(sg) for sg in (1, -1)}
_dy, _dz = -8.145 - MEET, .235 - .17                        # turn that brings the crossing point to the middle of the exit
TEETH_DEG = math.degrees(math.asin(.17/math.hypot(_dy, _dz)) + math.atan2(_dz, _dy))
def mesh_paddles(p): return [TEETH_PARTS[sg].at(about(Vector((0, -8.145, AXIS_Z + sg*.17)), X, sg*TEETH_DEG*p)) for sg in (1, -1)]
IDEAS = (("n1", "N1: beak and blocker", "The duct floor swings up as a ramp: it blocks the nozzle and opens the vent in one move. Then today's paddles bite shut.",
          lambda b, p: ramp(b) + beak(p)),
         ("n2", "N2: eyelids", "Two curved shutters turn out of the duct's top and bottom and meet in a saw-tooth seam. The paddles close part way, as they do now.",
          lambda b, p: slats(b) + [lid(1, b), lid(-1, b)] + beak(p, 13)),
         ("n3", "N3: interlocking paddles", "New paddle tips with teeth. They swing further than today's and the teeth mesh, sealing the nozzle at its very end.",
          lambda b, p: slats(b) + mesh_paddles(p)))
STEPS = ((0, 0, 0, "1  flight"), (1, 0, 0, "2  doors drop, vanes stand up"), (1, 1, 0, "3  duct blocked"), (1, 1, 1, "4  nozzle shut, vents lit"))
STEPS3 = STEPS[:2] + ((1, .5, .5, "3  paddles closing, duct floor turning"),) + STEPS[3:]      # N3 blocks the duct with the paddles themselves

# ---- roll vents: swept slats in the underside of each wing, between the weapons
WX0, WX1, WF, WCH, WN, SWEEP = 3.45, 4.0, -2.0, .15, 5, .8     # front edge at WX0, slat chord, slats, metres aft per metre out
wingT = part("wingR").tree()
def wing_low(x, y): return wingT.ray_cast(Vector((x, y, -3)), Z)[0]
def wing_y(x, k): return WF - SWEEP*(x - WX0) - WCH*k
def holed_wing():
    bm = bmesh.new(); p = part("wingR"); vs = [bm.verts.new(q) for q in p.v]
    for f in p.f: bm.faces.new([vs[i] for i in f])
    bm.normal_update(); no = Vector((SWEEP, 1, 0))
    for co, n_ in (((WX0, 0, 0), X), ((WX1, 0, 0), X), ((WX0, WF, 0), no), ((WX0, WF - WCH*WN, 0), no)):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=n_)
    out = []
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.z < 0 and WX0 < c.x < WX1 and wing_y(c.x, WN) < c.y < wing_y(c.x, 0): out.append(f)
    bmesh.ops.delete(bm, geom=out, context="FACES"); bm.edges.layers.int.new("seam"); return export(bm)
WING = holed_wing()
def roll_vent(o):                                           # o: 0 shut, 1 fully open (65 degrees); each slat turns on its own middle
    out = []
    for k in range(WN):
        ring = [Vector((x, y, wing_low(x, y).z + dz)) for x, y, dz in
                [(x, wing_y(x, k) - .004, .004) for x in (WX0 + .006, WX1 - .006)] + [(x, wing_y(x, k + 1) + .004, .004) for x in (WX1 - .006, WX0 + .006)]]
        a, b = (ring[0] + ring[3])/2, (ring[1] + ring[2])/2
        out.append(loft([ring, [q + Z*.008 for q in ring]], "new", caps=True).at(about(a, (b - a).normalized(), 65*o)))
    return out
def roll_plume(o):
    if o < .05: return []
    ring = [Vector((x, y, wing_low(x, y).z - .05)) for x, y in ((WX0, wing_y(WX0, 0)), (WX1, wing_y(WX1, 0)), (WX1, wing_y(WX1, WN)), (WX0, wing_y(WX0, WN)))]
    return [loft([ring, [q - Z*1.35*o for q in ring]], "fire")]

# ---- one whole rear end at a moment: d doors, b duct blocked, p paddles
def right_side(make, d, b, p): return vent(d) + make(b, p)
LIPS = [part(n) for n in PADDLES if n.startswith("lip")]
def fires(d, b, p, key):
    out = []
    if b == 0:                                              # straight out of the back
        r0 = [Vector((x, -8.80, z)) for x, z in ((.26, -.42), (.88, -.42), (.88, -.16), (.26, -.16))]; c = Vector((NX, -9.35, AXIS_Z))
        out.append(loft([r0, [Vector((c.x + (q.x - c.x)*.8, c.y, c.z + (q.z - c.z)*.6)) for q in r0]], "fire"))
    if d == b == p == 1: out.append(plume(rect(.22, .94, -7.78, -6.64, -1.02), 1.15))
    return out
def rear(make, d, b, p, key): return [MIRC] + LIPS + both(duct_for(key) + [shaft] + right_side(make, d, b, p) + fires(d, b, p, key))

# ---- does it clip? doors, then the block, then the paddles; every part against the skin and against each other
STATIC = [("body", MIRC.tree())] + [(n, part(n).tree()) for n in FIXED + [n for n in OBJ if n.startswith(("lip_hinge", "bay_door_rear", "missile_rear", "fan_duct_bay_r"))]]
STATIC.append(("shaft", shaft.tree()))
def report(label, frames, static):
    hits = {}
    for at, ps in frames:
        ts = [q.tree(.985) for q in ps]
        for i, t in enumerate(ts):
            for n, o in static:
                if t.overlap(o): hits.setdefault((i, n), []).append(at)
            for j in range(i + 1, len(ts)):
                if t.overlap(ts[j]): hits.setdefault((i, f"moving part {j}"), []).append(at)
    for (i, n), at in hits.items(): print("CLIP", label, "part", i, "vs", n, "at", at)
    if not hits: print("CLIP", label, "none")
for key, title, _, make in IDEAS:
    if key == "n3": frames = [(f"doors {i*10}", right_side(make, i/10, 0, 0)) for i in range(11)] + [(f"shut {i*10}", right_side(make, 1, i/10, i/10)) for i in range(11)]
    else: frames = [(f"{w} {i*10}", right_side(make, *(i/10 if w == s else float(w > s) for s in "abc"))) for w in "abc" for i in range(11)]
    report(title, frames, STATIC + [("duct", q.tree()) for q in duct_for(key)])
report("wing vents", [(i*10, roll_vent(i/10)) for i in range(11)], [("wing", WING.tree())] + [(n, part(n).tree()) for n in OBJ if n.startswith(("store", "pylon", "well_door"))])
wing_top = [wingT.ray_cast(Vector((x, y, 3)), -Z)[0].z - wing_low(x, y).z for x in (WX0, 3.7, WX1) for y in (wing_y(x, 0), wing_y(x, 2.5), wing_y(x, WN))]
print("WING thickness over the vent %.2f to %.2f m, opening %.2f m2 a side" % (min(wing_top), max(wing_top), (WX1 - WX0)*WCH*WN))
hs = [q.z for q in beak(1)[0].v if q.y < -8.70]; ks = [q.z for q in beak(1)[1].v if q.y < -8.70]
print("PADDLES N1 gap at the tips %.3f, N3 turn %.1f degrees, ramp %.1f degrees" % (min(hs) - max(ks), TEETH_DEG, RAMP_DEG))

# ---- drawing
def section(svg, shape, x, mid, scale, cx, cy, half):       # the cut through one engine's middle, nose right
    w, h = half
    for p in shape:
        colour, width = COL[p.kind]; path = []
        for f in p.f:
            pts = []
            for a, b in zip(f, f[1:] + f[:1]):
                a, b = p.v[a], p.v[b]
                if (a.x - x)*(b.x - x) < 0: pts.append(a.lerp(b, (x - a.x)/(b.x - a.x)))
            if len(pts) != 2: continue
            (x0, y0), (x1, y1) = (((q.y - mid[0])*scale, -(q.z - mid[1])*scale) for q in pts)
            if max(abs(x0), abs(x1)) < w and max(abs(y0), abs(y1)) < h: path.append(f"M{cx+x0:.1f} {cy+y0:.1f}L{cx+x1:.1f} {cy+y1:.1f}")
        dash = ' stroke-dasharray="9 6"' if p.kind == "fire" else ""
        if path: svg.append(f'<path d="{"".join(path)}" stroke="{colour}" stroke-width="{width*1.3}" fill="none"{dash}/>')
LEGEND = "pink = moves,  blue = new and fixed,  orange = exhaust,  grey = rest of the jet"
NEAR = [part(n) for n in FIXED if n.startswith(("vfin", "gear", "wing"))] + [part(n) for n in OBJ if n.startswith("bay_door_rear")]
SHUT = {}
for key, title, note, make in IDEAS:
    svg = []; text(svg, 40, 56, title, 38, "bold"); text(svg, 40, 96, note, 25); text(svg, 1500, 56, LEGEND, 22)
    for col, (d, b, p, label) in enumerate(STEPS3 if key == "n3" else STEPS):
        cx = 310 + col*620; text(svg, cx - 290, 150, label, 27, "bold"); shape = rear(make, d, b, p, key)
        section(svg, shape, NX + .03, (-7.70, -.80), 190, cx, 360, (302, 190))
        view(svg, shape + NEAR, (0, -1, .10), (0, 0, 1), (0, -8.4, -.45), 235, cx, 760, (300, 165))
        view(svg, shape + NEAR, (.55, -.74, -.38), (0, 0, 1), (.1, -7.65, -.75), 185, cx, 1170, (300, 200))
        if col == 3: SHUT[key] = shape
    for y, s in ((575, "cut through one engine, nose right"), (950, "from behind"), (1400, "from behind and below")): text(svg, 20, y, s, 21)
    save("rear_" + key, svg, 2500, 1430)
svg = []; text(svg, 40, 56, "Nozzles in the hover, close up from behind", 38, "bold"); text(svg, 1500, 56, LEGEND, 22)
SHUT["today"] = [part("body")] + paddles(1) + both(duct)
for i, (key, title) in enumerate((("today", "TODAY: 16 cm gap left"),) + tuple((k, t) for k, t, *_ in IDEAS)):
    cx, cy = 625 + (i % 2)*1250, 390 + (i//2)*600; text(svg, cx - 580, cy - 255, title, 28, "bold")
    view(svg, [q for q in SHUT[key] if q.kind != "fire"] + NEAR[:4], (.30, -.92, .24), (0, 0, 1), (.0, -8.4, -.30), 470, cx, cy, (600, 235))
save("rear_shut", svg, 2500, 1260)
svg = []; text(svg, 40, 56, "Roll vents under the wings, with the N1 rear end", 38, "bold"); text(svg, 1500, 56, LEGEND, 22)
others = [q for n, q in ((n, part(n)) for n in FIXED) if not n.startswith("wingR") and not n.startswith("wingL")] + [part(n) for n in OBJ if n.startswith(("store", "pylon"))]
WINGS = [WING, mirror(WING)]
body_ = rear(IDEAS[0][3], 1, 1, 1, "n1")
for row, (r, l, label) in enumerate(((.5, .5, "HOVER, level: both half open"), (0, 1, "ROLL to the right: the left vent opens, the right one shuts"))):
    shape = body_ + others + [q for q in jet(1)[-4:]] + WINGS + roll_vent(r) + roll_plume(r) + [mirror(q) for q in roll_vent(l) + roll_plume(l)]
    y = 400 + row*640; text(svg, 40, y - 260, label, 28, "bold")
    view(svg, shape, (0, 0, -1), (0, 1, 0), (0, -2.0, 0), 62, 430, y + 20, (420, 270)); text(svg, 40, y + 325, "from below (nose up; its right wing is on the left)", 21)
    view(svg, shape, (0, -1, 0), (0, 0, 1), (0, -4, -.4), 66, 1280, y, (420, 250)); text(svg, 900, y + 325, "from behind", 21)
    view(svg, shape, (-.35, -.35, -.87), (0, 0, 1), (-3.65, -2.7, -.3), 190, 2090, y, (390, 250)); text(svg, 1740, y + 325, "left wing vent from below (weapons either side)", 21)
save("rear_wing", svg, 2500, 1400)
