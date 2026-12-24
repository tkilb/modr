exec(open("/tmp/claude-1000/s/243423780659/scratchpad/close.py").read().split("aim = Vector")[0])
from mathutils import Vector
cam.lens = 60
for n, aim, d, dist in (("wing_root", (2.0, -3.8, 0), (6, 2, 6), 11), ("nose_gear", (0, 4.0, -1.1), (6, 4, -2.5), 7), ("humps", (0, -6.6, 0), (-2.5, -4, 8), 11)):
    aim = Vector(aim); co.location = aim + Vector(d).normalized()*dist; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/pol_{n}.png"; bpy.ops.render.render(write_still=True)
