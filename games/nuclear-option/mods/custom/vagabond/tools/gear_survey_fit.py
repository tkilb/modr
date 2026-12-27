# Could each donor's gear stow in the Vagabond as it is now? Reads out/vagabond.blend (never saves) and
# out/gear_survey/posed.pkl. Skin clearance only: no structure, door or swept-path check.
#   blender -b out/vagabond.blend --python-exit-code 1 --python tools/gear_survey_fit.py
import bpy, os, pickle, re
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = pickle.load(open(ROOT + "/out/gear_survey/posed.pkl", "rb"))
GROUND, STEP, MARGIN = -1.97, .04, .025
objs = bpy.context.scene.collection.all_objects
for o in objs:
    if o.name.startswith("well_door"): o.matrix_world = Matrix()          # shut: meshes are modelled shut
bpy.context.view_layer.update()
V, F = [], []
for o in objs:
    if o.type == "MESH" and re.match(r"(body|wing|well_door|bay_door|fan_door|vent_door)", o.name):
        F += [[i + len(V) for i in p.vertices] for p in o.data.polygons]; V += [o.matrix_world @ v.co for v in o.data.vertices]
skin = BVHTree.FromPolygons(V, F)
boxes = []                                                                 # what is already inside
for o in objs:
    if o.type == "MESH" and re.match(r"(fan_duct_bay_(front|rear|side)|fan_duct$|nacelle|throat|missile_(front|rear|side)|engine_duct)", o.name):
        p = np.array([o.matrix_world @ v.co for v in o.data.vertices]); boxes.append((o.name, p.min(0), p.max(0)))
xs = np.arange(0, 3.21, STEP); ys = np.arange(-7.4, 6.01, STEP)
lo = np.full((len(xs), len(ys)), 9.0); hi = np.full((len(xs), len(ys)), -9.0)
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        a = skin.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0]; b = skin.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0]
        if a and b: hi[i, j], lo[i, j] = a.z - MARGIN, b.z + MARGIN
def excess(p, nose=False):
    """worst distance any point is outside the skin or inside something already there (p: n x 3, right half)"""
    q = np.abs(p[:, 0]) if nose else p[:, 0]
    i = np.rint(q/STEP).astype(int); j = np.rint((p[:, 1] - ys[0])/STEP).astype(int)
    bad = (i < 0) | (i >= len(xs)) | (j < 0) | (j >= len(ys))
    if bad.any(): return 9.0
    e = max((p[:, 2] - hi[i, j]).max(), (lo[i, j] - p[:, 2]).max())
    if not nose: e = max(e, q.max() - 2.2)                   # nothing may cross the wing joint
    pt = np.c_[q, p[:, 1:]]
    for n, a, b in boxes:
        if nose and n.startswith("fan_duct_bay"): continue
        d = np.minimum(pt - a, b - pt).min(1)
        e = max(e, d.max())
    return float(e)

def leg(key, name):
    g = data[key]["legs"][name]; H = np.array(g["hinge"])
    up = np.concatenate([np.array(p["up"]) for p in g["parts"] if not p["link"]]) - H
    down = np.concatenate([np.array(p["v"]) for p in g["parts"] if not p["link"]]) - H
    wh = next(p for p in g["parts"] if p["wheel"]); w = np.array(wh["v"]); wc = (w.max(0) + w.min(0))/2 - H
    f = lambda a: a[:, [0, 2, 1]]                                       # Unity -> Blender axes
    up, down = f(up), f(down); wc = wc[[0, 2, 1]]
    if name == "main": up[:, 0] *= -1; down[:, 0] *= -1; wc[0] *= -1    # donor's left leg to our right side
    up = up[np.unique(np.round(up/.02).astype(int), axis=0, return_index=True)[1]]
    return up, wc, -down[:, 2].min()

