exec(open("/tmp/claude-1000/s/243423780659/scratchpad/close.py").read().split("aim = Vector")[0])
from mathutils import Vector
cam.lens = 60
for n, aim, d in (("belly", (0, 4.5, -.6), (-6, 6, -3)), ("spine", (0, 1.0, .7), (-6, 2, 5))):
    aim = Vector(aim); co.location = aim + Vector(d).normalized()*10; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/diag_{n}.png"; bpy.ops.render.render(write_still=True)
