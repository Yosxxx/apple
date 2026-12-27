// The frames of one moving picture. In a file of its own, so it only loads when you come near the story.
import { clamp } from './math';

const files = import.meta.glob<string>('../assets/story/*/*.webp', { eager: true, query: '?url', import: 'default' });

const framesOf = (series: string) =>
  Object.keys(files)
    .filter((path) => path.includes(`/story/${series}/`))
    .sort()
    .map((path) => files[path]);

function loadImage(url: string) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const image = new Image();
    image.decoding = 'async';
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = url;
  });
}

/** loads the frames of one tile and shows them over its picture. Returns how to move it: 0 is the first frame, 1 the last */
export async function loadFrames(tile: HTMLElement) {
  const frames = await Promise.all(framesOf(tile.dataset.series!).map(loadImage));

  const canvas = document.createElement('canvas');
  canvas.width = frames[0].naturalWidth;
  canvas.height = frames[0].naturalHeight;
  canvas.setAttribute('aria-hidden', 'true');
  const context = canvas.getContext('2d')!;

  let shown = -1;
  function showFrame(progress: number) {
    // one whole picture at a time: mixing two of them looks blurred
    const now = Math.round(clamp(progress) * (frames.length - 1));
    if (now === shown) return;
    shown = now;
    context.drawImage(frames[now], 0, 0);
    // make the neighbours ready before you get there
    for (const next of [now + 1, now + 2, now + 3, now - 1, now - 2]) frames[next]?.decode().catch(() => {});
  }

  showFrame(0);
  tile.append(canvas);
  return showFrame;
}
