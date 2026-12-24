import UnityPy, sys, warnings, json, pickle, re
import numpy as np
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
game = sys.argv[1]
env = UnityPy.load(game + "/NuclearOption_Data/resources.assets", game + "/NuclearOption_Data/globalgamemanagers.assets")
gen = TypeTreeGenerator("6000.3.28f1"); gen.load_local_dll_folder(game + "/NuclearOption_Data/Managed"); env.typetree_generator = gen
exec("def trs" + open("tools/extract.py").read().split("def trs")[1].split("def walk")[0])
info, comps = {}, []
def walk(t, parent, path, root=False):
    g = t.m_GameObject.read(); w = parent if root else parent @ trs(t)
    p = path + "/" + g.m_Name
    info[t.object_reader.path_id] = dict(name=g.m_Name, path=p, M=w)
    for c in g.m_Component:
        if c.component.type.name == "MonoBehaviour":
            try:
                d = c.component.deref().read_typetree()
                cls = c.component.deref().parse_monobehaviour_head().m_Script.read().m_ClassName
                if re.search("swivelTransforms|openAngle|DuctedThrust|LiftFan|Door", cls + json.dumps(d, default=str)): comps.append((g.m_Name, cls, d))
            except Exception: pass
    for ch in t.m_Children: walk(ch.read(), w, p)
def vortex_root():                             # by name: path ids shift when the game updates
    for o in env.objects:
        if o.assets_file.name != "resources.assets" or o.type.name != "GameObject": continue
        g = o.read()
        if g.m_Name != "SmallFighter1": continue
        t = next((c.component for c in g.m_Component if c.component.type.name == "Transform"), None)
        if t is not None and not t.read().m_Father.path_id: return t.read()
    sys.exit("SmallFighter1 not found in the game files")
rt = vortex_root(); walk(rt, np.eye(4), "", True)
sys_d = next(d for n, c, d in comps if c == "SwivelDuctSystem")
def xyz(v): return np.array([v["x"], v["y"], v["z"]], float)
def euler(e):                                  # Unity order: Ry * Rx * Rz
    x, y, z = np.radians(e); c, s = np.cos, np.sin
    X = np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]]); Y = np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])
    Z = np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]]); return Y @ X @ Z
moves = {}
for b in sys_d["bearings"]: moves[b["transform"]["m_PathID"]] = (None, None, xyz(b["minAngles"]), xyz(b["maxAngles"]))
for p in sys_d["movingPanels"]:
    moves[p["transform"]["m_PathID"]] = (xyz(p["minPosition"]), xyz(p["maxPosition"]), xyz(p["minRotation"]), xyz(p["maxRotation"]))
for i, (p0, p1, r0, r1) in moves.items(): print("MOVE", info[i]["name"], "pos", None if p0 is None else (p0.round(2), p1.round(2)), "rot", r0, r1)
P = np.eye(4)[[0, 2, 1, 3]]
def pose(t, parent, h, out, root=False):
    i = t.object_reader.path_id
    local = np.eye(4) if root else trs(t)
    if i in moves:
        p0, p1, r0, r1 = moves[i]
        sc = np.linalg.norm(local[:3, :3], axis=0)
        local[:3, :3] = euler(r0 + (r1-r0)*h) @ np.diag(sc)
        if p0 is not None: local[:3, 3] = p0 + (p1-p0)*h
    w = parent @ local
    out[info[i]["name"]] = P @ (w @ np.linalg.inv(info[i]["M"])) @ P
    for c in t.m_Children: pose(c.read(), w, h, out)
frames = []
for k in range(21):
    out = {}; pose(rt, np.eye(4), k/20, out, True); frames.append(out)
pickle.dump(frames, open("stock/vortex_pose.pkl", "wb"))
for n in ("afterburner_nozzle", "swivelDuct3"):
    for k in (0, 10, 20):
        print("AIM", n, k/20, (frames[k][n][:3, :3] @ [0, -1, 0]).round(2))
for k, d in enumerate((0.0, 1.0)):
    for n in ("nozzle_vane_upper", "nozzle_vane_lower", "liftFan_door_upper", "fanDoor_LL", "fanDoor_LR", "nozzle_retractPanel"):
        M = frames[20*int(d)][n]; print("POSE", n, d, M[:3, 3].round(2), np.degrees(np.arccos(np.clip((np.trace(M[:3, :3])-1)/2, -1, 1))).round())
