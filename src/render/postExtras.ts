/**
 * Post passes only medium and up use (SMAA embeds its lookup textures; GTAO pulls in its noise and denoise
 * shaders). src/render/pipeline.ts imports this module dynamically, so it is its own chunk, fetched in
 * parallel with the data at startup and never parsed before the first frame of the main bundle.
 */
export { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
export { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
