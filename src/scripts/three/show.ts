// The place of a live product in the page: a canvas that lies exactly over its still pictures.
import { Box3, DirectionalLight, PointLight, Vector3, type Texture } from 'three';
import gsap from 'gsap';
import { live, redraw, scrolled, type ScrolledProduct } from '../live';
import { clamp } from '../math';
import { watchPage } from '../page';
import { engine, type Part } from './engine';
import type { Materials } from './materials';
import type { Stand } from './stand';

/** a box in the page, in pixels */
export interface Place {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** the room around the product, on every side, so it can turn without being cut off. In pixels */
interface Room {
  x: number | (() => number);
  y: number;
}

interface Product {
  host: HTMLElement;
  stand: Stand;
  /** its name in `redraw` */
  name: string;
  /** what a screen reader says */
  label: string;
  role: 'slider' | 'img' | 'application';
  range?: [lowest: number, highest: number];
  /** where the stills are that it replaces. Without this: every picture in the host that you can see */
  places?: () => Place[];
  room?: Room;
  /** put the product in its pose, just before it is drawn over still number `index` */
  pose(place: Place, index: number, roomX: number, roomY: number): void;
  /** does it stand exactly as in its picture? */
  isAsInPicture(): boolean;
  /** called when it goes far out of view */
  onLeave?: () => void;
  /** this product moves with the scroll */
  follows?: ScrolledProduct;

