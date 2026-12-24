exec(open("/tmp/claude-1000/s/243423780659/scratchpad/close.py").read().split("aim = Vector")[0])
from mathutils import Vector
cam.lens = 60
aim = Vector((0, -6.6, 0))
for n, d in (("above", (-2.5, -4, 8)), ("quarter", (-5, -8, 3.5))):
    co.location = aim + Vector(d).normalized()*11; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/tail_{n}.png"; bpy.ops.render.render(write_still=True)
