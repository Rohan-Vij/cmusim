"""Read-only: SIGN_ text props and faces near the signs."""
import bpy
for o in bpy.data.objects:
    if o.name.startswith("SIGN_"): print("SIGNTXT", o.name, repr(o.get("text")), o.get("cm_collide"))
