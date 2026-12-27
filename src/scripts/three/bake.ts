// Only while developing: works out the light of both rooms and gives it back as two pictures, for computers without a graphics chip.
// In the console of the working page, with a graphics card:
//   await lab.macbook.bake()
// It gives { day, night } as base64. Save them as src/assets/shared/light-day.webp and light-night.webp (lossless).
import { DataUtils, PMREMGenerator, type WebGLRenderer } from 'three';
import { BRIGHTEST, DAY, lightOf, nightWith } from './light';

/** one light has to do for all years, so its colour is somewhere in the middle */
const ROOMS = { day: DAY, night: nightWith([0.72, 0.6, 0.72]) };

/** the square root keeps the dark parts smooth (see BRIGHTEST) */
const toPixel = (light: number) => Math.round(Math.sqrt(Math.min(1, light / BRIGHTEST)) * 255);

async function toBase64(canvas: OffscreenCanvas) {
  const file = await canvas.convertToBlob({ type: 'image/png' });
  const bytes = new Uint8Array(await file.arrayBuffer());
  let text = '';
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text);
}

export async function bake(renderer: WebGLRenderer) {
  const generator = new PMREMGenerator(renderer);
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const baked: Record<string, string> = {};

  for (const [name, room] of Object.entries(ROOMS)) {
    const { texture } = lightOf(room, generator);
    const sizes = (texture.mipmaps as unknown as { width: number }[]).map((mipmap) => mipmap.width);
    const { __webglTexture } = renderer.properties.get(texture) as { __webglTexture: WebGLTexture };

    const canvas = new OffscreenCanvas(
      sizes[0] * 6,
      sizes.reduce((sum, size) => sum + size),
    );
    const context = canvas.getContext('2d')!;
    context.fillRect(0, 0, canvas.width, canvas.height);

    gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());
    let y = 0;
    sizes.forEach((size, level) => {
      for (let side = 0; side < 6; side++) {
        const face = gl.TEXTURE_CUBE_MAP_POSITIVE_X + side;
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, face, __webglTexture, level);
        const light = new Uint16Array(size * size * 4);
        gl.readPixels(0, 0, size, size, gl.RGBA, gl.HALF_FLOAT, light);

        const pixels = context.createImageData(size, size);
        for (let i = 0; i < light.length; i++) {
          pixels.data[i] = i % 4 === 3 ? 255 : toPixel(DataUtils.fromHalfFloat(light[i]));
        }
        context.putImageData(pixels, side * size, y);
      }
      y += size;
    });
    renderer.resetState();
    baked[name] = await toBase64(canvas);
  }
  return baked;
}
