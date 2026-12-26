// The keyboard from above. The finished picture is projected onto the real shapes, from the camera that took it:
// it looks exactly like the still, and every key can go down.
import {
  BufferAttribute,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  Plane,
  Raycaster,
  Vector2,
  Vector3,
  type Object3D,
} from 'three';
import gsap from 'gsap';
import layout from '../../assets/shared/keyboard.json';
import { dialogIsOpen, motionIsOn } from '../page';
import { modelFile } from './files';
import { loadPicture, sharedModel } from './models';
import { lookInside, show } from './show';
import { Stand } from './stand';

/** code: the name of the key in a browser. x, z: its middle. All in metres */
interface Key {
  code: string;
  x: number;
  z: number;
  width: number;
  depth: number;
}
const KEYS = (layout as [string, number, number, number, number][]).map(([code, x, z, width, depth]): Key => ({
  code,
  x,
  z,
  width,
  depth,
}));
const NO_KEY = -1;

/** the height of the keys, and how far they travel. In metres */
const KEY_TOP = 0.01115;
const KEY_TRAVEL = 0.0013;

/** the still picture: its pixels, and what it shows */
const STILL = { width: 2528, height: 1361, frame: { half: 0.149, middleX: 0, middleY: 0 } };

/* ---- the picture on the shapes ---- */

/** how far a point lies outside a key. Below 0 it is on the key */
const distanceTo = (key: Key, x: number, z: number) =>
  Math.max(Math.abs(x - key.x) - key.width / 2, Math.abs(z - key.z) - key.depth / 2);

/** all keys are one shape. This writes for every corner to which key it belongs */
function numberKeys(keys: Mesh, laptop: Object3D) {
  const corners = keys.geometry.attributes.position;
  const keyOf = new Float32Array(corners.count);
  const intoLaptop = laptop.matrixWorld.clone().invert().multiply(keys.matrixWorld);
  const corner = new Vector3();
  for (let i = 0; i < corners.count; i++) {
    const { x, z } = corner.fromBufferAttribute(corners, i).applyMatrix4(intoLaptop);
    const distances = KEYS.map((key) => distanceTo(key, x, z));
    keyOf[i] = distances.indexOf(Math.min(...distances));
  }
  keys.geometry = keys.geometry.clone();
  keys.geometry.setAttribute('keyIndex', new BufferAttribute(keyOf, 1));
}

const PRESS_KEY = `
  pressed = down[int(keyIndex + .5)];
  transformed.y -= pressed * travel;`;