CANDS = ["VTOLTrainer1", "Fighter1", "SmallFighter1", "Multirole1", "CAS1", "trainer", "EW1", "COIN"]
print("FIT main: donor leg as modelled, game fold ('fwd') or mirrored ('aft'), wheel on the ground at", GROUND)
for key in CANDS:
    up, wc, h = leg(key, "main")
    for s in (1.0, .9, .8):
        for fold, sign in (("fwd", 1), ("aft", -1)):
            u = up*s; u = u*[1, sign, 1]
            res = []
            for X in np.arange(.9, 2.45, .08):
                for Y in np.arange(-7.0, -.9, .08):
                    # pivot may sink while folding, as the build already does for the Vagrant leg (DROP .2)
                    e = min(excess(u + [X, Y, GROUND + s*h - d]) for d in (0, .1, .2))
                    res.append((round(max(e, 0), 3), X, Y))
            def best(sel):
                c = [r for r in res if sel(r[1] + s*wc[0], r[2] + s*wc[1])]
                if not c: return "none"
                e, X, Y = min(c)
                return f"over {e:.2f} (pivot x {X:.2f} y {Y:.2f}; wheel down x {X+s*wc[0]:.2f} y {Y+s*wc[1]:.2f})"
            print(f"FIT {data[key]['label']:14} x{s} {fold}: track>=3.2m anywhere {best(lambda x, y: x >= 1.6)} | F-22 test spot {best(lambda x, y: -3.8 <= y <= -3.2 and x >= 1.7)}"
                  f" | present spot {best(lambda x, y: -5.8 <= y <= -5.2 and x >= 1.6)}")

print("FIT nose")
for key in CANDS:
    up, wc, h = leg(key, "nose")
    for s in (1.0, .9, .8):
        fwd_game = up[np.argmax(np.abs(up[:, 1])), 1] > 0
        for fold in ("fwd", "aft"):
            u = up*s*[1, 1 if (fold == "fwd") == fwd_game else -1, 1]
            res = [(round(max(excess(u + [0, Y, GROUND + s*h], True), 0), 3), Y) for Y in np.arange(2.5, 5.9, .08)]
            e, Y = min(res)
            print(f"FIT {data[key]['label']:14} x{s} {fold}{' (game)' if (fold == 'fwd') == fwd_game else ''}: over {e:.2f} at pivot y {Y:.2f}, wheel down y {Y+s*wc[1]:.2f}, pivot z {GROUND+s*h:.2f}")

print("FIT wheels flat (own struts): where a lying wheel fits, x 1.0..2.6, y -7..-1")
def disc(D, W, X, Y):
    best = None
    t = np.linspace(0, 2*np.pi, 24, endpoint=False)
    xy = np.concatenate([np.c_[np.cos(t), np.sin(t)]*r for r in (D/2, D/4, 0)]) + [X, Y]
    i = np.rint(xy[:, 0]/STEP).astype(int); j = np.rint((xy[:, 1] - ys[0])/STEP).astype(int)
    a, b = lo[i, j].max(), hi[i, j].min()
    for n, l, u in boxes:                                # anything whose plan box touches the disc takes its height away
        if l[0] <= X + D/2 and u[0] >= X - D/2 and l[1] <= Y + D/2 and u[1] >= Y - D/2: a = max(a, u[2]) if (l[2]+u[2])/2 < (a+b)/2 else a
    return b - a
WHEELS = {"Vagrant/Cricket-size .68x.21": (.685, .212), "F-22 x0.9 .85x.26": (.846, .261), "Ifrit .86x.29": (.855, .291), "Revoker .85x.26": (.846, .261),
          "Brawler single .65x.21": (.653, .212), "F-22 full .94x.29": (.94, .292), "Medusa .98x.38": (.981, .383)}
for name, (D, W) in WHEELS.items():
    ok = [(X, Y) for X in np.arange(1.0, 2.61, .08) for Y in np.arange(-6.8, -1.0, .08) if disc(D, W, X, Y) >= W + .02]
    if not ok: print("FIT", name, "nowhere"); continue
    a = np.array(ok)
    line = []
    for y0 in (-6, -5, -4.5, -4, -3.5, -3, -2.5, -2):
        c = a[np.abs(a[:, 1] - y0) < .25]
        line.append(f"y{y0}: " + (f"x {c[:,0].min():.2f}-{c[:,0].max():.2f}" if len(c) else "-"))
    print("FIT", name, "|", ", ".join(line))
for X in (1.3, 1.6, 2.0, 2.3):
    print("FIT depth at x", X, {float(y): round(float(hi[int(round(X/STEP)), int(round((y-ys[0])/STEP))] - lo[int(round(X/STEP)), int(round((y-ys[0])/STEP))]), 2) for y in (-6, -5, -4, -3.5, -3, -2)})
