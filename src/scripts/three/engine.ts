// One WebGL renderer for the whole page. Every live part has its own plain canvas in the page, and gets its finished picture copied into it:
// so the products scroll with the page like any picture, and nothing is drawn while nothing changes.
import { NeutralToneMapping, PMREMGenerator, WebGLRenderer, type Camera, type Scene, type Texture } from 'three';
import dayFile from '../../assets/shared/light-day.webp?url';
import nightFile from '../../assets/shared/light-night.webp?url';
import { live } from '../live';
import { clamp } from '../math';
import { DAY, lightOf, loadBakedLight, nightWith } from './light';

/** one scene, drawn in a box on the canvas of its part. In CSS pixels */
export interface View {
  scene: Scene;
  camera: Camera;
  x: number;
  y: number;
  w: number;
  h: number;
  before?(): void;
}
/** views that belong together, and how much of them you see. Layers add up: one at .3 and one at .7 is a clean mix */
export interface Layer {
  opacity: number;
  views: View[];
}
export interface Part {
  canvas: HTMLCanvasElement;
  layers(): Layer[];
  /** drawn first, in CSS pixels: shadows */
  drawUnder?(context: CanvasRenderingContext2D): void;
  /** it stands still now, and was drawn sharp */
  settled?(): void;
}

/** a frame that takes longer than this is slow, in milliseconds */
const SLOW_FRAME = live.simple ? 60 : 20;
/** more time than this between two frames: nothing was moving in between */
const PAUSE = 100;
const LEAST_DETAIL = 0.4;
/** how long nothing has to move before the sharp picture is drawn, in milliseconds */
const SHARP_AFTER = live.simple ? 320 : 180;
/** without a graphics chip: how many pixels the processor can draw while something moves, and when it stands still */
const MOVING_PIXELS = 1.4e5;
const STILL_PIXELS = 1.5e6;

class Engine {
  readonly renderer: WebGLRenderer;
  /** called when the browser takes the graphics away, and when it gives them back */
  readonly onLost = new Set<() => void>();
  readonly onBack = new Set<() => void>();
  /** draw everything, also the tiny parts. False while something moves without a graphics chip */
  drawsTinyParts = true;

  private generator: PMREMGenerator;
  private dayLight?: Texture;
  private bakedNight?: Texture;

  private waiting = new Set<Part>();
  /** drawn with less detail, and still to be drawn sharp */
  private rough = new Set<Part>();
  private frameRequest = 0;
  private sharpTimer = 0;
  private lastFrame = 0;
  private slowTime = 0;
  /** 1 is everything. Below 1, every part is drawn again when it stands still */
  private detail = live.simple ? 0.99 : 1;

  constructor() {
    this.renderer = new WebGLRenderer({ alpha: true, antialias: !live.simple, powerPreference: 'high-performance' });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.setPixelRatio(1);
    this.renderer.setClearColor(0, 0);
    this.renderer.autoClear = false;
    this.generator = new PMREMGenerator(this.renderer);

    this.renderer.domElement.addEventListener('webglcontextlost', (event) => {
      event.preventDefault();
      this.onLost.forEach((tell) => tell());
    });
    this.renderer.domElement.addEventListener('webglcontextrestored', async () => {
      this.generator = new PMREMGenerator(this.renderer);
      this.dayLight = this.bakedNight = undefined;
      await this.prepare();
      this.onBack.forEach((tell) => tell());
    });
  }

  /* ---- light ---- */

  /** without a graphics chip, working out the light takes seconds. So it is loaded from two pictures (bake.ts) */
  async prepare() {
    if (!live.simple || this.dayLight) return;
    const files = [dayFile, nightFile].map((file) => loadBakedLight(file, this.renderer));
    [this.dayLight, this.bakedNight] = await Promise.all(files);
  }

  /** the bright studio of the landing page, made when it is first needed */
  get studio() {
    this.dayLight ??= lightOf(DAY, this.generator).texture;
    return this.dayLight;
  }

  /** the dark stage of the history, with light from behind in the colour of the year. Throw it away when you are done */
  stage(rim: number[]): { texture: Texture; dispose(): void } {
    // without a graphics chip one light has to do for all years
    if (live.simple) return { texture: this.bakedNight!, dispose() {} };
    return lightOf(nightWith(rim as [number, number, number]), this.generator);
  }

  /* ---- drawing ---- */

  /** ask for a new picture of this part in the next frame */
  draw(part: Part) {
    this.waiting.add(part);
    this.frameRequest ||= requestAnimationFrame(this.drawFrame);
  }

