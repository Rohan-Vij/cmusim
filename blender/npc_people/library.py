"""Clips and bodies from a .blend file, for build_people.py: motion capture or models can replace or join the authored
ones without a change to the renderer.

    blender -b --factory-startup --python blender/npc_people/build_people.py -- <raw dir> [--library file.blend]
    (default: blender/npc_people/library.blend, if there is one)

THE SKELETON. One armature named `Crowd`, at the origin, metres, facing -Y, Z up, in the rest pose of clips.BONES (arms
hanging, 1.78 m tall; `clips.BONES` has every head and tail). Bones by name, any roll:
    hips spine chest neck head, upper_arm forearm hand fingers (_L _R), thigh shin foot toe (_L _R), prop_a prop_b
A bone that is missing keeps its rest rotation. Only rotations are read, and of the hips (and the props) the position,
so retarget to these proportions first, with the feet at z = 0. Seated clips: the seat's middle is at the origin, the seat
clips.SEAT high.

A CLIP is an action named as in clips.CLIPS (it replaces that one) or anything new. Custom properties of the action:
    seconds   length (default: its frame range at the scene's fps); a loop's last frame is the first one again
    loop      default True
    kind      stand | gait | sit | ground | lie | over (default: the replaced clip's, else stand)
    mask      overlays: 1 left arm + 2 right arm + 4 neck and head + 8 spine and chest
    frames    samples kept (default: the replaced clip's, else 12 a second)
    speed     gaits: the ground speed (m/s) at which the feet stand still; the runtime scales the tempo from it
    contacts  gaits, optional: [side, from, to, ...] as phases 0..1, side 0 left, 1 right (for tools; not needed to play it)
A gait begins at the left foot's landing, so gaits blend in step. New names are used once src/npc/people/look.ts or
render.ts asks for them; replaced ones at once.

A PART (a head, a jacket, a whole body) is a mesh object named as in build_people.py's part() list (it replaces that one)
or anything new, in the armature's rest pose, with
    vertex groups  named as the bones (the three heaviest count)
    materials      named as the colour slots: skin hair top accent bottom shoes hat hand inner bag scarf prop ('fixed': the
                   material's own colour), then optionally a dot and a shade: `top.0.8`
    properties     ratio (triangles kept at level 1, default 0.25), kind (cloth face skin hair metal leather denim knit ...)
Slot `skin` with kind `face` gets the painted face, so such a head must have its eyes at (+-0.0315, z 1.667) and its mouth
at z 1.5885. Level 0 people should stay under about 9,000 triangles together, the file under 65,536 vertices.
"""
import bpy
from mathutils import Matrix, Quaternion, Vector

ARMATURE = "Crowd"


def load(path):
    """Append the file's actions, the armature and the meshes. -> (armature or None, actions, mesh objects)"""
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.actions = list(src.actions)
        dst.objects = list(src.objects)
    obs = [o for o in dst.objects if o]
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
    rig = next((o for o in obs if o.type == "ARMATURE" and o.name.split(".")[0] == ARMATURE), None)
    return rig, [a for a in dst.actions if a], [o for o in obs if o.type == "MESH"]


def _poses(rig, action, count, loop, clips):
    """The action at `count` samples: {bone: (rotation from its parent, offset from rest)} in the crowd's rest axes."""
    sc = bpy.context.scene
    rig.animation_data_create().action = action
    if getattr(action, "slots", None) and rig.animation_data.action_slot is None:
        rig.animation_data.action_slot = action.slots[0]
    a, b = action.frame_range
    out = []
    for i in range(count):
        t = a + (b - a) * (i / count if loop else i / max(1, count - 1))
        sc.frame_set(int(t), subframe=t - int(t))
        turn = {}
        for n in clips.NAMES:
            pb = rig.pose.bones.get(n)
            # how far the bone has turned from its rest, in the armature's axes: its roll drops out
            turn[n] = pb.matrix.to_3x3().normalized() @ pb.bone.matrix_local.to_3x3().inverted() if pb else None
        pose = {}
        for n in clips.NAMES:
            par = clips.PARENT[n]
            if turn[n] is None:
                turn[n] = turn[par].copy() if par else Matrix.Identity(3)
            q = ((turn[par].inverted() if par else Matrix.Identity(3)) @ turn[n]).to_quaternion()
            pb = rig.pose.bones.get(n)
            at = pb.matrix.translation - clips.HEAD[n] if pb and par is None else Vector()
            pose[n] = (q, at)
        out.append(pose)
    return out