  materials?: Materials;
  /** materials that hardly mirror the studio, as in the stills: how much they do */
  reflections?: Record<string, number>;
  /** how strong the light of the room is on this product */
  brightness?: number;
  /** stand on the dark stage of the history, with light from behind in this colour, instead of in the bright studio */
  rim?: number[];
  /** without the extra lamps: for a product that is a picture itself */
  plain?: boolean;
  drawUnder?: Part['drawUnder'];
}

export interface Shown {
  draw(): void;
  /** the first of its places */
  place(): Place | undefined;
  /** how far the scroll has moved it, from 0 to 1. When the model is ready late, it glides from its picture to there */
  progress(): number;
  /** is it at the end of its way, as in its picture? */
  hasArrived(): boolean;
  start(): Promise<void>;
}

const placeOf = (image: HTMLElement): Place => ({
  x: image.offsetLeft,
  y: image.offsetTop,
  w: image.offsetWidth,
  h: image.offsetHeight,
});

/** the free space beside a product, for a canvas that never makes the page wider */
export function spaceBeside(host: HTMLElement, most: number) {
  return () => {
    const { left, right } = host.getBoundingClientRect();
    const toEdge = Math.min(left, document.documentElement.clientWidth - right) - 8;
    return Math.max(8, Math.min(live.simple ? most * 0.4 : most, toEdge));
  };
}

const darkMode = matchMedia('(prefers-color-scheme: dark)');

export function show(product: Product): Shown {
  const { host, stand, name, isAsInPicture } = product;
  /** without a picture, the model is always the one you see */
  const isBare = host.matches('[data-bare]');
  const room = product.room ?? { x: 24, y: 24 };
  const findPlaces = product.places ?? (() => [...host.querySelectorAll('img')].map(placeOf));

  const canvas = document.createElement('canvas');
  canvas.className = 'live';
  canvas.style.setProperty('--room-y', `${room.y}px`);
  host.append(canvas);

  const light = lightProduct(product);
  let places: Place[] = [];
  let roomX = 0;
  let isNear = true;

  function measure() {
    roomX = typeof room.x === 'number' ? room.x : room.x();
    canvas.style.setProperty('--room-x', `${roomX}px`);
    places = findPlaces().filter((place) => place.w);
  }

  const viewOf = (place: Place, index: number) => ({
    scene: stand.scene,
    camera: stand.camera,
    x: place.x,
    y: place.y,
    w: place.w + 2 * roomX,
    h: place.h + 2 * room.y,
    before: () => product.pose(place, index, roomX, room.y),
  });
  const part: Part = {
    canvas,
    drawUnder: product.drawUnder,
    layers: () => [{ opacity: 1, views: places.map(viewOf) }],
    // standing exactly as in the picture, the picture itself takes over again
    settled: () => host.classList.toggle('rest', !isBare && isAsInPicture()),
  };

  function draw() {
    if (!isNear) return;
    host.classList.remove('rest');
    engine().draw(part);
  }

  /* ---- products that follow the scroll ---- */
  const scrolledNow = () => (product.follows ? scrolled[product.follows] : 1);
  /** 0: still in its picture. 1: where the scroll says */
  const arrival = { progress: 1 };

  function glideToScroll() {
    if (scrolledNow() >= 0.99) return;
    arrival.progress = 0;
    gsap.to(arrival, { progress: 1, duration: 0.8, delay: 0.3, ease: 'power2.inOut', onUpdate: draw });
  }

  /* ---- start ---- */
  function describe() {
    host.setAttribute('role', product.role);
    host.setAttribute('aria-label', product.label);
    if (product.role === 'application') host.setAttribute('aria-roledescription', '3D model');
    if (product.range) {
      host.setAttribute('aria-valuemin', String(product.range[0]));
      host.setAttribute('aria-valuemax', String(product.range[1]));
    }
    if (product.role !== 'img') host.tabIndex = 0;
  }

  function measureAndDraw() {
    measure();
    draw();
  }

  function watch() {
    redraw[name] = draw;
    new ResizeObserver(measureAndDraw).observe(host);
    watchPage(['data-motion', 'data-view'], measureAndDraw);

    const nearby = new IntersectionObserver(
      ([entry]) => {
        isNear = entry.isIntersecting;
        if (isNear) draw();
        else product.onLeave?.();
      },
      { rootMargin: '30%' },
    );
    nearby.observe(host);

    darkMode.addEventListener('change', () => {
      light();
      draw();
    });
    engine().onLost.add(() => host.classList.remove('on'));
    engine().onBack.add(() => {
      light();
      host.classList.add('on');
      draw();
    });
  }

  async function start() {
    light();
    measure();
    describe();
    watch();
    glideToScroll();

    await engine().renderer.compileAsync(stand.scene, stand.camera);
    engine().paint(part);
    host.classList.add('on');
    // after the first soft change, picture and model switch at once
    window.setTimeout(() => host.classList.add('steady'), 700);
    draw();
  }

  return {
    draw,
    start,
    place: () => places[0],
    progress: () => 1 - (1 - scrolledNow()) * arrival.progress,
    hasArrived: () => scrolledNow() * arrival.progress > 0.999,
  };
}

/** light a product. Returns how to set the light again: after a change to dark mode, or when the graphics come back */
/** the light of a dark stage: made once for each colour, and again when the graphics come back */
const stageLights = new Map<string, Texture>();
function stageLight(rim: number[]) {
  const key = rim.join();
  if (!stageLights.size) engine().onLost.add(() => stageLights.clear());
  if (!stageLights.has(key)) stageLights.set(key, engine().stage(rim).texture);
  return stageLights.get(key)!;
}

export function lightProduct(product: Pick<Product, 'stand' | 'rim' | 'plain' | 'brightness' | 'materials' | 'reflections'>) {
  const { stand, rim, plain, brightness = rim ? 1 : 1.07, materials = {}, reflections = {} } = product;
  const extraLamps = rim || plain || live.simple ? undefined : addExtraLamps(stand);

  return () => {
    const room = rim ? stageLight(rim) : engine().studio;
    stand.scene.environment = room;
    stand.scene.environmentIntensity = extraLamps ? brightness * 0.84 : brightness;
    extraLamps?.setBehind(darkMode.matches ? 2.6 : 0.5);
    for (const [name, strength] of Object.entries(reflections)) reflect(materials[name], room, strength);
  };
}

/** how much a material mirrors the room */
export function reflect(material: Materials[string] | undefined, room: Texture, strength: number) {
  if (!material?.isMeshStandardMaterial) return;
  material.envMap = room;
  material.envMapIntensity = strength;
}

/** a lamp close by, so that light falls off over big flat surfaces, and two from behind that draw the edges in dark mode */
function addExtraLamps(stand: Stand) {
  const size = new Box3().setFromObject(stand.pivot).getSize(new Vector3()).length() / 2;
  // with this power the lamp does the same for a small and a big product
  const near = new PointLight('#fff', 2.6 * size * size, 0, 2);
  near.position.set(-1.1 * size, 1.25 * size, 1.5 * size);

  const left = new DirectionalLight('#fff', 0);
  left.position.set(-0.9, 0.7, -1);
  const right = new DirectionalLight('#fff', 0);
  right.position.set(0.9, 0.5, -1);
  stand.scene.add(near, left, right);

  return {
    setBehind(intensity: number) {
      left.intensity = intensity;
      right.intensity = intensity;
    },
  };
}

/* ---- the colour dots of a part ---- */
export function colourDots(host: HTMLElement) {
  const dots = [...host.closest('section')!.querySelectorAll<HTMLInputElement>('.dots input')];
  const chosen = () =>
    clamp(
      dots.findIndex((dot) => dot.checked),
      0,
      dots.length,
    );
  return {
    chosen,
    /** load: gets the pictures of a finish. They come when you get near the dots, so a click changes the colour at once */
    onChange(changed: (finish: number) => void, load: (finish: number) => Promise<unknown>) {
      const prepare = () => {
        dots.forEach((_, finish) => load(finish).catch(() => {}));
      };
      dots[0]?.closest('.dots')!.addEventListener('pointerover', prepare, { once: true });
      for (const dot of dots) {
        dot.addEventListener('focus', prepare, { once: true });
        dot.addEventListener('change', () => changed(chosen()));
      }
    },
  };
}

/** for looking at a product from the console while developing: lab.macbook, lab.iphone and so on */
export function lookInside(name: string, tools: object) {
  if (!import.meta.env.DEV) return;
  const bake = async () => (await import('./bake')).bake(engine().renderer);
  const page = window as unknown as { lab?: Record<string, object> };
  page.lab ??= {};
  page.lab[name] = { ...tools, gsap, engine: engine(), bake };
}