/** seen: the camera that took the picture. down: how far each key is pressed, from 0 to 1 */
function projectPicture(part: Mesh, picture: MeshBasicMaterial['map'], seen: Matrix4, down: { value: Float32Array }) {
  const isKeys = part.name === 'keys';
  const material = new MeshBasicMaterial({ map: picture, toneMapped: false });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.seen = { value: seen.clone().multiply(part.matrixWorld) };
    shader.uniforms.travel = { value: KEY_TRAVEL / part.scale.y };
    shader.uniforms.down = down;

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform mat4 seen;
        varying vec4 onPicture;
        varying float pressed;
        ${isKeys ? `uniform float down[${KEYS.length}]; uniform float travel; attribute float keyIndex;` : ''}`,
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        onPicture = seen * vec4(position, 1.);
        pressed = 0.;
        ${isKeys ? PRESS_KEY : ''}`,
      );
    // a pressed key lights up a little, or you would hardly see it from here
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec4 onPicture;
        varying float pressed;`,
      )
      .replace(
        '#include <map_fragment>',
        `vec2 q = onPicture.xy / onPicture.w * .5 + .5;
        vec3 colour = texture2D(map, vec2(q.x, 1. - q.y)).rgb;
        diffuseColor.rgb *= colour * (1. + pressed * .45) + pressed * vec3(.011, .015, .028);`,
      );
  };
  material.customProgramCacheKey = () => (isKeys ? 'keys' : 'deck');
  part.material = material;
}

function pictureLoaded(image: HTMLImageElement) {
  if (image.complete && image.currentSrc) return;
  image.loading = 'eager';
  return new Promise((done) => {
    image.addEventListener('load', done, { once: true });
    image.addEventListener('error', done, { once: true });
  });
}

export async function start(host: HTMLElement) {
  const still = host.querySelector('img')!;
  await pictureLoaded(still);
  const [laptop, picture] = await Promise.all([sharedModel(modelFile('macbook-pro-14-m6')), loadPicture(still.currentSrc || still.src)]);
  // the letters and the speakers are in the picture
  for (const name of ['lid', 'legends', 'speaker_grilles']) laptop.getObjectByName(name)!.visible = false;

  const stand = new Stand(laptop, 2.4, new Vector3(0, 0.011, -0.0222)); // the camera that took the picture
  stand.pose(0, Math.PI / 2);
  stand.aim(STILL.frame, STILL.width, STILL.height);
  stand.scene.updateMatrixWorld(true);
  stand.camera.updateMatrixWorld(true);
  const seen = new Matrix4().multiplyMatrices(stand.camera.projectionMatrix, stand.camera.matrixWorldInverse);

  const down = { value: new Float32Array(KEYS.length) };
  laptop.traverseVisible((part) => {
    if (!(part instanceof Mesh)) return;
    if (part.name === 'keys') numberKeys(part, laptop);
    projectPicture(part, picture, seen, down);
  });

  /* ---- in the page ---- */
  let size = { w: 1, h: 1 };
  const shown = show({
    host,
    stand,
    name: 'keyboard',
    role: 'img',
    label: 'The keyboard as a 3D model. Press a key on your own keyboard, or tap one here, and it goes down',
    room: { x: 0, y: 0 },
    plain: true,
    isAsInPicture: () => down.value.every((much) => much < 0.01),
    pose(place) {
      size = place;
      stand.aim(STILL.frame, place.w, place.h);
    },
    onLeave: () => releaseAll(),
  });

  /* ---- pressing ---- */
  const moving: (gsap.core.Tween | undefined)[] = [];
  const held = new Set<number>();

  function moveKey(key: number, goal: 0 | 1) {
    const state = { down: down.value[key] };
    const seconds = goal ? 0.06 : 0.18;
    function update() {
      down.value[key] = state.down;
      shown.draw();
    }
    moving[key]?.kill();
    moving[key] = gsap.to(state, {
      down: goal,
      duration: motionIsOn() ? seconds : 0,
      ease: goal ? 'power2.out' : 'power1.out',
      onUpdate: update,
      onComplete: update,
    });
  }
  function press(key: number) {
    held.add(key);
    moveKey(key, 1);
  }
  function release(key: number) {
    if (held.delete(key)) moveKey(key, 0);
  }
  function releaseAll() {
    held.forEach(release);
  }

  /* ---- your own keyboard. The page only watches: every key still does its normal work ---- */
  const isReady = () => host.classList.contains('on');
  const keyOfEvent = (event: KeyboardEvent) => KEYS.findIndex(({ code }) => code === event.code);

  function isInView() {
    const { top, bottom, width } = host.getBoundingClientRect();
    return width > 0 && top < innerHeight * 0.85 && bottom > innerHeight * 0.15 && !dialogIsOpen();
  }

  addEventListener('keydown', (event) => {
    const key = keyOfEvent(event);
    if (key === NO_KEY || event.repeat || held.has(key)) return;
    if (isReady() && isInView()) press(key);
  });
  addEventListener('keyup', (event) => {
    // while Command is down, a browser does not tell when the other keys come up
    if (event.code.startsWith('Meta')) releaseAll();
    else release(keyOfEvent(event));
  });
  addEventListener('blur', releaseAll);

  /* ---- a mouse or a finger ---- */
  const ray = new Raycaster();
  function keyUnder({ clientX, clientY }: PointerEvent) {
    const { left, top, width, height } = host.getBoundingClientRect();
    stand.aim(STILL.frame, size.w, size.h);
    stand.scene.updateMatrixWorld(true);
    const pointer = new Vector2(((clientX - left) / width) * 2 - 1, 1 - ((clientY - top) / height) * 2);
    ray.setFromCamera(pointer, stand.camera);

    const keyTops = new Plane(new Vector3(0, 1, 0), -KEY_TOP).applyMatrix4(laptop.matrixWorld);
    const hit = ray.ray.intersectPlane(keyTops, new Vector3());
    if (!hit) return NO_KEY;
    const { x, z } = laptop.worldToLocal(hit);
    const edge = 0.001; // a hair beside a key still counts
    return KEYS.findIndex((key) => distanceTo(key, x, z) < edge);
  }

  host.addEventListener('pointerdown', (event) => {
    if (event.button || !isReady()) return;
    const key = keyUnder(event);
    if (key !== NO_KEY) press(key);
  });
  host.addEventListener('pointermove', (event) => {
    if (event.pointerType !== 'mouse' || !isReady()) return;
    host.style.cursor = keyUnder(event) === NO_KEY ? '' : 'pointer';
  });
  addEventListener('pointerup', releaseAll);
  addEventListener('pointercancel', releaseAll);

  lookInside('keyboard', { stand, shown, down, press, keyUnder, KEYS });
  await shown.start();
}
