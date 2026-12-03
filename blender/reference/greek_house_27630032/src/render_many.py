# Runs blender/scripts/render_view.py once per line of a views file (lines from views.py) in ONE Blender session.
# blender -b blender/greek_house_27630032.blend --python .../render_many.py -- <views.txt> [name,name...]
import sys
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
a = sys.argv[sys.argv.index("--") + 1:]
only = set(a[1].split(",")) if len(a) > 1 else None
code = open(ROOT + "/blender/scripts/render_view.py").read()
for line in open(a[0]):
    p = line.split()
    if not p or (only and p[0] not in only):
        continue
    sys.argv = ["blender", "--"] + p[1:]
    exec(code, {"__name__": "__rv__"})
