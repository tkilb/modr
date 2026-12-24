exec(open("/tmp/claude-1000/s/243423780659/scratchpad/close.py").read().split("aim = Vector")[0])
from mathutils import Vector
cam.lens = 60; sc.render.resolution_x, sc.render.resolution_y = 900, 600
aim = Vector((0, 4.5, -.6)); co.location = aim + Vector((-6, 6, -3)).normalized()*10; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
def shot(n): sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/var_{n}.png"; bpy.ops.render.render(write_still=True)
for o in bpy.data.objects:
    if o.name.startswith("chine"): o.hide_render = True
shot("1_no_glow")
b = bpy.data.objects["body"]; b.visible_shadow = False
shot("2_no_body_shadow")
b.visible_shadow = True
for p in b.data.polygons: p.use_smooth = False
shot("3_flat_shaded")
for p in b.data.polygons: p.use_smooth = True
for o in bpy.data.objects:
    if o.type == "MESH" and o is not b: o.hide_render = True
shot("4_body_only")
from collections import Counter
print("INFO sharp edges", sum(e.use_edge_sharp for e in b.data.edges), "of", len(b.data.edges), "custom normals", b.data.has_custom_normals, Counter(len(p.vertices) for p in b.data.polygons).most_common(5), [m.type for m in b.modifiers])
