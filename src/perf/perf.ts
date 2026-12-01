/**
 * The lazily loaded half of the perf tooling (one `perf-*.js` chunk in the build): the ?perf overlay, the
 * ?bench runner and the ?stress / &crowd load. src/perf/index.ts imports this only when one of those flags is set.
 */
export { PerfOverlay } from './overlay';
export { Bench, showBenchPanel } from './bench';
export { buildStress } from './stress';
