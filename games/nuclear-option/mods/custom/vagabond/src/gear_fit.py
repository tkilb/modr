# how far the folded gear sticks out of the skin, and whether the nose gear hits the lift fan duct
pose(0, 0, 1); bpy.context.view_layer.update()
sv, sf = [], []
for o in scene.collection.objects:
    if o.type == "MESH" and o.name.startswith(("body", "wing", "boom", "cheek", "nacelle", "bay_door", "well_door", "fan_door_L", "fan_door_R")):
        sf += [[i + len(sv) for i in p.vertices] for p in o.data.polygons]; sv += [o.matrix_world @ v.co for v in o.data.vertices]
skin = BVHTree.FromPolygons(sv, sf)
for label, names in (("main", MAIN["L"] + MAIN["R"]), ("nose", NOSE)):
    above = below = 0.0; outside = 0
    for n in names:
        for v in (core[n].matrix_world @ q.co for q in core[n].data.vertices):
            hi = skin.ray_cast(Vector((v.x, v.y, 3)), Vector((0, 0, -1)))[0]
            los = [skin.ray_cast(Vector((v.x + dx, v.y + dy, -3)), Vector((0, 0, 1)))[0] for dx, dy in ((0, 0), (.012, 0), (-.012, 0), (0, .012), (0, -.012))]
            lo = min((h for h in los if h), key=lambda h: h.z, default=hi)     # the lowest of five: one ray can slip through the 6 mm seams of a door
            if not hi: outside += 1; continue
            above = max(above, v.z - hi.z); below = max(below, lo.z - v.z)
    print(f"GEAR {label} folded: out above {above:.2f} m, below {below:.2f} m, points outside outline {outside}")
duct = tree(scene.collection.objects["fan_duct"])
print("GEAR nose hits lift fan duct:", any(tree(core[n], core[n].matrix_world.copy()).overlap(duct) for n in NOSE))
pose(0); bpy.context.view_layer.update()
