# The gear for the game, run at the end of the build: every moving part's mesh as built, and where the approved timeline puts it
# at GEAR_STEPS + 1 points from down (0) to up (1). Axes are the game's (x right, y up, z forward), as src/poc_mesh.py.
import json
GEAR_STEPS, LIFT = 100, 0.22
_parts = sorted((o for o in scene.collection.objects if o.type == "MESH" and o.name.startswith(("main_", "nose_", "well_door"))), key=lambda o: o.name)
_P = Matrix(((1, 0, 0, 0), (0, 0, 1, LIFT), (0, 1, 0, 0), (0, 0, 0, 1)))       # Blender to the game; it mirrors, so triangles flip
_Q = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
_frames = {o.name: [] for o in _parts}
for i in range(GEAR_STEPS + 1):
    pose(0, 0, i/GEAR_STEPS); bpy.context.view_layer.update()
    for o in _parts:
        m = _P @ o.matrix_world @ _Q                                          # takes the exported vertices to their place
        _frames[o.name].append([round(x, 5) for row in m[:3] for x in row])
pose(0); bpy.context.view_layer.update()
_out = []
for o in _parts:
    me = o.data; me.calc_loop_triangles()
    _out.append(dict(name=o.name, vertices=[[round(v.co.x, 5), round(v.co.z, 5), round(v.co.y, 5)] for v in me.vertices],
                     triangles=[[t.vertices[0], t.vertices[2], t.vertices[1]] for t in me.loop_triangles],
                     materials=[t.material_index for t in me.loop_triangles], paint=[m.name for m in me.materials], frames=_frames[o.name]))
with open(os.path.join(ROOT, "plugin", "vagabond_gear.json"), "w") as f: json.dump(dict(steps=GEAR_STEPS, parts=_out), f)
_moved = [p["name"] for p in _out if p["frames"][0] != p["frames"][-1]]
print("GEAR export:", len(_out), "parts,", len(_moved), "move,", "still:", sorted(set(p["name"] for p in _out) - set(_moved)))
