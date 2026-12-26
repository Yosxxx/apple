// Where the phones of the history stand. The design has two stages, a wide one and a tall one, and all numbers are in their own pixels.
import { TALL_STAGE } from '../../data/layout';

/** half of what you see around the middle of a phone, in metres */
export const HALF_VIEW = 0.11;

/** a phone on the wide stage of the design. foot: 1 when it stands on the floor, 0 when it floats */
export interface Pose {
  x: number;
  y: number;
  size: number;
  turn: number;
  tip: number;
  roll: number;
  foot: number;
}

/** assets/history.json keeps a pose as a row of numbers */
export function readPose([x, y, size, turn, tip, roll, foot]: number[]): Pose {
  return { x, y, size, turn, tip, roll, foot };
}

/** width, height: of the design. x: the middle of the phones. scale: how much smaller they are than on the wide stage */
const WIDE = { width: 1440, height: 900, x: 1057, floor: 742, floating: 430, scale: 1 };
const TALL = { width: 390, height: 844, x: 195, floor: 706, floating: 540, scale: 0.5 };

/** phoneSize: the phones may be smaller than drawn, but stay on the same floor (as .floor in Stage.astro) */
export function stageFor(width: number, height: number, phoneSize = 1) {
  const isTall = matchMedia(TALL_STAGE).matches;
  const design = isTall ? TALL : WIDE;
  /** one pixel of the design, in pixels of the page */
  const pixel = height / design.height;
  const spare = width - design.width * pixel;
  // the wide stage keeps to the right, because the words stand on the left
  const left = isTall ? spare / 2 : spare - 0.266 * Math.max(0, spare);
  return { ...design, isTall, pixel, left, phoneSize: isTall ? 1 : phoneSize };
}
export type StageBox = ReturnType<typeof stageFor>;

/** the poses are written for the wide stage: this gives the place on the stage that you see */
export function placeOnStage(pose: Pose, { x, floor, floating, scale, phoneSize }: StageBox): Pose {
  const y = pose.foot ? floor + (pose.y - WIDE.floor) * scale : floating + (pose.y - WIDE.floating) * scale;
  return {
    ...pose,
    x: x + (pose.x - WIDE.x) * scale * phoneSize,
    y: floor + (y - floor) * phoneSize,
    size: pose.size * scale * phoneSize,
  };
}

interface Shadow {
  x: number;
  size: number;
  foot: number;
  /** wider than for one phone */
  wide?: number;
}

/** shadows on the floor under the phones that stand. dx, dy: where the stage begins on this canvas */
export function drawShadows(context: CanvasRenderingContext2D, stage: StageBox, shadows: Shadow[], dx = 0, dy = 0) {
  const floor = (stage.floor + 3 * stage.scale) * stage.pixel;
  for (const { x, size, foot, wide = 1 } of shadows) {
    if (foot < 0.01) continue;
    const width = size * 0.05 * wide * stage.pixel;
    const strength = foot * foot;
    const soft = context.createRadialGradient(0, 0, 0, 0, 0, 1);
    soft.addColorStop(0, `rgba(0, 0, 0, ${0.8 * strength})`);
    soft.addColorStop(0.6, `rgba(0, 0, 0, ${0.45 * strength})`);
    soft.addColorStop(1, 'rgba(0, 0, 0, 0)');

    context.save();
    context.translate(dx + x * stage.pixel, dy + floor);
    context.scale(width, width * 0.085);
    context.fillStyle = soft;
    context.fillRect(-1, -1, 2, 2);
    context.restore();
  }
}
