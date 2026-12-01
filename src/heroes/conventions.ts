/**
 * Naming rules shared between the hero-building kit (blender/scripts/kit, export_glb.py) and the
 * runtime (HeroManager, proxies, archLighting, ColliderSet). A glb that follows them gets its proxies
 * straight from the file; one that doesn't (today's tepper.glb) gets runtime fallbacks.
 *
 *   SHADOW_<SLUG>      low-poly shadow caster. Becomes the layer-3 shadow proxy and the LOD1 shell.
 *                      Fallback: every visual triangle merged into one mesh.
 *   COLLIDER_<SLUG>    collision proxy (userData.collider = 'proxy': it replaces the hero's other
 *                      meshes in the ColliderSet). Fallback: the full visual geometry.
 *   SIGN_<n>           signage / lettering, kept as its own mesh and listed in root.userData.signs.
 *   materials named *Glass* / *SpandrelGlass* / *Vault* / *Atrium* are glazing (archLighting).
 *   _GLASSID           optional per-vertex float baked by the kit: 1 = open glazing (curtain wall,
 *                      lobby, atrium; lit as a whole at night), 0 = punched window. When present the
 *                      runtime skips its own glass classification (no de-indexing, no union-find).
 *                      GLTFLoader lower-cases custom attribute names, so it arrives as `_glassid`.
 */

export const SHADOW_PREFIX = 'SHADOW_';
export const COLLIDER_PREFIX = 'COLLIDER_';
export const SIGN_PREFIX = 'SIGN_';
/** three.js name of the glTF `_GLASSID` attribute */
export const GLASS_ID_ATTRIBUTE = '_glassid';

/** The layer the sun's shadow camera sees in addition to layer 0 (C2: SHADOW_PROXY_LAYER). */
export const SHADOW_PROXY_LAYER = 3;

export const isShadowNode = (name: string) => name.toUpperCase().startsWith(SHADOW_PREFIX);
export const isColliderNode = (name: string) => name.toUpperCase().startsWith(COLLIDER_PREFIX);
export const isSignNode = (name: string) => name.toUpperCase().startsWith(SIGN_PREFIX);

/** Does a node (or any ancestor up to `stop`) carry the given convention? */
export function nodeRole(o: { name: string; parent: unknown }, stop: unknown): 'shadow' | 'collider' | 'sign' | null {
  for (let n = o as { name: string; parent: unknown } | null; n && n !== stop; n = n.parent as typeof n) {
    if (isShadowNode(n.name)) return 'shadow';
    if (isColliderNode(n.name)) return 'collider';
    if (isSignNode(n.name)) return 'sign';
  }
  return null;
}

export type GlazingRole = 'atrium' | 'spandrel' | 'rail' | 'open' | null;

/** Is a material glazing, and which kind (night lighting treats them differently)? */
export function glazingRole(materialName: string): GlazingRole {
  const n = materialName.toLowerCase();
  if (!/glass|glazing|vault|atrium|window/.test(n)) return null;
  if (/vault|atrium/.test(n)) return 'atrium';
  if (/spandrel/.test(n)) return 'spandrel';
  if (/rail|fin|balustrade/.test(n)) return 'rail';
  return 'open';
}

/** Material names the merged glazing classes get; archLighting's name tests still apply to them. */
export const GLAZING_CLASS_NAME: Record<Exclude<GlazingRole, null>, string> = {
  atrium: 'HeroGlassAtrium',
  spandrel: 'HeroSpandrelGlass',
  rail: 'HeroGlassRail',
  open: 'HeroGlass',
};
