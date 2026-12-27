AIM = Vector((0, -0.85, 0))
shot = studio(os.path.join(ROOT, "out"), AIM, 1.25); scene.cycles.samples = 64
def side(name, direction, scale):
    co = scene.camera; co.data.type = "ORTHO"; co.data.ortho_scale = scale * 1.25
    d = Vector(direction).normalized()*30; co.location = AIM + d; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(ROOT, "out", name+".png"); bpy.ops.render.render(write_still=True)
pose(0); bpy.context.view_layer.update()
shot("front_angle", (18, 22, 10)); shot("top", ortho=22); shot("front", (6, 30, 8)); side("side", (1, 0.0001, 0.0001), 17)
shot("rear_angle", (-17, -23, 11)); shot("high", (10, 8, 24), lens=70)
pose(1); bpy.context.view_layer.update(); shot("vtol_under", (15, -17, -12)); shot("vtol_angle", (18, 22, 10))
shot("vtol_rear", (-13, -26, -7)); shot("vtol_vents", (-7, -20, -20))
side("vtol_side", (1, 0.0001, 0.0001), 17)

pose(0); bpy.context.view_layer.update(); side("rear", (0.0001, -1, 0.0001), 15)
pose(0, 1); bpy.context.view_layer.update(); shot("bays_under", (12, 10, -14)); shot("bays_below", (0.01, -0.02, -40), lens=75)
side("bays_side", (1, 0.0001, -0.12), 9)
pose(0, 0, 1); bpy.context.view_layer.update(); shot("gear_up", (15, -17, -12))
