// Build-only: bakes every hero building's glb into the hero pack (src/heroes/packFormat.ts) with the app's own code
// (src/heroes/bake.ts, run in Node through Vite), so the browser doesn't decode, merge and classify 181 models at load.
//   virtual:hero-pack   → the PackManifest (null on the dev server, where the app reads the glbs)
//   dist/assets/pack/   → far-<n>-<hash>.bin (shells, proxies; nearest to the default spawn first), <name>-<hash>.bin (LOD0)
// Results are cached in .vite/hero-pack by the hash of the models and of the source that turns them into meshes.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { runnerImport } from 'vite';

const ID = 'virtual:hero-pack', RESOLVED = '\0' + ID;
const FAR_FILES = 6;
const SOURCES = ['src/heroes', 'src/render/archLighting.ts', 'src/render/materials.ts', 'src/render/streaks.ts', 'src/physics/colliders.ts', 'scripts/vite-hero-pack.mjs'];

const files = (root, p) => {
  const f = path.join(root, p);
  return fs.statSync(f).isDirectory() ? fs.readdirSync(f).sort().map((n) => path.join(f, n)).filter((n) => fs.statSync(n).isFile()) : [f];
};
const sha = (...parts) => { const h = crypto.createHash('sha256'); for (const p of parts) h.update(p); return h.digest('hex').slice(0, 10); };

export async function bakePack(root, log = () => {}) {
  const heroes = JSON.parse(fs.readFileSync(path.join(root, 'public/data/buildings.json'), 'utf8')).buildings.filter((b) => b.model);
  const spawn = JSON.parse(fs.readFileSync(path.join(root, 'public/data/places.json'), 'utf8')).spawn ?? { x: 0, y: 0 };
  const near = (b) => Math.min(...b.parts.flatMap((p) => p.outer.map(([x, y]) => Math.hypot(x - spawn.x, y - spawn.y))), Infinity);
  const input = heroes.map((b) => ({
    id: b.id, model: b.model, file: path.join(root, 'public', b.model), d: near(b),
    lit: !(b.hero?.lighting?.off ?? b.lighting?.off),
  })).filter((h) => fs.existsSync(h.file)).sort((a, b) => a.d - b.d);
  const code = sha(...SOURCES.flatMap((p) => files(root, p)).map((f) => fs.readFileSync(f)));
  for (const h of input) { h.glb = fs.readFileSync(h.file); h.key = sha(code, h.id, String(h.lit), h.glb); }

  const cache = path.join(root, '.vite/hero-pack');
  fs.mkdirSync(cache, { recursive: true });
  const out = { manifest: { far: [], lod0: {} }, files: [] };
  // far files hold about the same number of glb bytes each
  const total = input.reduce((n, h) => n + h.glb.length, 0);
  const groups = [[]];
  let acc = 0;
  for (const h of input) {
    if (acc > (total / FAR_FILES) * groups.length) groups.push([]);
    groups[groups.length - 1].push(h);
    acc += h.glb.length;
  }
  let bake = null;
  const t0 = Date.now();
  for (const [i, g] of groups.entries()) {
    const farName = `far-${i}-${sha(...g.map((h) => h.key))}.bin`;
    const lodName = (h) => `${path.basename(h.model, '.glb')}-${h.key}.bin`;
    const names = [farName, ...g.map(lodName)];
    if (!names.every((n) => fs.existsSync(path.join(cache, n)))) {
      if (!bake) {
        globalThis.self ??= globalThis;
        const { MeshoptEncoder } = await import('meshoptimizer');
        await MeshoptEncoder.ready;
        const { module } = await runnerImport(path.join(root, 'src/heroes/bake.ts'), { root, configFile: false, logLevel: 'warn', plugins: [{ name: 'no-pack', resolveId: (id) => (id === ID ? RESOLVED : null), load: (id) => (id === RESOLVED ? 'export default null;' : null) }] });
        bake = (list) => module.bakeHeroes(list, MeshoptEncoder);
      }
      const r = await bake(g.map((h) => ({ id: h.id, model: h.model, lit: h.lit, glb: h.glb.buffer.slice(h.glb.byteOffset, h.glb.byteOffset + h.glb.byteLength) })));
      fs.writeFileSync(path.join(cache, farName), r.far);
      for (const h of g) fs.writeFileSync(path.join(cache, lodName(h)), r.lod0.get(h.id));
    }
    out.manifest.far.push({ file: `assets/pack/${farName}`, ids: g.map((h) => h.id) });
    for (const h of g) out.manifest.lod0[h.id] = `assets/pack/${lodName(h)}`;
    for (const n of names) out.files.push({ fileName: `assets/pack/${n}`, source: fs.readFileSync(path.join(cache, n)) });
  }
  const keep = new Set(out.files.map((f) => path.basename(f.fileName)));
  for (const n of fs.readdirSync(cache)) if (!keep.has(n)) fs.unlinkSync(path.join(cache, n));
  const mb = (l) => (l.reduce((n, f) => n + f.source.length, 0) / 1e6).toFixed(1);
  log(`hero pack: ${input.length} heroes, far ${mb(out.files.filter((f) => /\/far-/.test(f.fileName)))} MB in ${groups.length} files, LOD0 ${mb(out.files.filter((f) => !/\/far-/.test(f.fileName)))} MB (glb ${(total / 1e6).toFixed(1)} MB), ${bake ? `baked in ${((Date.now() - t0) / 1000).toFixed(1)} s` : 'cached'}`);
  return out;
}

export default function heroPack() {
  let config;
  return {
    name: 'cmusim-hero-pack',
    configResolved(c) { config = c; },
    resolveId(id) { return id === ID ? RESOLVED : null; },
    async load(id) {
      if (id !== RESOLVED) return null;
      if (config.command !== 'build') return 'export default null;';
      const { manifest, files: list } = await bakePack(config.root, (m) => config.logger.info(m));
      for (const f of list) this.emitFile({ type: 'asset', ...f });
      return `export default ${JSON.stringify(manifest)};`;
    },
  };
}
