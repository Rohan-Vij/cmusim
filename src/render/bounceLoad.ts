import { splitFile, unpackBody, type BounceData } from './bounceGrid';

/** what the runtime keeps: the fine set as uploaded (slice 0 = the base map), the coarse set to blend for the sun */
export interface LoadedBounce { data: Pick<BounceData, 'h' | 'sky' | 'red' | 'blue' | 'sun'>; vis: Uint8Array<ArrayBuffer> }

export async function loadBounce(url: string): Promise<LoadedBounce> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  const { h, deflated } = splitFile(new Uint8Array(await res.arrayBuffer()));
  const stream = new Blob([deflated as Uint8Array<ArrayBuffer>]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
  const d = unpackBody(h, new Uint8Array(await new Response(stream).arrayBuffer()));
  const slice = h.nx * h.nz * 4, vis = new Uint8Array(slice + d.vis.length);
  for (let i = 0; i < d.base.length; i++) vis[i * 4] = d.base[i];
  vis.set(d.vis, slice);
  return { data: { h, sky: d.sky, red: d.red, blue: d.blue, sun: d.sun }, vis };
}
