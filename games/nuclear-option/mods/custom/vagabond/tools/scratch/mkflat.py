f = "/tmp/claude-1000/s/243423780659/scratchpad/flat/src/build.py"
s = open(f).read()
def sub(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
def block(start, end, new):
    global s; a = s.index(start); z = s.index(end); s = s[:a] + new + s[z:]
# Vortex swivel nozzle dropped; lift fan and gear stay
sub('r"^(nozzle|swivelDuct|afterburner_nozzle|liftFan_blades|gear_[FLR]|wheel_[FLR])"', 'r"^(liftFan_blades|gear_[FLR]|wheel_[FLR])"')
sub("(-3.4, 1.12, .68, .72, -.12), (-4.6, .86, .60, .62, -.12)]", "(-3.4, 1.20, .62, .68, -.12), (-4.45, 1.08, .40, .42, -.12)]")
sub("SKIN, caps=(True, False))\n", "SKIN, caps=(True, True))\n")
sub("s*(x + hw*math.cos", "s*(x + .36 + hw*math.cos")
sub("s*(1.2 + u*math.cos(cant)", "s*(1.56 + u*math.cos(cant)")
NOZ = '''# F-22-style flat nozzles: a square-ish nacelle per engine, then hinged wedge flaps
NX, HW, ZC, HH, YH = 0.57, 0.47, -0.12, 0.27, -4.7
def box(y, x, hw, hh, p, n=64):
    out = []
    for i in range(n):
        a = 2*math.pi*i/n; c, q = math.cos(a), math.sin(a)
        out.append((x + hw*math.copysign(abs(c)**p, c), y, ZC + hh*math.copysign(abs(q)**p, q)))
    return out
def flap(name, x0, x1, side):
    cx = (x0+x1)/2; v = []
    top = [(x0, YH, .0), (x1, YH, .0), (x1, -5.22, .11), (cx, -5.62, .18), (x0, -5.22, .11)]   # (x, y, drop toward axis)
    for x, y, d in top: v.append((x, y, ZC + side*(HH + .03 - d)))
    for x, y, d in top: v.append((x, y, ZC + side*(HH - .07 - d*.55)))
    f = [(0,1,2,3,4), (9,8,7,6,5)] + [(i, i+5, (i+1)%5+5, (i+1)%5) for i in range(5)]
    o = mesh(name, v, f, METAL, sharp=25)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o
flaps = []
for s_ in (1, -1):
    x = s_*NX
    grid(f"nacelle{s_}", [box(-2.2, x*.8, .30, .28, .8), box(-3.3, x, .46, .42, .55), box(-4.2, x, .50, .36, .3), box(YH+.01, x, HW, HH+.03, .16)], SKIN, caps=(False, False))
    mesh(f"fan_duct_throat{s_}", box(-4.55, x, HW-.02, HH, .16), [tuple(range(64))], INSIDE)
    grid(f"liner{s_}", [box(YH+.01, x, HW, HH+.03, .16), box(-4.55, x, HW-.02, HH, .16)], TRIM, caps=(False, False))
    for side, deg in ((1, 55), (-1, 88)):
        flaps.append((flap(f"flap{s_}{side}", x-HW+.02, x+HW-.02, side), Vector((x, YH, ZC + side*(HH-.01))), deg))
'''
block("# openings cut from the body skin", "def cut(planes", NOZ + "# openings cut from the body skin\n")
block("swept = [motion(n, k/20)", "# panel lines", "")
sub("    for n in MOVING: core[n].matrix_world = motion(n, h)\n", "    for o, hinge, deg in flaps: o.matrix_world = about(hinge, Vector((1, 0, 0)), deg*h)\n")
sub('not in core\n          and not o.name.startswith(("fan_door", "fan_duct"))}', 'not in core\n          and not o.name.startswith(("fan_door", "fan_duct", "flap"))}')
sub("moving = [core[n] for n in MOVING] + [top_door", "moving = [o for o, _, _ in flaps] + [top_door")
s += '\npose(0); bpy.context.view_layer.update()\nside("rear", (0.0001, -1, 0.0001), 15); shot("tail", (11, -22, 6), lens=150)\npose(1); bpy.context.view_layer.update(); shot("tail_vtol", (22, -14, -3), lens=150)\n'
open(f, "w").write(s)
