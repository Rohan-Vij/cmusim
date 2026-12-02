// Types for server/keys/race.mjs (plain ESM, run by Node as is) as the server's typecheck sees it.
export interface RaceRegistry {
  registerKey(key: string, spec: never): void;
}
export function register(registry: RaceRegistry, opts?: { clock?: () => number }): unknown;
export default register;
