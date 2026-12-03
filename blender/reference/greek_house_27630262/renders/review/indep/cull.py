"""Backface-culled re-render of chosen multi.py views (read-only): faces with inverted normals show as holes."""
import bpy
bpy.context.scene.display.shading.show_backface_culling = True
exec(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/greek_house_27630262/renders/review/multi.py").read())
