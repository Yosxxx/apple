# Apple

An unofficial site about Apple's products, made to learn frontend, UI and whitespace: every iPhone, MacBook, AirPods, AirTag and iPod until the end of 2026. Static pages, built with Astro, Three.js and GSAP. No React.

**Do not push, publish or deploy until the owner says so.** Commit one feature at a time, with a short message that says what it adds.

## Commands

- `npm install` once, then `npm run dev` to work on it.
- `npm run build` writes the finished page to `dist`. `npm run preview` shows that build.

## Rules

- Every page is an HTML file of its own (the owner's design in FigCraft, December 2026). Only the main page `/` has two views in one page: the 3D landing page and the 3D history (the owner's own page: never replace or rearrange it, only add what they ask for). "The page" in the parts below about 3D means that one.
- Text, buttons and menus are always real HTML, never drawn in 3D.
- Our own models, pictures and words. No Apple font, video or photo.
- The only font is Inter, from `@fontsource-variable/inter`: semibold (600) with slightly tight letter spacing for titles, regular (400) for text. No SF Pro or other Apple font, not even as a fallback name.
- The menu bar and the tab titles say "Apple" (the owner's choice). That is Apple's trademark, so the footer line that says the site is unofficial always stays. The 3D models have Apple's logo where the real products have it (the owner's choice, December 2026): a part called `logo` in each GLB, made by `tools/logo.py`, which has its place, size and finish for every product. Its colour follows the colour you choose. The icon of the tab (`public/icon.svg`) is our own; the owner sees Apple's own icon with `npm run dev` only (`src/components/Icon.astro`, from `apple-drafts/private`).
- Code is easy to read before short: one step per line, names that say what a thing is, small functions, and a comment only for why. Lines are about 120 characters at most (Prettier style: `--print-width 120 --single-quote`).
- Colours and sizes are tokens in `src/styles/global.css`. Do not write a colour straight into a component when a token fits.

## Where things are

