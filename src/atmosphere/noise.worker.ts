// Bakes the cloud-noise texels off the main thread (see makeCloudNoiseData in ./noise) and transfers them back.
import { makeCloudNoiseData } from './noise';

const data = makeCloudNoiseData();
(self as unknown as Worker).postMessage(data, [data.buffer]);
