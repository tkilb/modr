import bpy, math
from mathutils import Vector, Matrix
exec(open("src/gear.py").read().split("def _place")[0].split("_v = ")[0])
names = [o for o in bpy.data.objects if o.type == "MESH" and "gear" in o.name.lower() + " " and "_F" in o.name or o.name.endswith("wheel_F")]
def box(os_):
    p = [o.matrix_world @ v.co for o in os_ for v in o.data.vertices]
    return [(round(min(q[i] for q in p), 2), round(max(q[i] for q in p), 2)) for i in range(3)]
print("DOWN", [o.name for o in names], box(names))
top = max(names, key=lambda o: max(v.co.z for v in o.data.vertices))
vs = [v.co for v in bpy.data.objects["VTOLTrainer1_gear_F_sprung"].data.vertices]; t = max(v.z for v in vs); p = [v for v in vs if v.z > t-.12]; m = sum(p, Vector())/len(p)
T = Matrix.Translation(m) @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Translation(-m)
for o in names: o.matrix_world = T
bpy.context.view_layer.update(); print("UP", box(names), "mount", [round(c, 2) for c in m])