- `src/pages/`: `index` (the main page, in 3D), `iphone/ios`, and `[family]/` for the pages that every product shares: first page, `models`, `compare`, `history` and one page for each model.
- `src/components/site/Header.astro` is the one row on top of every product page (the owner's choice, not two rows): a breadcrumb on the left, whose product opens a list of all products, and the pages of the product on the right. The 3D histories have it too, always in view. Only the main page has `Nav.astro`.
- Our own controls, no library (the owner's choice): `src/styles/controls.css` has the look of buttons, chips, lists, small windows and colour dots, `src/components/menus/` has the product list, the Settings window, its switches, the phone menu and the colour picker, as plain Astro. No React, no Tailwind, no shadcn. A link that looks like a button gets the class `button`, or `button primary`.
- Icons come from Astro Icon (`<Icon name="tabler:arrow-right" />`), from the Tabler set. Not Lucide.
- `src/layouts/Page.astro` is the frame of every page, and `src/components/site/` has its parts. `src/scripts/site.ts` does what moves or can be chosen, `src/styles/site.css` is what these pages share.
- Every product has two histories, and they are the same stage (the owner's choice): the same models, poses, scenes and words. Only two things differ. In `history` you click a year, and below the stage is the list of what changed. In the 3D one you scroll or click, and it has Play. The iPhone: `HistoryTrack.astro` with `scripts/history.ts`, on `/iphone/history/` and on `/#history`. The others: `Years3d.astro` with `scripts/years3d.ts`, on `[family]/history` and `[family]/3d`. Never give one of them a picture or a scene of its own. History is not in the menu of the main page: you reach it from each product (the owner's choice). Every product has **one** model, one list of colours and one screen for each colour, on the main page, the overview, the details and both histories: `three/files.ts` is the only way to them. Never add a second model of the same product. `assets/models/<family>` and `assets/models.json` come from `apple-drafts/build_rest.py` (web) and `pack_web.py`; the 14-inch MacBook Pro and the AirPods Pro 3 come from `tools/site_models.py`, because the keyboard picture of the main page fits only that MacBook. The colours of the iPhone 18 Pro and the Duo are in `tools/colours`. `assets/screens/without-icons` has the wallpapers of the main page, without icons.
- `src/data/ecosystem.json` and `src/assets/ios/` come from `apple-drafts/site_data.py`, next to this folder. Never edit them by hand. The specifications of the Compare pages are in `apple-drafts/specs.py`, with their sources: a simplified view and a detailed one. `src/data/site.ts` is the way to them.
- The main page, in `src/components/`: `Landing.astro`, with `Story` and `Compare` as parts of their own. It has no history blocks and no Buy or Learn more buttons, and Compare and History are not in its menu (the owner's choices). `Turntable.astro` is the box around every live product. `History.astro` is the 3D history of the iPhone, and `Stage.astro` one year of it.
- Every model has a details page of its own (`[family]/[model].astro`), also every iPhone: `/iphone/iphone-18-pro/`. There are no pages for a whole year; "All of 2015" leads to that year in All models.
- **A product is never a picture** (the owner's choice): every page draws its 3D model. `Model3d.astro` is one that you turn by hand (the Duo folds, as on the main page). `Still3d.astro` with `scripts/stills.ts` is one that you cannot turn, for All models and "The three": drawn once and then thrown away, so a page with 55 iPhones stays light. `Place.astro` keeps the space, and `data/frames.json` has the size of each: one scale for a family, so heights are true. In both histories you also turn the iPhones (`hands` in `three/history.ts`).
- On the overview and details pages there is only the live 3D model, without a picture first and without a fade (the owner's choice): `Model3d.astro` loads its files with the page. In Chrome, Edge and Brave a page is prepared while the mouse rests on its link (`speculationrules` in `Page.astro`).
- On the overview and details pages every product turns by hand and changes colour: `Model3d.astro`, `menus/ColourPicker.astro` and `scripts/products.ts`. The colours and the parts they paint are in `apple-drafts/colours.py`, with their sources. An iPhone shows its front and back beside each other, and its wallpaper follows the colour: `src/assets/screens`, made by `apple-drafts/screens_colours.py`. The AirTag and the iPods of the main page use the same models.
- The product list in the header stays on the same page: from iPhone history to MacBook history.
- `src/data/`: texts, lists of pictures, and `layout.ts` for the screen sizes that scripts and styles share.
- `src/scripts/`: `main.ts` starts everything and switches between the views. `motion.ts` has every scroll movement, `settings.ts` the switches, `scrollbar.ts` our own scroll bar (it floats over the page and is always there: the owner’s choice), `history.ts` the pinned stage, `autoplay.ts` its Play button, `story.ts` the moving pictures, `scroll.ts` the mouse wheel, `live.ts` loads the live products.
- `src/scripts/three/`:
  - Shared: `files.ts` (which model, screen and colours), `engine.ts` (the one renderer), `light.ts`, `models.ts` (loading), `materials.ts`, `stand.ts` (the camera), `show.ts` (its place in the page), `hand.ts` (dragging, keys, going back).
  - One file per product: `macbook`, `keyboard`, `iphone`, `lenses`, `duo`, `airpods`.
  - The history: `history.ts` (from year to year), `historyPhone.ts` (one phone), `stage.ts` (where phones stand).
- `src/assets/`: every picture and 3D model. Do not edit these by hand: the scripts in `tools` and `apple-drafts` write them, and `apple-drafts/colours.py` has the rule for the names of the screens.
  - `models/<family>/<product>.glb` and `models.json`: one 3D model for each product, named after it. `screens/<iPhone>/<colour>.webp`: what is on its screen; `screens/macbook` and `screens/ipod` for the others, `screens/without-icons` for the main page. `colours`: the finishes of the main page. `shared`: light, lenses, keyboard.
  - `main-page`: the photo of the keyboard and the stills of the story. `stage`: the scenes of the iPhone history (`history.json` has the places of its phones). `story`: the frames of the full story. `ios`: the screens and icons of every iOS.
- `tools/`: Python and Blender scripts that make the models and pictures. The site itself never uses them.

A new live product is one file in `scripts/three/`, a `<Turntable live="name">` in `Landing.astro`, and a line in `PRODUCTS` in `live.ts`.

## How it behaves (the owner's choices)

- Only the lenses, the three story pictures and the AirPods follow the scroll. Every other product moves by hand only.
- A product goes back to how it stands in the design 3 seconds after you let go (`REST_AFTER` in `hand.ts`): the turn, the MacBook lid and the Duo's fold. A chosen colour stays, and changes at once, without a fade.
- The closed Duo on the left turns freely and does not fold. The open one on the right only folds.
- Only the iPhone 18 Pro is burgundy. Its colour dots change only the two phones you can turn. The MacBook is blue, and the Duo has a desert: by day for Star White, by night for Night Sky.
- Everything comes in the same way: fade in and rise 40 px (`rise` in `motion.ts`). Never a title without its picture, or the other way round.
- The switches Motion, Always play and Smooth scroll are all on at first. Motion starts off when the system asks for less motion.
- Changing pages has no animation, and nothing fades or rises on the product pages. Only the main page moves (GSAP and Three.js).
- Autoplay in the history never starts by itself, and stops as soon as you do anything.
- The scrollbar is only the bar, without arrow buttons.

### The parts of the landing page

| Part | What you can do | What scrolling does |
|---|---|---|
| MacBook Pro | Drag to turn it any way. Click or Enter shuts it and opens it again | Nothing |
| Keyboard | Press a key on your own keyboard, or tap one: it goes down and lights up. The page only watches the keys, they keep their normal work | Nothing |
| iPhone 18 Pro, front (left) and back (right) | Drag to turn each any way. Four colour dots for both | Nothing |
| Three lenses | Move the mouse, or tilt by dragging: light slides over the glass, up to 8° | The view moves closer |
| Explore the full story | Nothing | Three series of pictures play, and play backwards when you scroll up. No video |
| iPhone Duo, closed | Drag to turn it any way. Two colour dots for both Duos. Not shown on a phone | Nothing |
| iPhone Duo, open | Drag sideways to fold it. Click or Enter shuts it and opens it again | Nothing |
| AirPods Pro 3 | Drag to turn them any way | They float apart, turn once around and settle |
| Compare | Pictures only | Nothing |

### The history

- `#history`, or `#history/2012` for one year, has a stage for each iPhone from 2007 to 2026, and a quiet moment in 2011. It ends on its last stage, without a footer, as every 3D history (the owner's choice). There are no spin-offs: SE, mini, Plus, e, Air and Duo are ordinary iPhones: they are in All models, and each has its details page. A year of the history tells only about its own iPhone.
- The history and the 3D history of a product look the same, so nothing moves when you go from one to the other: `YearWords.astro` has the year, the name, a short text and three buttons for both, and no specifications (the owner's choice), `src/styles/history.css` all places.
- Scrolling through a year turns its phones a little. The address follows the year, so back and forward work.
- Clicking a year, or the left and right arrow keys, jumps to it. The Play button goes from year to year with time to read.
- The quiet moment has no phone. Leave it still.

### For everyone

- Every product you can move is one focus stop with a name. Arrow keys turn it by 15°, tilt it or fold it, Home goes back, and Enter or Space does the same as a click.
- With a finger, sideways moves the product and up or down scrolls the page. The mouse wheel always scrolls.
- Motion off: no scroll movement, no morphing, no fades. You can still move products by hand, and colours change at once.
- Text over pictures keeps a contrast of at least 4.5 to 1.
- Without JavaScript the page still shows all words and pictures, one part after the other.

## 3D

- No picture before a model, and none instead of it (the owner's choice): its place stays empty until it is there. Only the keyboard has one, because its photo lies on the 3D keys. If 3D fails, the page works on without it, without an error.
- One WebGL renderer for the whole page. Each part has a plain 2D canvas that gets its picture copied in. Never one WebGL canvas per product: browsers limit them.
- Draw only when something changed.
- Without a graphics chip the processor draws: less detail while something moves, sharp when it stands still.
- Between two years of the history the old phone becomes the new one: both are stretched to the same in-between size, and one fades into the other. Do not swap this for a plain crossfade.
- Models are in metres, +Y up. Phones show their back towards +Z. Find a material by its name and set its colour; the finishes of the main page are in `assets/colours`.
- What moves inside a model: `lid` in a MacBook (0 is open, 1.8326 is shut), `cover` in `iphone-duo.glb` (0 is flat, π is shut; `spine` only shows when it is almost shut), and `bud_left` and `bud_right` in `airpods-pro-3.glb`.
- `assets/history.json` has the size, the poses and the light of every year. The phone itself is the model of the other pages: `historyPhone.ts` joins its parts when it loads, so one rule can stretch it. `data/stages.json` has the words and where the pictures of the phones stand.
- Tone mapping is `NeutralToneMapping`. No live shadows and no transmission: both are too slow here. Phones that stand get a soft drawn shadow.
- The keyboard is a finished picture, projected onto the real shapes. Its picture, `macbook-pro-14.glb` and `assets/shared/keyboard.json` belong together.
- After a change of the lamps in `light.ts`, bake the light again (`bake.ts` says how).
- While developing, `lab.macbook`, `lab.iphone` and so on in the console show the inside of a product.

### Speed

- A model loads when its part is about one screen away. In the history the nearest years load first, two at a time, and years more than four away are thrown away once nine are loaded.
- At most 2 pixels for one CSS pixel, and 1.5 on a phone. If frames take longer than 20 ms for a whole second, the detail goes one step down.
- The light for computers without a graphics chip is loaded from two pictures, because working it out there takes seconds.

## Screen sizes

- Phone up to 639 px: one column. Tablet from 640 px: the columns of the desktop, closer together. Desktop menu from 900 px.
- The history uses tall pictures when the window is less than 1.45 times as wide as it is high, and wide ones otherwise.
- After a change of the layout, check from 320 to 3440 px wide, and phones held sideways: nothing wider than the window, no words over each other or cut off, and everything you tap at least 44 px high.

## Making models and pictures again

You only need this to change a product, a screen or a background.

- `python tools/make.py` shows the steps: `screens`, `models`, `pictures`, `backgrounds`, `film`, `site`, or `all`. The last one, `site`, writes small copies into `src/assets`.
- It needs Python with Pillow, Microsoft Edge, and [Blender](https://www.blender.org) 5.2 or newer. Everything was made with 5.2.6. Blender is not installed now. `site` works without it.
- The originals in full quality are in `apple-originals`, next to this folder. `tools/paths.py` knows where; set `APPLE_ORIGINALS` or `BLENDER` to use another place.
- One picture is much quicker than all of them. Every script says at its top how to run it by itself. For example, one picture of the iPhone: `blender -b --factory-startup -P tools/models/render.py -- iphone iphone-back`, and then `python tools/make.py site`.
- What to change: the colours of a product in `tools/colours`, its shape in `tools/models/<name>.py`, the angle of a picture in `tools/models/shots.py`, a stage in `tools/backgrounds/years_*.py`, where phones stand in `tools/history/scenes.html`.
- `apple-originals` also has Resident Evil 4 art that belongs to Capcom. It must never get into the site: `site_pictures.py` uses our own village for 2023. The owner's own 2023 card with that art is `apple-drafts/private/2023.webp`: only `npm run dev` shows it (`astro.config.mjs`), a build shows our village. The 3D history gets its forest, phones and screen from the other `2023-*.webp` there.

## Done means

- It works with mouse, touch and keyboard, in light and dark mode.
- It is complete with Motion off and with 3D off.
- `npm run build` works, and the console shows no errors.
