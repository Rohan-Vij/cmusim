"""render_view.py with the massing hidden (finds holes in the facade skin). Same args as render_view.py."""
import bpy
for o in bpy.data.collections["RUSKIN_HALL_MASSING"].objects:
    o.hide_render = True
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/render_view.py").read())
