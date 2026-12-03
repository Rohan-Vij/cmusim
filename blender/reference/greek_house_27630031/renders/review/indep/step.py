import bpy, bmesh, math
TH = math.radians(-24.3); C, S = math.cos(TH), math.sin(TH)
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/greek_house_27630031/renders/review/indep/probe.py").read().split("root = ")[0])
for name in ("F_RearE_E_skin", "F_RearW_W_skin"):
    o = bpy.data.objects[name]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    vs = [v for v in bm.verts if 18.0 < v.co.z < 18.6 or v.co.z < 18.0 and False]
    # isolate the step: verts whose u > 291.36 (E) or u < 276.2 (W) and z < 18.6
    if name.endswith("E_skin"): vs = [v for v in bm.verts if G(v.co.x, v.co.y)[0] > 291.40 and v.co.z < 18.7]
    else: vs = [v for v in bm.verts if G(v.co.x, v.co.y)[0] < 276.12 and v.co.z < 18.2]
    us = [G(v.co.x, v.co.y) for v in vs]
    print("STEP", name, "u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f" % (min(a for a, b in us), max(a for a, b in us), min(b for a, b in us), max(b for a, b in us), min(v.co.z for v in vs), max(v.co.z for v in vs)),
          "dem", [round(gz(v.co.x, v.co.y), 2) for v in vs if v.co.z == min(w.co.z for w in vs)])
