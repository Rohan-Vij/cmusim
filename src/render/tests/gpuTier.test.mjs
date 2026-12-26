// The preset a GPU starts at (src/render/gpuTier.ts), Node >= 22.18: node --test src/render/tests/gpuTier.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { gpuTier } from '../gpuTier.ts';

const d3d = (v, n) => `ANGLE (${v}, ${n} Direct3D11 vs_5_0 ps_5_0, D3D11)`;
const CASES = {
  low: [d3d('Intel', 'Intel(R) UHD Graphics 620 (0x00005917)'), d3d('Intel', 'Intel(R) HD Graphics 520 (0x00001916)'), 'Mesa Intel(R) UHD Graphics 630 (CFL GT2)', 'Adreno (TM) 740', 'Mali-G78', 'Apple GPU'],
  medium: [d3d('AMD', 'AMD Radeon(TM) Graphics (0x00001636)'), d3d('AMD', 'AMD Radeon(TM) Vega 8 Graphics (0x000015D8)'), d3d('AMD', 'AMD Radeon 780M Graphics (0x000015BF)'),
    d3d('Intel', 'Intel(R) Iris(R) Xe Graphics (0x00009A49)'), 'Intel(R) Iris(TM) Plus Graphics 640', 'ANGLE (Apple, ANGLE Metal Renderer: Apple M2, Unspecified Version)'],
  high: [d3d('NVIDIA', 'NVIDIA GeForce RTX 3070 (0x00002484)'), d3d('AMD', 'AMD Radeon RX 6600 (0x000073FF)'), d3d('Intel', 'Intel(R) Arc(TM) A770 Graphics (0x000056A0)'),
    'ANGLE (Apple, ANGLE Metal Renderer: Apple M3 Pro, Unspecified Version)', 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)', '', null],
};
for (const [tier, list] of Object.entries(CASES)) test(`starts at ${tier}`, () => { for (const s of list) assert.equal(gpuTier(s), tier, String(s)); });
