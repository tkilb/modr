import UnityPy, sys, warnings, re, pickle
import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
env = UnityPy.load(sys.argv[1] + "/resources.assets")
src = open("tools/extract.py").read()
exec(src[src.index("def trs"):src.index("found = set()")].split("# looked up")[0])
keys = re.compile(r"(AAM1|AAM2|AAM3|AAM4|AGM_heavy|bomb500|bomb_500|nuclearBomb|bomb_125|bomb_250|bomb_glide)", re.I)
out = {}
for o in env.objects:
    if o.type.name != "GameObject": continue
    g = o.read()
    if not keys.search(g.m_Name): continue
    t = next((c.component for c in g.m_Component if c.component.type.name == "Transform"), None)
    if t is None: continue
    t = t.read()
    if t.m_Father.path_id: continue
    parts = []; walk(t, np.eye(4), "", parts, root=True)
    if not parts: continue
    v = np.array([p for q in parts for p in q["v"]]); e = np.ptp(v, axis=0)
    out[g.m_Name] = parts
    print(f"{g.m_Name:34s} parts {len(parts):2d}  width {e[0]:.2f} length {e[1]:.2f} height {e[2]:.2f}  top {v[:,2].max():+.2f}")
pickle.dump(out, open(sys.argv[2], "wb"))
