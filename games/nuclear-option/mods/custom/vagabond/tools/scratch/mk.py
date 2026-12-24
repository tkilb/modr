import sys
S = sys.argv[1]
def sub(f, a, b):
    s = open(f).read(); assert s.count(a) == 1, (f, a); open(f, "w").write(s.replace(a, b))
REAR = '\nside("rear", (0.0001, -1, 0.0001), 15)\n'
open(S + "/single/src/build.py", "a").write('pose(0); bpy.context.view_layer.update()' + REAR)
b = S + "/twin/src/build.py"
# wider tail: body, booms, fins
sub(b, "(-1.8, 1.30,", "(-1.8, 1.45,"); sub(b, "(-3.4, 1.12,", "(-3.4, 1.46,"); sub(b, "(-4.6, .86,", "(-4.6, 1.30,")
sub(b, "s*(x + hw*math.cos", "s*(x + .46 + hw*math.cos")
sub(b, "s*(1.2 + u*math.cos(cant)", "s*(1.66 + u*math.cos(cant)")
# two 80% nozzles
sub(b, "def motion(n, h): return Matrix([list(r) for r in frames[round(h*20)][n]])\n",
'''def raw(n, h): return Matrix([list(r) for r in frames[round(h*20)][n]])
DX, SC = 0.60, 0.80
ab = [v.co for v in core["afterburner_nozzle"].data.vertices]
pivot = Vector((0, -3.62, (min(p.z for p in ab) + max(p.z for p in ab)) / 2))
MX = Matrix.Scale(-1, 4, (1, 0, 0))
ENGINE = [n for n in core if re.match(r"(nozzle|swivelDuct|afterburner)", n)]
BASE, SIDE = {}, {}
for n in ENGINE:
    o = core[n]; c = o.copy(); c.data = o.data.copy(); scene.collection.objects.link(c); core[n + "_L"] = c
    for key, s in ((n, 1), (n + "_L", -1)): BASE[key], SIDE[key] = n, s
def place(s): return Matrix.Translation((s*DX, 0, 0)) @ Matrix.Translation(pivot) @ Matrix.Scale(SC, 4) @ Matrix.Translation(-pivot)
def motion(k, h):
    m = raw(BASE[k], h) if any(BASE[k] in f for f in frames) else Matrix()
    return place(SIDE[k]) @ (m if SIDE[k] > 0 else MX @ m @ MX)
for k in BASE: core[k].matrix_world = place(SIDE[k])
MOVING = [k for k in BASE if BASE[k] in MOVING]
''')
# two belly slots instead of one
s = open(b).read(); a = s.index("low = [p for p in swept"); z = s.index("# panel lines")
s = s[:a] + '''for s_ in (1, -1):
    low = [p for p in swept if p.z < -0.3 and p.x*s_ > 0]
    x0 = min(p.x for p in low) - 0.03; x1 = max(p.x for p in low) + 0.03; ya = min(p.y for p in low) - 0.05; yb = max(p.y for p in low) + 0.05
    cut([((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, ya, 0), (0, 1, 0)), ((0, yb, 0), (0, 1, 0))],
        lambda c: ya < c.y < yb and x0 < c.x < x1 and c.z < -0.1)
mesh("fan_duct_bulkhead", section(-3.55, 1.42, .66, .70, -.12), [tuple(range(len(section(-3.55, 1, 1, 1, 0))))], INSIDE)
''' + s[z:]
s = s.replace('print("CLIP hits:", len(hits))', '''print("CLIP hits:", len(hits))
both = []
for k in range(21):
    pose(k/20); bpy.context.view_layer.update()
    R = [tree(core[n], core[n].matrix_world.copy()) for n in MOVING if SIDE[n] > 0]
    L = [tree(core[n], core[n].matrix_world.copy()) for n in MOVING if SIDE[n] < 0]
    if any(a.overlap(c) for a in R for c in L): both.append(k*5)
print("CLIP nozzle vs nozzle at %", both)''')
open(b, "w").write(s + 'pose(0); bpy.context.view_layer.update()' + REAR)
