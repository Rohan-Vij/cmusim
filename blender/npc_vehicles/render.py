"""Contact renders of the built vehicles for review (build_vehicles.py --render <dir>)."""
import math
import os

import bpy
from mathutils import Vector

import kit

PAINTS = ["#8b1a1f", "#c9cccf", "#1f3a5f", "#3c4044", "#e8e8e6", "#4d5a4a", "#e8e8e6", "#e8e8e6", "#e9eaea", "#e9eaea", "#e9eaea", "#7a9a9a"]


def to_object(m, name, paint, glass=False):
    me = bpy.data.meshes.new(name)
    n = len(m.p) // 3
    me.from_pydata(m.p, [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    sub = {kit.PAINT: paint, kit.PAINT2: "#24508a", kit.SHIRT: "#7a3b3b", kit.SKIN: "#c08a68", kit.HAIR: "#2b1d14"}
    sub = {k: kit.lin(v) for k, v in sub.items()}
    for i in range(len(m.p)):
        c = m.c[i]
        if m.k[i] in sub:
            c = [a * b for a, b in zip(sub[m.k[i]], c)]
        col.data[i].color = (*c, 1)
    me.normals_split_custom_set([Vector(q).normalized() if Vector(q).length > 0 else (0, 0, 1) for q in m.n])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    a = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    mat.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .06 if glass else .35
    if glass:
        b.inputs["Alpha"].default_value = .45
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def sheet(models, out, types):
    os.makedirs(out, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 900, 520
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (.55, .65, .8, 1)
    bg.inputs[1].default_value = .8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (.7, .3, .6)
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=80)
    g = bpy.data.materials.new("g")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.12, .12, .125, 1)
    bpy.context.object.data.materials.append(g)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 40
    sc.view_settings.view_transform = "Standard"
    for k, (id_, lods) in enumerate(models.items()):
        for lod, (solid, glass) in enumerate(lods):
            obs = [to_object(solid, "s", PAINTS[k % len(PAINTS)])]
            if glass.tri:
                obs.append(to_object(glass, "g", "#ffffff", True))
            ys = [p[1] for p in solid.p]
            mid, r = (min(ys) + max(ys)) / 2, max(4.6, (max(ys) - min(ys)) * 1.12)
            for name, az, el in (("front", 35, 14), ("rear", 215, 16), ("side", 90, 6), ("top", 50, 48)):
                if lod == 1 and name != "front":
                    continue
                a, e = math.radians(az), math.radians(el)
                at = Vector((0, mid, .75))
                cam.location = at + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * r * 1.25
                cam.rotation_euler = (at - cam.location).to_track_quat("-Z", "Y").to_euler()
                sc.render.filepath = os.path.join(out, f"{id_}_{lod}_{name}.png")
                bpy.ops.render.render(write_still=True)
            for o in obs:
                bpy.data.objects.remove(o)
