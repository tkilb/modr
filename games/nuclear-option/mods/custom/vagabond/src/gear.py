# The Vagrant's gear, placed for easy landing. Main legs fold forward and turn their wheels flat; the nose leg folds aft.
GROUND, MAIN_Y, NOSE_Y, MAIN_OUT = -1.97, -5.5, 4.6, 0.22
FOLD, DROP = 96, 0.2                     # main leg fold angle, and how far the mount sinks as it folds
_v = {p["name"]: p for p in stock("vagrant")
      if re.search(r"(gear|wheel)", p["name"], re.I) and not re.search(r"door|light|LOD", p["name"], re.I)}
def _place(rx, wheel, y_at, out=0.0):
    w = _v[wheel]["v"]; dy = y_at - (min(q[1] for q in w) + max(q[1] for q in w))/2; dz = GROUND - min(q[2] for q in w)
    names = [n for n in _v if re.search(rx, n)]
    for n in names:
        core[n] = mesh(n, [(x + math.copysign(out, x) if out else x, y + dy, z + dz) for x, y, z in _v[n]["v"]], _v[n]["f"], METAL)
    return names
MAIN = {s: _place(rf"_{s}(_|\d|$)", f"VTOLTrainer1_wheel_{s}", MAIN_Y, MAIN_OUT) for s in "LR"}
NOSE = _place(r"_F(_|$)", "VTOLTrainer1_wheel_F", NOSE_Y)
GEAR = MAIN["L"] + MAIN["R"] + NOSE
def _top(n):
    vs = [v.co for v in core[n].data.vertices]; top = max(v.z for v in vs); p = [v for v in vs if v.z > top - 0.12]
    return sum(p, Vector()) / len(p)
def _mid(n):
    vs = [v.co for v in core[n].data.vertices]
    return Vector(((min(v.x for v in vs) + max(v.x for v in vs))/2, (min(v.y for v in vs) + max(v.y for v in vs))/2, 0))
_mount = {"L": _top("gear_L_sprung1"), "R": _top("VTOLTrainer1_gear_R_sprung"), "F": _top("VTOLTrainer1_gear_F_sprung")}
_axis = {s: _mid(f"VTOLTrainer1_gear_{s}_unsprung") for s in "LR"}
def _turn(p, axis, deg):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p)
def gear_pose(t):
    for s, twist in (("L", 90), ("R", -90)):
        leg = Matrix.Translation((0, 0, -DROP*t)) @ _turn(_mount[s], "X", FOLD*t)
        for n in MAIN[s]:
            core[n].matrix_world = leg @ _turn(_axis[s], "Z", twist*t) if re.search(r"wheel|unsprung", n) else leg
    for n in NOSE: core[n].matrix_world = _turn(_mount["F"], "X", -90*t)
