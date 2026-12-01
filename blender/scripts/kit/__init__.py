"""Reusable hero-building kit for headless Blender (nothing building-specific in here).

    kit.common   collection lookup, object walking, triangle/material stats, CLI args, JSON result lines
    kit.proxies  SHADOW_<SLUG> / COLLIDER_<SLUG> proxy meshes for export

Entry scripts in blender/scripts/ (hero.py, export_glb.py, verify_against_lidar.py, new_building.py) put
blender/scripts on sys.path and then `from kit import common, proxies`. Everything here works on whatever
.blend is open and never saves it. Conventions: ARCHITECTURE.md ("Hero buildings", "glb conventions").
"""