def take_clips(rig, actions, clips):
    """Replace and add to clips.CLIPS; gaits' speeds go to clips.SPEEDS, given contacts to clips.CONTACTS."""
    if rig is None:
        return []
    old = {c[0]: c for c in clips.CLIPS}
    fps = bpy.context.scene.render.fps
    names = []
    for act in actions:
        name = act.name
        o = old.get(name)
        seconds = float(act.get("seconds", (act.frame_range[1] - act.frame_range[0]) / fps))
        loop = bool(act.get("loop", o[3] if o else True))
        frames = int(act.get("frames", o[1] if o else max(2, round(seconds * 12))))
        kind = str(act.get("kind", o[4] if o else "stand"))
        poses = _poses(rig, act, frames, loop, clips)

        def pose(p, poses=poses, n=frames if loop else frames - 1):
            for b, (q, at) in poses[min(len(poses) - 1, round(p * n))].items():
                clips.pb[b].rotation_quaternion = q.copy()
                clips.pb[b].location = at.copy()

        clip = (name, frames, seconds, loop, kind, int(act.get("mask", o[5] if o else 0)), pose)
        if o:
            clips.CLIPS[clips.CLIPS.index(o)] = clip
        else:
            clips.CLIPS.append(clip)
        if kind == "gait":
            clips.SPEEDS[name] = float(act["speed"])
            if "contacts" in act:
                clips.CONTACTS[name] = [float(x) for x in act["contacts"]]
        names.append(name)
    return names


def part_mesh(ob, bone_names, slots):
    """The object's mesh as build_people.py wants it: vertices split per material, groups in bone order, slot attributes."""
    src = ob.data
    group = {g.index: g.name for g in ob.vertex_groups}
    look = []
    for m in src.materials:
        bits = m.name.split(".", 1)
        shade = float(bits[1]) if len(bits) > 1 and bits[1].replace(".", "", 1).isdigit() and not bits[1].isdigit() else 1.0
        look.append((slots[bits[0]], shade, tuple(m.diffuse_color)))
    look = look or [(slots["top"], 1.0, (1, 1, 1, 1))]
    verts, faces, index, of = [], [], {}, []
    for f in src.polygons:
        ids = []
        for v in f.vertices:
            k = (v, f.material_index)
            if k not in index:
                index[k] = len(verts)
                verts.append(ob.matrix_world @ src.vertices[v].co)
                of.append(k)
            ids.append(index[k])
        faces.append(ids)
    me = bpy.data.meshes.new(ob.name)
    me.from_pydata(verts, [], faces)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=0.96)
    slot = me.attributes.new("_CMSLOT", "FLOAT", "POINT").data
    shade = me.attributes.new("_CMSHADE", "FLOAT", "POINT").data
    col = me.attributes.new("Col", "FLOAT_COLOR", "POINT").data
    tmp = bpy.data.objects.new("tmp", me)
    groups = [tmp.vertex_groups.new(name=n) for n in bone_names]
    for i, (v, m) in enumerate(of):
        slot[i].value, shade[i].value, col[i].color = look[m]
        for g in src.vertices[v].groups:
            if group[g.group] in bone_names:
                groups[bone_names.index(group[g.group])].add([i], g.weight, "REPLACE")
    bpy.data.objects.remove(tmp)
    return me
