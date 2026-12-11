#!/bin/sh
# render the named views (src/_views.txt) inside the render lock: sh render_all.sh <suffix> [names...]
cd C:/Users/Rohan/Documents/code/2026/cmusim
SUF=$1; shift
node scripts/render-lock.mjs acquire cathedral_of_learning >/dev/null
while read name eye tgt lens; do
  case " $* " in *" $name "*) ;; *) [ $# -gt 0 ] && continue;; esac
  timeout 300 "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cathedral_of_learning.blend \
    --python blender/scripts/render_view.py -- --out C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/cathedral_of_learning/renders/f_${name}_${SUF}.png \
    --eye $eye --target $tgt --lens $lens --size 960x720 --hide-ref --engine EEVEE >/dev/null 2>&1
  echo "rendered $name"
done < blender/reference/cathedral_of_learning/src/_views.txt
node scripts/render-lock.mjs release cathedral_of_learning >/dev/null
