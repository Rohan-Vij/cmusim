import type { SharedStore } from './store.ts';

/**
 * Every shared-state key the server accepts. A feature that needs shared state (the Fence, buggy races)
 * adds its registration here (or in its own file called from here):
 *
 *   store.registerKey('fence', {
 *     initial: () => ({ strokes: [] }),
 *     validate: (op, client, state) => ...,   // untrusted JSON: check every field
 *     apply: (state, op) => ...,               // also runs on replay at startup (client is null then)
 *     maxOpsPerSec: 20, persist: true, delta: true,
 *   });
 *
 * Keys are exact names or 'prefix:*' families. Unknown keys are refused.
 */
export function registerKeys(store: SharedStore): void {
  // counter:<name>: a persistent integer, op { add: -10..10 }. The template for new keys, and the store's test key.
  // At most 16 names ever (they persist): an open family must not let clients mint keys without bound.
  store.registerKey<number, { add: number }>('counter:*', {
    initial: 0,
    persist: true,
    maxOpsPerSec: 10,
    maxKeys: 16,
    validate: (op) => {
      if (!op || typeof op !== 'object' || Object.keys(op).length !== 1) return false;
      const add = (op as { add?: unknown }).add;
      return typeof add === 'number' && Number.isInteger(add) && Math.abs(add) <= 10;
    },
    apply: (state, op) => state + op.add,
  });
}
