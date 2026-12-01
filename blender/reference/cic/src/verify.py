# Run the shared lidar check on the CIC collection:  blender -b blender/cic.blend --python blender/reference/cic/src/verify.py
import json
g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/cic/ref.json", "MODEL_COLLECTION": "CIC", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
print("VERIFY " + json.dumps(g["result"]))
