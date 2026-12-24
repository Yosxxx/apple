// The light of the two rooms: the bright studio of the landing page and the dark stage of the history.
// They are the rooms of the still pictures, with lamps in the same places and strengths.
import {
  BackSide,
  Color,
  DataUtils,
  DoubleSide,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  LinearSRGBColorSpace,
  Mesh,
  PlaneGeometry,
  RGBAFormat,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  WebGLCubeRenderTarget,
  type PMREMGenerator,
  type Texture,
  type WebGLRenderer,
} from 'three';

type Colour = [red: number, green: number, blue: number];

interface Lamp {
  at: [x: number, y: number, z: number];
  size: [width: number, height: number];
  power: number;
  colour?: Colour;
}
interface Room {
  /** how bright the walls are in each direction */
  walls: { ahead: number; behind: number; above: number; below: number };
  lamps: Lamp[];
}

export const DAY: Room = {
  walls: { ahead: 1, behind: 0.22, above: 1.15, below: 0.55 },
  lamps: [
    { at: [-1.5, 1.6, 1.5], size: [1.7, 1.9], power: 3.6 },
    { at: [2.1, 0.25, 0.6], size: [0.34, 2.6], power: 4 },
    { at: [-2.2, 0.1, -0.5], size: [0.3, 2.4], power: 2 },
  ],
};
/** rim: the colour of the light from behind */
export const nightWith = (rim: Colour): Room => ({
  walls: { ahead: 1, behind: 0.35, above: 0.55, below: 0.12 },
  lamps: [
    { at: [-1.5, 1.6, 1.7], size: [1.7, 1.9], power: 5 },
    { at: [2.1, 0.2, 0.9], size: [0.34, 2.6], power: 6 },
    { at: [-2, 0.2, -1], size: [0.7, 2.6], power: 9, colour: rim },
    { at: [1.8, 0.5, -1.5], size: [0.8, 2.4], power: 8, colour: rim },
  ],
});

const WALL_VERTEX = `
  varying vec3 direction;
  void main() {
    direction = position;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
  }`;
const WALL_FRAGMENT = `
  varying vec3 direction;
  uniform float ahead, behind, above, below;
  void main() {
    vec3 d = normalize(direction);
    float upwards = mix(below, above, smoothstep(-.7, .8, d.y));
    float forwards = mix(behind, ahead, smoothstep(-.7, .8, d.z));
    gl_FragColor = vec4(vec3(upwards * forwards), 1.);
  }`;

const LAMP_VERTEX = `
  varying vec2 place;
  void main() {
    place = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
  }`;
const LAMP_FRAGMENT = `
  varying vec2 place;
  uniform vec3 power;
  float soft(float v) {
    v = clamp(v, 0., 1.);
    return v * v * v * (v * (v * 6. - 15.) + 10.);
  }
  void main() {
    vec2 fromEdge = (.5 - abs(place - .5)) / .3;
    gl_FragColor = vec4(power, soft(fromEdge.x) * soft(fromEdge.y));
  }`;

function buildWalls({ walls }: Room) {
  const { ahead, behind, above, below } = walls;
  const material = new ShaderMaterial({
    side: BackSide,
    depthWrite: false,
    uniforms: { ahead: { value: ahead }, behind: { value: behind }, above: { value: above }, below: { value: below } },
    vertexShader: WALL_VERTEX,
    fragmentShader: WALL_FRAGMENT,
  });
  return new Mesh(new SphereGeometry(20, 48, 32), material);
}

function buildLamp({ at, size, power, colour = [1, 1, 1] }: Lamp) {
  const material = new ShaderMaterial({
    side: DoubleSide,
    transparent: true,
    uniforms: { power: { value: new Color(...colour).multiplyScalar((power * 4) / Math.PI) } },
    vertexShader: LAMP_VERTEX,
    fragmentShader: LAMP_FRAGMENT,
  });
  const lamp = new Mesh(new PlaneGeometry(...size), material);
  lamp.position.set(...at);
  lamp.lookAt(0, 0, 0);
  return lamp;
}

/** works out how a room lights the materials in it. Throw the result away when you are done with it */
export function lightOf(room: Room, generator: PMREMGenerator) {
  const parts = [buildWalls(room), ...room.lamps.map(buildLamp)];
  const scene = new Scene();
  scene.add(...parts);
  const light = generator.fromScene(scene, 0, 0.1, 50);
  for (const part of parts) {
    part.geometry.dispose();
    part.material.dispose();
  }
  return light;
}

/* ---- light that was worked out before (bake.ts), for computers without a graphics chip ---- */

/** the brightest light that fits in a baked picture. The numbers in it are square roots, so the dark parts stay smooth */
export const BRIGHTEST = 16;

async function readPicture(url: string) {
  const file = await (await fetch(url)).blob();
  const picture = await createImageBitmap(file, { colorSpaceConversion: 'none' });
  const canvas = new OffscreenCanvas(picture.width, picture.height);
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.drawImage(picture, 0, 0);
  return { width: picture.width, height: picture.height, context };
}

/** the picture has the six sides of a cube next to each other, and below them the smaller sizes, for rougher materials */
export async function loadBakedLight(url: string, renderer: WebGLRenderer): Promise<Texture> {
  const { width, height, context } = await readPicture(url);
  const fullSize = width / 6;
  const sizes: number[] = [];
  for (let y = 0, size = fullSize; y < height; y += size, size /= 2) sizes.push(size);

  const target = new WebGLCubeRenderTarget(fullSize, {
    type: HalfFloatType,
    format: RGBAFormat,
    colorSpace: LinearSRGBColorSpace,
    generateMipmaps: false,
    minFilter: LinearMipmapLinearFilter,
    magFilter: LinearFilter,
    depthBuffer: false,
  });
  target.texture.mipmaps = sizes.map((size) => ({ width: size, height: size })) as never;
  Object.assign(target.texture, { name: 'PMREM', isPMREMTexture: true });
  renderer.initRenderTarget(target);

  // three.js cannot fill the smaller sizes of a cube by itself, so this part talks to WebGL directly
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const { __webglTexture } = renderer.properties.get(target.texture) as { __webglTexture: WebGLTexture };
  gl.bindTexture(gl.TEXTURE_CUBE_MAP, __webglTexture);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);

  const brightnessOf = Array.from({ length: 256 }, (_, i) => DataUtils.toHalfFloat((i / 255) ** 2 * BRIGHTEST));
  const opaque = DataUtils.toHalfFloat(1);
  let y = 0;
  sizes.forEach((size, level) => {
    for (let side = 0; side < 6; side++) {
      const pixels = context.getImageData(side * size, y, size, size).data;
      const light = new Uint16Array(pixels.length);
      for (let i = 0; i < pixels.length; i++) light[i] = i % 4 === 3 ? opaque : brightnessOf[pixels[i]];
      const face = gl.TEXTURE_CUBE_MAP_POSITIVE_X + side;
      gl.texSubImage2D(face, level, 0, 0, size, size, gl.RGBA, gl.HALF_FLOAT, light);
    }
    y += size;
  });
  renderer.resetState();
  return target.texture;
}
