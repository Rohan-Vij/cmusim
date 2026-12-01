import { defineConfig } from 'vite';
// @ts-ignore plain ESM helper without type declarations (shared with node scripts)
import feedback from './scripts/vite-feedback.mjs';

// Vite defaults otherwise (root '.', public/ served as-is, module workers).
// feedback(): the dev/preview endpoint /__cmusim/feedback for the in-app feedback tool (src/feedback/),
// appending to <main checkout>/data/feedback/feedback.jsonl.
export default defineConfig({
  plugins: [feedback()],
});
