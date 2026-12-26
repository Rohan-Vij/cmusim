// The page of scripts/sign-atlas.mjs: every sign face of the app, drawn into the atlas by the app's own code.
import * as THREE from 'three';
import { packedHero, packedLod0 } from '../src/heroes/pack';
import { attachHeroSigns, buildSignText, groundFontsReady, signTextInfo, textAtlas } from '../src/render/text';

type Face = ReturnType<typeof textAtlas>['face'];
type Request = { args: Parameters<Face>; drawn: boolean; hero: string | null };

async function run(shuffle: number) {
  await groundFontsReady();
  const json = async (f: string) => (await fetch(`/data/${f}`)).json();
  const [land, { buildings }] = await Promise.all([json('landscape.json'), json('buildings.json')]);
  const A = textAtlas(), face = A.face.bind(A), list: Request[] = [];
  let hero: string | null = null;
  A.face = ((...args) => { const r = face(...args); list.push({ args, drawn: !!r, hero }); return r; }) as Face;
  buildSignText(land, () => 0);
  // heroes in some order, as a player meets them (they register their signs as they stream in)
  const heroes = (buildings as { id: string; name?: string; model?: string }[]).filter((b) => b.model);
  let seed = shuffle;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  if (shuffle) for (let i = heroes.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [heroes[i], heroes[j]] = [heroes[j], heroes[i]]; }
  const missing: string[] = [];
  for (const b of heroes) {
    const [far, near] = await Promise.all([packedHero(b.id), packedLod0(b.id)]);
    if (!far || !near) { missing.push(b.id); continue; }
    hero = b.name || b.id;
    const slug = b.model!.replace(/^.*\//, '').replace(/\.glb$/, '');
    const root = Object.assign(new THREE.Group(), { localBox: far.box.clone().translate(far.origin.clone().negate()) });
    root.userData.hero = { id: b.id, slug };
    root.add(near.group);
    attachHeroSigns(root, { addMeshHook: (_r, hook) => { for (const m of [...near.group.children]) hook(m as THREE.Mesh); return true; } });
    await new Promise((r) => setTimeout(r)); // (the hook collects a hero's signs in a microtask)
  }
  return { info: signTextInfo(), list, missing };
}
(window as unknown as { signAtlas: typeof run }).signAtlas = run;
