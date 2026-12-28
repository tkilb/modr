import UnityPy, sys, warnings, pickle, os
import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
env = UnityPy.load(sys.argv[1] + "/resources.assets")
# looked up by prefab name: path ids shift when the game updates
want = {"VTOLTrainer1": "vagrant", "Multirole1": "multirole1", "SmallFighter1": "smallfighter1", "Fighter1": "fighter1", "CAS1": "brawler", "AAM2": "scythe", "AAM3": "irm_s2",
        "AAM2_triple_internal": "rack_front", "AAM2_double_internal": "rack_rear",   # Scythe racks: bays
        "AAM2_double": "rack_inner", "AAM2_single": "rack_outer"}                  # and wing pylons

os.makedirs("stock", exist_ok=True)

def trs(t):
    p, q, s = t.m_LocalPosition, t.m_LocalRotation, t.m_LocalScale
    x, y, z, w = q.x, q.y, q.z, q.w
    r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                  [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                  [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m = np.eye(4); m[:3, :3] = r @ np.diag([s.x, s.y, s.z]); m[:3, 3] = [p.x, p.y, p.z]; return m

def walk(t, parent, path, parts, root=False):
    g = t.m_GameObject.read()
    world = parent if root else parent @ trs(t)
    comps = {}
    for c in g.m_Component:
        ptr = c.component
        comps.setdefault(ptr.type.name, ptr)
    mesh = None
    if "SkinnedMeshRenderer" in comps:
        r = comps["SkinnedMeshRenderer"].read()
        if r.m_Enabled and r.m_Mesh: mesh = r.m_Mesh
    elif "MeshFilter" in comps and "MeshRenderer" in comps:
        if comps["MeshRenderer"].read().m_Enabled:
            f = comps["MeshFilter"].read()
            if f.m_Mesh: mesh = f.m_Mesh
    if mesh and g.m_IsActive:
        try:
            m = mesh.read(); h = MeshHandler(m); h.process()
            v = np.array(h.m_Vertices, float)[:, :3]
            v = v @ world[:3, :3].T + world[:3, 3]
            tris = [tri for sub in h.get_triangles() for tri in sub]
            parts.append(dict(name=g.m_Name, path=path + "/" + g.m_Name, mesh=m.m_Name,
                              v=[(a, c, b) for a, b, c in v.tolist()],      # Unity Y-up -> Blender Z-up
                              f=[(a, c, b) for a, b, c in tris]))
        except Exception as e:
            print("skip", g.m_Name, e)
    if g.m_IsActive:
        for c in t.m_Children: walk(c.read(), world, path + "/" + g.m_Name, parts)

found = set()
for o in env.objects:
    if o.type.name != "GameObject": continue
    g = o.read()
    if g.m_Name not in want: continue
    t = next((c.component for c in g.m_Component if c.component.type.name == "Transform"), None)
    if t is None: continue
    t = t.read()
    if t.m_Father.path_id: continue                 # prefab roots only
    key = want[g.m_Name]; found.add(g.m_Name)
    if os.path.exists(f"stock/{key}.pkl"): continue   # delete a file from stock/ to read it afresh
    parts = []; walk(t, np.eye(4), "", parts, root=True)
    pickle.dump(parts, open(f"stock/{key}.pkl", "wb"))
    allv = np.array([p for q in parts for p in q["v"]])
    print(key, len(parts), "parts", sum(len(q["f"]) for q in parts), "tris", "size", np.ptp(allv, axis=0).round(2))
    print("  ", [q["name"] for q in parts])
if set(want) - found: sys.exit(f"not found in the game files: {sorted(set(want) - found)}")
