import UnityPy, sys, warnings, re, struct
warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.28f1"
d = sys.argv[1] + "/NuclearOption_Data/"
env = UnityPy.load(d + "resources.assets", d + "globalgamemanagers.assets")
def strings(b):
    out, i = [], 0
    while i + 4 <= len(b):
        n = struct.unpack_from("<i", b, i)[0]
        if 2 <= n <= 200 and i+4+n <= len(b):
            try:
                t = b[i+4:i+4+n].decode("utf-8")
                if t.isprintable(): out.append(t); i += 4 + ((n+3) & ~3); continue
            except UnicodeDecodeError: pass
        i += 4
    return out
prefab = {}
for o in env.objects:
    if o.type.name == "GameObject" and o.assets_file.name == "resources.assets": prefab[o.path_id] = o
for o in env.objects:
    if o.type.name != "MonoBehaviour" or o.assets_file.name != "resources.assets": continue
    try:
        cls = o.parse_monobehaviour_head().m_Script.read().m_ClassName
        if cls not in ("MissileDefinition", "WeaponInfo"): continue
        raw = o.get_raw_data()
        refs = []
        for i in range(0, len(raw)-11, 4):
            fid, pid = struct.unpack_from("<iq", raw, i)
            if fid == 0 and pid in prefab: refs.append(prefab[pid].read().m_Name)
        s = strings(raw)
        print(cls, "|", " ~ ".join(x[:40] for x in s[:6]), "|", ",".join(dict.fromkeys(refs)))
    except Exception as e:
        print("skip", e)
