export const clamp = (value: number, lowest = 0, highest = 1) => Math.min(highest, Math.max(lowest, value));

/** the number between `from` and `to`: 0 gives `from`, 1 gives `to` */
export const lerp = (from: number, to: number, amount: number) => from + (to - from) * amount;

/** 0 to 1, with a soft start and a soft end */
export function smooth(value: number) {
  const x = clamp(value);
  return x * x * (3 - 2 * x);
}

/** like `smooth`, with an even softer start and end */
export function extraSmooth(value: number) {
  const x = clamp(value);
  return x * x * x * (x * (x * 6 - 15) + 10);
}
