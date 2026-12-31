# The model for the in-game proof of concept (plugin/): without the gear and its doors (src/gear_export.py,
# they move), the stores and the fan. Raised so the canopy and ground line match the Vagrant it is drawn over.
import struct, bmesh
LIFT = 0.22
pose(0, 0, 1); bpy.context.view_layer.update()
# what opens for the hover: not in the still mesh, but exported on its own below, with how it moves
VTOL = [top_door, door_L, door_R] + vent_parts + [o for o, *_ in tip_plates]
VTOL_NAMES = {o.name for o in VTOL}
# The pilot sits under the canopy, so the skin there is cut away above its sill. Blender's model keeps it: the canopy
# hides it there, but in game the eye point would be inside the spine and nose.
glass = [core["canopy"].matrix_world @ v.co for v in core["canopy"].data.vertices]
cover = tree(core["canopy"], core["canopy"].matrix_world.copy())
def in_cockpit(p):
    near = [v.z for v in glass if abs(v.y - p.y) < .25]
    return bool(near) and p.z > min(near) - .03 and cover.ray_cast(p, Vector((0, 0, 1)))[0] is not None
def gather(o, groups):                                      # o's triangles into groups by paint; returns how many the cockpit cut
    cut = 0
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
    return cut
groups, cut = {}, 0
for o in scene.collection.objects:
    if o.type != "MESH" or o.name in core or o.name in VTOL_NAMES or o.name.startswith(("missile", "store", "pylon", "fan_vane", "well_door")): continue
    cut += gather(o, groups)
def write_groups(f, groups):
    f.write(struct.pack("<i", len(groups)))
    for m, (verts, _, idx) in groups.items():
        b = m.node_tree.nodes["Principled BSDF"].inputs
        f.write(struct.pack("<5f", *b["Base Color"].default_value[:3], b["Metallic"].default_value, b["Roughness"].default_value))
        f.write(struct.pack("<i", len(verts))); f.write(b"".join(struct.pack("<6f", *v) for v in verts))
        f.write(struct.pack(f"<i{len(idx)}i", len(idx), *idx))
with open(os.path.join(ROOT, "plugin", "vagabond.mesh"), "wb") as f: write_groups(f, groups)
print("MESH plugin:", len(groups), "materials,", sum(len(g[2]) for g in groups.values())//3, "triangles")
print("MESH cockpit: cut", cut, "triangles; nozzle exits at x", round(NX, 3), "y", round(EXIT_Y, 3), "z", round(EXIT_Z + LIFT, 3))
# The hover's moving parts (unity/Editor/VagabondMod.cs) and how each moves from shut at every step on the way to open (built
# into the plugin, tools/gear). Same axes and file layout as the gear's (tools/gear_bin.py)
VTOL_STEPS = 100
pose(0); bpy.context.view_layer.update()
_P = Matrix(((1, 0, 0, 0), (0, 0, 1, LIFT), (0, 1, 0, 0), (0, 0, 0, 1)))
_shut = {o.name: o.matrix_world.copy() for o in VTOL}
def text(s): return struct.pack("<B", len(s)) + s.encode()
with open(os.path.join(ROOT, "plugin", "vagabond_vtol.bin"), "wb") as f:
    f.write(struct.pack("<i", len(VTOL)))
    for o in VTOL:
        own = {}; gather(o, own); f.write(text(o.name)); write_groups(f, own)
_frames = {o.name: [] for o in VTOL}
for i in range(VTOL_STEPS + 1):
    pose(i/VTOL_STEPS); bpy.context.view_layer.update()
    for o in VTOL:
        m = _P @ o.matrix_world @ _shut[o.name].inverted() @ _P.inverted()
        _frames[o.name].append([x for row in m[:3] for x in row])
with open(os.path.join(ROOT, "plugin", "vagabond_vtol.frames"), "wb") as f:
    f.write(struct.pack("<ii", len(VTOL), VTOL_STEPS + 1))
    for name, frames in _frames.items():
        f.write(text(name))
        for m in frames: f.write(struct.pack("<12f", *m))
print("VTOL export:", len(VTOL), "moving parts")
