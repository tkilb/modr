# Every aircraft's whole prefab (meshes, UVs, textures, transforms) to out/gear_survey/. Game models: keep out of git.
#   .venv/bin/python -I tools/gear_survey_extract.py "<game>/NuclearOption_Data"
import os, sys, pickle, warnings
import numpy as np, UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
NAMES = ["COIN", "Fighter1", "SmallFighter1", "Multirole1", "UCAV1", "UFO", "CAS1", "trainer", "VTOLTrainer1",
         "AttackHelo1", "UtilityHelo1", "QuadVTOL1", "EW1", "Darkreach", "FastBomber1", "CargoJet1"]
OUT = "out/gear_survey"; os.makedirs(OUT + "/tex", exist_ok=True)
env = UnityPy.load(sys.argv[1] + "/resources.assets")

def trs(t):
    p, q, s = t.m_LocalPosition, t.m_LocalRotation, t.m_LocalScale
    x, y, z, w = q.x, q.y, q.z, q.w
    r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                  [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m = np.eye(4); m[:3, :3] = r @ np.diag([s.x, s.y, s.z]); m[:3, 3] = [p.x, p.y, p.z]; return m

def world_of(t):                                            # for bones, which may sit anywhere under the root
    m = np.eye(4)
    while t.m_Father.path_id:
        m = trs(t) @ m; t = t.m_Father.read()
    return m

textures = {}
def texture(mat):
    try:
        m = mat.read()
        for key, env_ in m.m_SavedProperties.m_TexEnvs:
            if key in ("_BaseMap", "_MainTex", "_Albedo", "_BaseColorMap") and env_.m_Texture.path_id:
                pid = env_.m_Texture.path_id
                if pid not in textures:
                    img = env_.m_Texture.read().image; img.thumbnail((1024, 1024))
                    img.convert("RGB").save(f"{OUT}/tex/{pid}.png"); textures[pid] = f"{pid}.png"
                return textures[pid]
    except Exception as e:
        print("  texture:", e)

def walk(t, parent, path, parts, nodes, root=False):
    g = t.m_GameObject.read()
    world = parent if root else parent @ trs(t)
    name = path + "/" + g.m_Name
    nodes.append(dict(path=name, m=world.tolist(), local=trs(t).tolist()))
    comps = {}
    for c in g.m_Component:
        comps.setdefault(c.component.type.name, c.component)
    mesh = rend = skin = None
    if "SkinnedMeshRenderer" in comps:
        rend = skin = comps["SkinnedMeshRenderer"].read(); mesh = rend.m_Mesh
    elif "MeshFilter" in comps and "MeshRenderer" in comps:
        rend = comps["MeshRenderer"].read(); mesh = comps["MeshFilter"].read().m_Mesh
    if mesh and rend.m_Enabled and g.m_IsActive:
        try:
            m = mesh.read(); h = MeshHandler(m); h.process()
            v = np.c_[np.array(h.m_Vertices, float)[:, :3], np.ones(len(h.m_Vertices))]
            out = v @ world.T
            if skin and skin.m_Bones and h.m_BoneIndices:
                bones = [(world_of(b.read()) if b.path_id else world) @ np.array([[getattr(bp, f"e{i}{j}") for j in range(4)] for i in range(4)])
                         for b, bp in zip(skin.m_Bones, m.m_BindPose)]
                wts = h.m_BoneWeights or [[1.0]] * len(v)
                out = np.array([sum(w * (bones[i] @ p) for i, w in zip(ix, ws) if w) for p, ix, ws in zip(v, h.m_BoneIndices, wts)])
            uv = np.array(h.m_UV0, float)[:, :2].tolist() if h.m_UV0 else None
            mats = list(rend.m_Materials)
            subs = [dict(f=[list(t) for t in sub], tex=texture(mats[min(i, len(mats)-1)]) if mats else None)
                    for i, sub in enumerate(h.get_triangles())]
            parts.append(dict(path=name, mesh=m.m_Name, v=out[:, :3].tolist(), uv=uv, subs=subs))
        except Exception as e:
            print("skip", name, e)
    if g.m_IsActive:
        for c in t.m_Children:
            walk(c.read(), world, name, parts, nodes)

for o in env.objects:
    if o.type.name != "GameObject": continue
    g = o.read()
    if g.m_Name not in NAMES: continue
    t = next((c.component for c in g.m_Component if c.component.type.name == "Transform"), None)
    if t is None: continue
    t = t.read()
    if t.m_Father.path_id: continue
    parts, nodes = [], []
    walk(t, np.eye(4), "", parts, nodes, root=True)
    pickle.dump(dict(parts=parts, nodes=nodes), open(f"{OUT}/{g.m_Name}.pkl", "wb"))   # Unity axes: Y up, Z forward
    print(g.m_Name, len(parts), "meshes")
