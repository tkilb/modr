import UnityPy, sys, warnings, re
import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
d = sys.argv[1] + "/NuclearOption_Data/"
env = UnityPy.load(d + "resources.assets", d + "globalgamemanagers.assets")
src = open("tools/extract.py").read()
exec(src[src.index("def trs"):src.index('# looked up') if src.index('# looked up') > src.index("def trs") else src.index("found = set()")])
seen = {}
for o in env.objects:
    if o.type.name != "GameObject" or o.assets_file.name != "resources.assets": continue
    try:
        g = o.read(); cls = []; t = None
        for c in g.m_Component:
            if c.component.type.name == "Transform": t = c.component.read()
            elif c.component.type.name == "MonoBehaviour":
                try: cls.append(c.component.deref().parse_monobehaviour_head().m_Script.read().m_ClassName)
                except Exception: pass
        if t is None or t.m_Father.path_id or not any(re.search(r"^(Missile|Bomb|.*Missile|.*Bomb)$", x) for x in cls): continue
        parts = []; walk(t, np.eye(4), "", parts, root=True)
        if not parts: continue
        v = np.array([p for q in parts for p in q["v"]]); e = np.ptp(v, axis=0)
        seen[g.m_Name] = (e[1], e[0], e[2])
    except Exception as ex:
        print("skip", ex)
for n, (l, w, h) in sorted(seen.items(), key=lambda kv: -kv[1][0]):
    print(f"{n:32s} length {l:5.2f}  width {w:4.2f}  height {h:4.2f}")