  private drawFrame = (now: number) => {
    this.frameRequest = 0;
    this.watchSpeed(now);

    const parts = [...this.waiting];
    this.waiting.clear();
    this.drawsTinyParts = !live.simple;
    for (const part of parts) this.paint(part, this.detail * this.movingDetail(part));

    clearTimeout(this.sharpTimer);
    if (this.detail < 1) parts.forEach((part) => this.rough.add(part));
    if (this.rough.size) this.sharpTimer = window.setTimeout(this.drawSharp, SHARP_AFTER);
  };

  /** too slow for a whole second means one step less detail */
  private watchSpeed(now: number) {
    const time = now - this.lastFrame;
    this.lastFrame = now;
    if (time >= PAUSE) return;

    this.slowTime = time > SLOW_FRAME ? this.slowTime + time : Math.max(0, this.slowTime - time);
    if (this.slowTime > 1000 && this.detail > LEAST_DETAIL) {
      this.detail = Math.max(LEAST_DETAIL, this.detail * 0.75);
      this.slowTime = 0;
    }
  }

  private drawSharp = () => {
    const parts = [...this.rough];
    this.rough.clear();
    this.drawsTinyParts = true;
    for (const part of parts) {
      this.paint(part, this.stillDetail(part));
      part.settled?.();
    }
    this.drawsTinyParts = !live.simple;
  };

  /** how much detail a part of this size can have while it moves. Small ones all of it */
  private movingDetail({ canvas }: Part) {
    if (!live.simple) return 1;
    const pixels = canvas.clientWidth * canvas.clientHeight || 1;
    return clamp(Math.sqrt(MOVING_PIXELS / pixels), 0.6, 1);
  }
  private stillDetail({ canvas }: Part) {
    if (!live.simple) return 1;
    const pixels = canvas.width * canvas.height || 1;
    return Math.min(2, Math.sqrt(STILL_PIXELS / pixels));
  }

  /** draw a part right now */
  paint(part: Part, detail = 1) {
    const { canvas } = part;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height || this.renderer.getContext().isContextLost()) return;

    // canvas pixels in one CSS pixel. A phone has a very sharp screen but a small chip
    const isPhone = matchMedia('(max-width: 899px)').matches;
    const sharpness = Math.min(devicePixelRatio, isPhone ? 1.5 : 2);
    fitCanvas(canvas, Math.round(width * sharpness), Math.round(height * sharpness));

    // on an ordinary screen: drawn finer and then shrunk, for clean edges
    const oversize = !live.simple && sharpness < 1.5 ? 1.5 : 1;
    const scale = sharpness * detail * oversize;
    const drawnWidth = Math.ceil(width * scale);
    const drawnHeight = Math.ceil(height * scale);
    this.fitRenderer(drawnWidth, drawnHeight);

    const context = canvas.getContext('2d')!;
    context.resetTransform();
    context.globalCompositeOperation = 'source-over';
    context.globalAlpha = 1;
    context.imageSmoothingQuality = 'high';
    context.clearRect(0, 0, canvas.width, canvas.height);
    const layers = part.layers(); // first: the shadows need to know where the phones are
    if (part.drawUnder) {
      context.scale(sharpness, sharpness);
      part.drawUnder(context);
      context.resetTransform();
    }

    context.globalCompositeOperation = 'lighter';
    const drawn = this.renderer.domElement;
    for (const { opacity, views } of layers) {
      this.renderViews(views, height, scale);
      context.globalAlpha = opacity;
      // the renderer may be bigger than this part, which stands in its bottom left corner
      const top = drawn.height - drawnHeight;
      context.drawImage(drawn, 0, top, drawnWidth, drawnHeight, 0, 0, canvas.width, canvas.height);
    }
  }

  private fitRenderer(width: number, height: number) {
    const { width: oldWidth, height: oldHeight } = this.renderer.domElement;
    if (live.simple) {
      // the processor copies all of it every time, so never bigger than needed
      if (oldWidth !== width || oldHeight !== height) this.renderer.setSize(width, height, false);
    } else if (oldWidth < width || oldHeight < height) {
      this.renderer.setSize(Math.max(oldWidth, width), Math.max(oldHeight, height), false);
    }
  }

  private renderViews(views: View[], partHeight: number, scale: number) {
    this.renderer.setScissorTest(false);
    this.renderer.clear();
    for (const view of views) {
      view.before?.();
      const fromBottom = partHeight - view.y - view.h;
      this.renderer.setViewport(view.x * scale, fromBottom * scale, view.w * scale, view.h * scale);
      this.renderer.clearDepth();
      this.renderer.render(view.scene, view.camera);
    }
  }
}

function fitCanvas(canvas: HTMLCanvasElement, width: number, height: number) {
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
}

let shared: Engine | undefined;
/** the one engine of the page, made when it is first needed */
export const engine = () => (shared ??= new Engine());
