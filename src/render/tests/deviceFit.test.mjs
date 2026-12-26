// What a preset becomes on a device that cannot do all of it (src/render/deviceFit.ts).
import test from 'node:test';
import assert from 'node:assert/strict';
import { fitDevice } from '../deviceFit.ts';

const high = { shadowMap: 2048, ao: 'half', lean: true, msaa: 0, aa: 'smaa', bloom: true };
const ultra = { ...high, ao: 'full', lean: undefined, msaa: 4, aa: 'none' };
const full = { maxTexture: 16384 };

test('an ordinary GPU keeps the preset as it is', () => {
  for (const s of [high, ultra]) assert.equal(fitDevice(s, full, 3), s);
});

test('the shadow atlas (three tiles wide) fits MAX_TEXTURE_SIZE, in tiles of whole blocks and strips', () => {
  for (const maxTexture of [2048, 4096, 5000, 6143, 6144, 8192]) for (const shadowMap of [1024, 2048, 4096]) {
    const n = fitDevice({ ...high, shadowMap }, { ...full, maxTexture }, 3).shadowMap;
    assert.ok(n * 3 <= maxTexture, `${n} x 3 on ${maxTexture}`);
    assert.ok(n <= shadowMap && n % 32 === 0 && n % 4 === 0);
    if (shadowMap * 3 <= maxTexture) assert.equal(n, shadowMap);
  }
  assert.equal(fitDevice(high, { ...full, maxTexture: 4096 }, 3).shadowMap, 1280);
});
