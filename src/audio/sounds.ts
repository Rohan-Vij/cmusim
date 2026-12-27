/**
 * Every sound by name: how many variations, loop or one-shot, and the sample rate it is kept at (a decoded second costs
 * 4 bytes x rate). A name's recordings come from public/audio/sounds.bin (scripts/sound-pack.mjs); without one, `from`
 * plays another name's at a rate and brightness, else src/audio/synth.ts makes it if it can, else it stays silent.
 * No imports: the pack script, the worker and the Node tests read it too.
 */
export interface SoundDef { n: number; loop?: boolean; rate: number; from?: [name: string, rate: number]; /** no synthesis worth hearing: silent without a recording */ real?: boolean; /** made as exactly one round: its end already meets its start */ exact?: boolean }

export const SOUNDS = {
  step_concrete: { n: 6, rate: 32000 },
  step_asphalt: { n: 4, rate: 32000, from: ['step_concrete', 0.9] },
  step_brick: { n: 4, rate: 32000, from: ['step_concrete', 1.08] },
  step_grass: { n: 5, rate: 32000 },
  step_gravel: { n: 5, rate: 32000 },
  step_wood: { n: 5, rate: 32000 },
  step_snow: { n: 5, rate: 32000 },
  step_wet: { n: 4, rate: 32000 },
  car_drive: { n: 1, loop: true, rate: 24000 },
  car_idle: { n: 1, loop: true, rate: 16000 },
  bus_drive: { n: 1, loop: true, rate: 24000 },
  bus_idle: { n: 1, loop: true, rate: 16000, from: ['bus_drive', 0.7] },
  door: { n: 2, rate: 32000 },
  horn: { n: 2, rate: 24000 },
  train_roll: { n: 1, loop: true, rate: 24000 },
  loco: { n: 1, loop: true, rate: 16000 },
  train_horn: { n: 1, rate: 24000, real: true },
  wheels: { n: 1, loop: true, rate: 32000 },
  wheels_rough: { n: 1, loop: true, rate: 32000, from: ['wheels', 0.82] },
  robin: { n: 3, rate: 32000 },
  cardinal: { n: 3, rate: 32000 },
  sparrow: { n: 3, rate: 32000 },
  crow: { n: 2, rate: 24000, real: true },
  jay: { n: 2, rate: 24000, real: true },
  dove: { n: 2, rate: 16000, real: true },
  pigeon: { n: 2, rate: 16000, real: true },
  wings: { n: 2, rate: 24000 },
  geese: { n: 1, rate: 24000, real: true },
  cricket: { n: 1, loop: true, rate: 32000 },
  cicada: { n: 1, loop: true, rate: 32000 },
  wind: { n: 1, loop: true, rate: 16000 },
  leaves: { n: 1, loop: true, rate: 32000 },
  rain: { n: 1, loop: true, rate: 32000 },
  rain_heavy: { n: 1, loop: true, rate: 32000 },
  thunder_near: { n: 2, rate: 24000 },
  thunder_far: { n: 2, rate: 16000 },
  crowd: { n: 1, loop: true, rate: 24000 },
  crowd_big: { n: 1, loop: true, rate: 24000, from: ['crowd', 0.97] },
  fountain: { n: 1, loop: true, rate: 32000 },
  shake: { n: 1, rate: 32000 },
  // synthesis suits these best
  // (the race car: src/audio/raceCar.ts)
  ev_drive: { n: 1, loop: true, exact: true, rate: 32000 },
  ev_regen: { n: 1, loop: true, exact: true, rate: 32000 },
  ev_whistle: { n: 1, loop: true, exact: true, rate: 24000 },
  car_road: { n: 1, loop: true, rate: 24000 },
  car_rough: { n: 1, loop: true, rate: 24000 },
  car_brake: { n: 1, loop: true, rate: 24000 },
  squeal: { n: 1, loop: true, rate: 24000 },
  scrub: { n: 1, loop: true, rate: 24000 },
  skid_wet: { n: 1, loop: true, rate: 24000 },
  car_on: { n: 1, rate: 32000 },
  car_off: { n: 1, rate: 24000 },
  aero: { n: 2, rate: 24000 },
  car_thump: { n: 3, rate: 24000 },
  car_crash: { n: 3, rate: 32000 },
  air: { n: 1, loop: true, rate: 24000 },
  spray: { n: 1, loop: true, rate: 32000 },
  plume: { n: 1, loop: true, rate: 16000 },
  thwip: { n: 2, rate: 32000 },
} satisfies Record<string, SoundDef>;

export type SoundName = keyof typeof SOUNDS;
export const defOf = (name: SoundName): SoundDef => SOUNDS[name];

/** public/audio/index.json, written by scripts/sound-pack.mjs: name → [byte offset, byte length] per variation */
export type PackIndex = Partial<Record<SoundName, [number, number][]>>;
