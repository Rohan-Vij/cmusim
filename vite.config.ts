import { defineConfig } from 'vite';
// @ts-ignore plain ESM helper without type declarations (shared with node scripts)
import feedback from './scripts/vite-feedback.mjs';
// @ts-ignore plain ESM helper without type declarations
import glslMin from './scripts/vite-glsl-min.mjs';

// Vite defaults otherwise (root '.', public/ served as-is, module workers).
// feedback(): the dev/preview endpoint /__cmusim/feedback for the in-app feedback tool (src/feedback/),
// appending to <main checkout>/data/feedback/feedback.jsonl.
// glslMin(): build only, strips GLSL indentation and whole-line comments from shader template literals.
export default defineConfig({
  plugins: [feedback(), glslMin()],
});
