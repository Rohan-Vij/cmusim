"""Review renders for henry_4626 (read-only: never saves the .blend). Adapted from the henry_4618 review.

    node scripts/render-lock.mjs acquire henry_4626
    blender -b blender/henry_4626.blend --python blender/reference/henry_4626/renders/review/multi.py -- <abs outdir> [view ...] [nonb]
    node scripts/render-lock.mjs release henry_4626
Views are placed in grid G of NOTES.md (origin (-186.85, 138.495), +5.31 deg; +u = E, +v = N toward Henry St) and a
heading in G (0 = +v, 90 = +u). REF is hidden except the terrain and REF_neighbors (pass "nonb" to hide it).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.31); C, S = math.cos(TH), math.sin(TH); OX, OY = -186.85, 138.495
d = json.load(open(ROOT + "/blender/reference/henry_4626/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
SHOWNB = "nonb" not in which
which = [w for w in which if w != "nonb"]
for o in list(bpy.data.collections["REF"].objects):
    o.hide_render = not (o.name == "REF_terrain" or (SHOWNB and o.name == "REF_neighbors"))
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(3.4, 6.5)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 10), 35, (1000, 1200))
for k in range(8):
    h = k * 45
    ex, ey = cx + 28 * math.sin(math.radians(h + 180)), cy + 28 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 34), (cx, cy, 10), 35, (1280, 900))
def eye(name, u, v, hdg, pitch, lens, dz=1.6, res=(1280, 900)):
    x, y = W(u, v); ze = gz(x, y) + dz
    a = math.radians(hdg)
    du, dv = math.sin(a), math.cos(a)
    dx, dy = du * C - dv * S, du * S + dv * C
    cp = math.cos(math.radians(pitch))
    V[name] = ((x, y, ze), (x + 30 * dx * cp, y + 30 * dy * cp, ze + 30 * math.sin(math.radians(pitch))), lens, res)
eye("pano_w", 0.23, 22.8, 155, 12, 20)       # pano DBf: front from in front of the W end
eye("pano_e", 10.3, 22.8, 210, 12, 20)       # pano -NSu: NE corner, porch, E wall + fire escape
eye("head", 3.4, 24.0, 180, 10, 22)          # front head-on from across Henry St
eye("porch", 3.4, 17.0, 180, 12, 16)         # porch close from the walk
eye("door", 1.4, 15.8, 175, 8, 18)           # steps + door
eye("drive", 9.5, 9.0, 255, 14, 16)          # E wall from the drive
eye("fire", 10.0, 2.0, 285, 20, 18)          # fire escape + SE corner
eye("rear", 3.0, -12.0, 0, 12, 20)           # rear ell from the back yard
eye("rear_se", 11.0, -8.0, 315, 14, 20)      # rear SE
eye("slot", -1.0, 24.0, 180, 10, 20)         # from Henry St into the W gap to way/543159704
# Street View matches (G heading = Google heading + 5.31; Google "fov" is the vertical fov: lens = 18 / (tan(fov / 2) * 1536 / 639); camera 2.5 m above the road)
eye("sv_e", 10.3, 22.8, 210.3, 15, 20.6, 2.5, (1536, 639))   # pano -NSu heading 205 pitch 15 fov 40
eye("sv_e2", 10.3, 22.8, 227.3, 0, 23.7, 2.5, (1536, 639))   # pano -NSu heading 222 pitch 0 fov 35
eye("sv_w", 0.23, 22.8, 170.3, 0, 16.06, 2.5, (1536, 639))    # pano DBf heading 165 pitch 0 fov 50
eye("drive2", 13.0, 10.0, 250, 18, 18)
eye("fire2", 13.5, 1.0, 290, 22, 18)
V["slot_top"] = (W(-8.0, 20.0) + (30.0,), W(-1.0, 8.0) + (12.0,), 24, (1280, 900))
V["se_top"] = (W(12.0, 0.0) + (22.0,), W(6.2, 3.5) + (13.0,), 24, (1280, 900))
for n in (which or list(V)):
    e, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
