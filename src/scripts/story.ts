// The three moving pictures of "Explore the full story": each is a series of frames, and the scroll decides which one you see.
// Scrolling down plays it, scrolling up plays it backwards.
import { motionIsOn, savesData, watchPage } from './page';

interface Tile {
  /** how far the scroll has moved it, from 0 to 1. Kept here too, for when the frames load later */
  progress: number;
  showFrame?: (progress: number) => void;
}
const tiles = new Map<HTMLElement, Tile>();

export function playTile(element: HTMLElement, progress: number) {
  const tile = tiles.get(element);
  if (!tile) return;
  tile.progress = progress;
  tile.showFrame?.(progress);
}

/** the frames load once, when the part is about a screen away. While Motion is off, the still pictures lie on top */
export function startStory() {
  if (savesData()) return;

  async function loadTile(element: HTMLElement) {
    const tile = tiles.get(element)!;
    try {
      const { loadFrames } = await import('./storyFrames');
      tile.showFrame = await loadFrames(element);
      tile.showFrame(tile.progress);
    } catch (error) {
      console.warn('A moving picture could not load, so its still stays.', error);
    }
  }

  const nearby = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting || !motionIsOn()) continue;
        nearby.unobserve(target);
        loadTile(target as HTMLElement);
      }
    },
    { rootMargin: '120% 0px' },
  );
  for (const element of document.querySelectorAll<HTMLElement>('[data-series]')) {
    tiles.set(element, { progress: 0 });
    nearby.observe(element);
  }

  // Motion was switched on: look again at the tiles that did not load yet
  watchPage(['data-motion'], () => {
    for (const [element, tile] of tiles) {
      if (tile.showFrame) continue;
      nearby.unobserve(element);
      nearby.observe(element);
    }
  });
}
