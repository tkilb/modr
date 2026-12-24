import bpy
def mat(rgb):
    m = bpy.data.materials.new("x"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .8; return m
C = {"boom": (1,0,0), "body_deck": (0,1,0), "body_tail": (1,1,0), "wall": (0,0,1), "nacelle": (1,0,1), "liner": (0,1,1), "wing": (1,.4,0), "cheek": (1,1,1), "bay_door": (.3,0,.6)}
for o in bpy.data.objects:
    if o.type != "MESH": continue
    for k, v in C.items():
        if o.name.startswith(k):
            o.data.materials.clear(); o.data.materials.append(mat(v))
            for p in o.data.polygons: p.material_index = 0
exec(open("/tmp/claude-1000/s/243423780659/scratchpad/tail.py").read().replace("tail_{n}", "col_{n}"))
