# plugin/vagabond_gear.json (src/gear_export.py) to two files:
#   vagabond_gear.bin     each leg part and door as it stands with the gear down, for unity/Editor/VagabondMod.cs
#   vagabond_gear.frames  how each has moved from there at every step, built into the gear plugin (tools/gear)
#   python3 tools/gear_bin.py
import json, os, struct
PLUGIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugin")
data = json.load(open(os.path.join(PLUGIN, "vagabond_gear.json"))); parts = data["parts"]
def text(s): return struct.pack("<B", len(s)) + s.encode()                  # as .NET's BinaryReader.ReadString
def moved(m, n):                                                             # n * inverse(m), both rigid 3x4
    R = [[sum(n[4*r + k]*m[4*c + k] for k in range(3)) for c in range(3)] for r in range(3)]
    return [x for r in range(3) for x in (*R[r], n[4*r + 3] - sum(R[r][c]*m[4*c + 3] for c in range(3)))]
with open(os.path.join(PLUGIN, "vagabond_gear.bin"), "wb") as f:
    f.write(struct.pack("<i", len(parts)))
    for p in parts:
        m = p["frames"][0]; at = [[sum(m[4*r + c]*v[c] for c in range(3)) + m[4*r + 3] for r in range(3)] for v in p["vertices"]]
        f.write(text(p["name"])); f.write(struct.pack("<i", 3*len(p["triangles"])))
        for t in p["triangles"]:                                             # corners not shared: flat faces
            for i in t: f.write(struct.pack("<3f", *at[i]))
with open(os.path.join(PLUGIN, "vagabond_gear.frames"), "wb") as f:
    f.write(struct.pack("<ii", len(parts), data["steps"] + 1))
    for p in parts:
        f.write(text(p["name"]))
        for n in p["frames"]: f.write(struct.pack("<12f", *moved(p["frames"][0], n)))
print("GEAR bin:", len(parts), "parts")
