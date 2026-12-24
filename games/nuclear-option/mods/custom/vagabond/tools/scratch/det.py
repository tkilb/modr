exec(open("/tmp/claude-1000/s/243423780659/scratchpad/close.py").read().split("aim = Vector")[0])
from mathutils import Vector
cam.lens = 60
for n, aim, d, dist in (("main_well", (1.6, -4.5, -.4), (4, 5, -5), 7), ("nose_well", (0, 4.0, -1.0), (5, 3, -4), 6), ("gun", (1.2, .65, .2), (3, 3, 5), 5), ("bay_edges", (0, -2.5, -.8), (3, 2, -6), 12), ("fins", (0, -7.8, 1.0), (-1, -0.001, .02), 14)):
    aim = Vector(aim); co.location = aim + Vector(d).normalized()*dist; co.rotation_euler = (aim - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"/tmp/claude-1000/s/243423780659/scratchpad/det_{n}.png"; bpy.ops.render.render(write_still=True)
