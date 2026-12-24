// Loading models and pictures.
import {
  LinearFilter,
  LinearMipmapLinearFilter,
  SRGBColorSpace,
  TextureLoader,
  type Object3D,
  type Texture,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { live } from '../live';
import { engine } from './engine';

export async function loadPicture(url: string) {
  const texture = await new TextureLoader().loadAsync(url);
  texture.colorSpace = SRGBColorSpace;
  texture.flipY = false;
  texture.anisotropy = live.simple ? 2 : engine().renderer.capabilities.getMaxAnisotropy();
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  return texture;
}

const keptPictures = new Map<string, Promise<Texture>>();
/** a picture that is used more than once, like the screen of a finish */
export function sharedPicture(url: string) {
  if (!keptPictures.has(url)) keptPictures.set(url, loadPicture(url));
  return keptPictures.get(url)!;
}

/** a model that is not kept: for the history, which throws old phones away */
export async function loadModel(url: string): Promise<Object3D> {
  await engine().prepare();
  return (await new GLTFLoader().loadAsync(url)).scene;
}

const keptModels = new Map<string, Promise<Object3D>>();
/** a copy of the model in this file. Two parts of the page may show the same one */
export async function sharedModel(url: string) {
  if (!keptModels.has(url)) keptModels.set(url, loadModel(url));
  return (await keptModels.get(url)!).clone();
}
