/** One worker for the ground map's rasters (src/ground.worker.ts); it ends a while after its last job. */
let worker: Worker | null = null;
let nextId = 1, idle = 0;
const waiting = new Map<number, { resolve: (r: never) => void; here: () => void }>();

/** The worker is gone or was never there: draw what is outstanding on this thread. */
function fallBack() {
  worker?.terminate();
  worker = null;
  const jobs = [...waiting.values()];
  waiting.clear();
  for (const j of jobs) j.here();
}

/** Run `job` in the worker, or with `here` on this thread when workers are unavailable. */
export function inGroundWorker<J, R>(kind: 'ground' | 'contact' | 'tiles', job: J, here: (job: J) => R): Promise<R> {
  return new Promise<R>((resolve, reject) => {
    const id = nextId++;
    waiting.set(id, { resolve, here: () => { try { resolve(here(job)); } catch (e) { reject(e); } } }); // (a failure must not leave loading waiting)
    clearTimeout(idle);
    try {
      if (!worker) {
        worker = new Worker(new URL('./ground.worker.ts', import.meta.url), { type: 'module' });
        worker.onmessage = (e: MessageEvent<{ id: number; result: never }>) => {
          waiting.get(e.data.id)?.resolve(e.data.result);
          waiting.delete(e.data.id);
          if (!waiting.size) idle = setTimeout(() => { worker?.terminate(); worker = null; }, 10000) as unknown as number;
        };
        worker.onerror = (e) => { e.preventDefault(); fallBack(); };
        worker.onmessageerror = fallBack;
      }
      worker.postMessage({ id, kind, job });
    } catch { fallBack(); }
  });
}
