/** when the history shows its tall stage. A style sheet cannot import this, so Stage.astro and History.astro repeat it in their @media rules */
export const TALL_STAGE = '(max-aspect-ratio: 145/100), (max-width: 999px) and (min-height: 560px)';

/** when the history window on the landing page is tall (also in HistoryDoor.astro) */
export const TALL_WINDOW = '(max-width: 639px)';
