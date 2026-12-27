# The model for the in-game proof of concept (plugin/): gear doors shut, without the gear, stores and fan,
# which stay the game's own. Raised so the canopy and ground line match the Vagrant it is drawn over.
import struct, bmesh
LIFT = 0.22
pose(0, 0, 1); bpy.context.view_layer.update()
# The pilot sits under the canopy, so the skin there is cut away above its sill. Blender's model keeps it: the canopy
# hides it there, but in game the eye point would be inside the spine and nose.
glass = [core["canopy"].matrix_world @ v.co for v in core["canopy"].data.vertices]
cover = tree(core["canopy"], core["canopy"].matrix_world.copy())
def in_cockpit(p):
    near = [v.z for v in glass if abs(v.y - p.y) < .25]
    return bool(near) and p.z > min(near) - .03 and cover.ray_cast(p, Vector((0, 0, 1)))[0] is not None
groups, cut = {}, 0
for o in scene.collection.objects:
    if o.type != "MESH" or o.name in core or o.name.startswith(("missile", "store", "pylon", "fan_vane")): continue
    # Blender draws both sides of a face, the game only the front, and some mirrored parts are inside out
    me, mw = o.data.copy(), o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    rot, normals = mw.to_3x3(), me.corner_normals
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        if in_cockpit(sum((mw @ me.vertices[me.loops[l].vertex_index].co for l in t.loops), Vector()) / 3):
            cut += 1
            continue
        verts, seen, idx = groups.setdefault(me.materials[t.material_index], ([], {}, []))
        for loop in (t.loops[0], t.loops[2], t.loops[1]):        # Y-up swaps the handedness, so the winding flips
            p = mw @ me.vertices[me.loops[loop].vertex_index].co
            n = (rot @ normals[loop].vector).normalized()
            v = (p.x, p.z + LIFT, p.y, n.x, n.z, n.y)
            k = tuple(round(c, 4) for c in v)
            if k not in seen: seen[k] = len(verts); verts.append(v)
            idx.append(seen[k])
    bpy.data.meshes.remove(me)
with open(os.path.join(ROOT, "plugin", "vagabond.mesh"), "wb") as f:
    f.write(struct.pack("<i", len(groups)))
    for m, (verts, _, idx) in groups.items():
        b = m.node_tree.nodes["Principled BSDF"].inputs
        f.write(struct.pack("<5f", *b["Base Color"].default_value[:3], b["Metallic"].default_value, b["Roughness"].default_value))
        f.write(struct.pack("<i", len(verts))); f.write(b"".join(struct.pack("<6f", *v) for v in verts))
        f.write(struct.pack(f"<i{len(idx)}i", len(idx), *idx))
print("MESH plugin:", len(groups), "materials,", sum(len(g[2]) for g in groups.values())//3, "triangles")
print("MESH cockpit: cut", cut, "triangles; nozzle exits at x", round(NX, 3), "y", round(EXIT_Y, 3), "z", round(EXIT_Z + LIFT, 3))
pose(0); bpy.context.view_layer.update()
