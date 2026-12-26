import { rasterGround, type GroundJob } from './groundRaster';
import { rasterContact, type ContactJob } from './landscape/contactRaster';

/** Draws the ground map's textures off the main thread (src/groundWorker.ts starts it and sends the jobs). */
type Job = { id: number; kind: 'ground'; job: GroundJob } | { id: number; kind: 'contact'; job: ContactJob };
const scope = self as unknown as { onmessage: (e: MessageEvent<Job>) => void; postMessage(m: unknown, transfer: Transferable[]): void };
scope.onmessage = ({ data: d }) => {
  if (d.kind === 'ground') {
    const r = rasterGround(d.job);
    scope.postMessage({ id: d.id, result: r }, [r.ids.buffer, r.colour.buffer, r.canopy.buffer]);
  } else {
    const r = rasterContact(d.job);
    scope.postMessage({ id: d.id, result: r }, [r.buffer as ArrayBuffer]);
  }
};
