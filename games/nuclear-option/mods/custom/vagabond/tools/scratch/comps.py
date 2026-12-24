import UnityPy, sys, re, warnings
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
d = sys.argv[1] + "/NuclearOption_Data/"
env = UnityPy.load(d + "resources.assets", d + "globalgamemanagers.assets")
def walk(t):
    g = t.m_GameObject.read(); names = []
    for c in g.m_Component:
        if c.component.type.name == "MonoBehaviour":
            try: names.append(c.component.deref().parse_monobehaviour_head().m_Script.read().m_ClassName)
            except Exception: names.append("?")
    if re.search(r"(aileron|elevator|rudder|wing|vstab|tail|SmallFighter1|flap|slat|airbrake)", g.m_Name, re.I) and "LOD" not in g.m_Name and names:
        print(f"{g.m_Name:26s} {', '.join(names)}")
    for c in t.m_Children: walk(c.read())
for o in env.objects:
    if o.type.name == "GameObject" and o.assets_file.name == "resources.assets":
        g = o.read()
        if g.m_Name != "SmallFighter1": continue
        t = next((c.component for c in g.m_Component if c.component.type.name == "Transform"), None)
        if t and not t.read().m_Father.path_id: walk(t.read()); break
