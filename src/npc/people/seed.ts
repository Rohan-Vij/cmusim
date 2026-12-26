/**
 * The seed of a person's looks (PeopleState.look) says for life whether they came out to run or with a dog: a runner
 * who waits at a light still wears running clothes. The simulation makes the seed, the renderer (look.ts) reads it.
 */
export const KIND = { other: 0, runner: 1, dog: 2 } as const;
/** a random number as the seed of somebody of a kind */
export function seedOf(random: number, kind: number): number {
  const low = random & 15;
  return ((random & ~15) | (kind === KIND.runner ? 15 : kind === KIND.dog ? 14 : low > 13 ? low - 8 : low)) >>> 0;
}
export const kindOf = (seed: number): number => ((seed & 15) === 15 ? KIND.runner : (seed & 15) === 14 ? KIND.dog : KIND.other);
