# Apple

An unofficial remake of Apple's website, made to learn frontend, UI and whitespace. Not affiliated with Apple.

- **Landing page:** a MacBook, an iPhone, a folding iPhone and AirPods in live 3D. You can turn, fold and close them, and press the keys of the keyboard.
- **History:** every iPhone from 2007 to 2026. While you scroll, one phone turns into the next.
- Light and dark mode, from small phones to very wide screens. It also works with less motion and without 3D.

![Landing page: MacBook Pro in live 3D below its title](docs/macbook.webp)

## Preview

| iPhone 18 Pro | iPhone Duo | History |
|---|---|---|
| ![iPhone 18 Pro in burgundy, seen from the back](docs/iphone.webp) | ![iPhone Duo, closed and open](docs/duo.webp) | ![The year 2017 in the history, with the iPhone X](docs/history.webp) |

**On a phone**

![MacBook Pro, iPhone 18 Pro and the year 2012 on a phone](docs/phone.webp)

## Run it

You need [Node.js](https://nodejs.org) 22.23 or newer.

```
npm install
npm run dev
```

Then open the address that it shows, usually http://localhost:4321.

`npm run build` writes the finished page to `dist`, and `npm run preview` shows it.

## Made with

[Astro](https://astro.build), [Three.js](https://threejs.org), [GSAP](https://gsap.com) and the font [Inter](https://rsms.me/inter/). The 3D models and pictures were made in Blender for this site, with the scripts in `tools`.

How the code works, and the rules for changing it, are in [CLAUDE.md](CLAUDE.md).

## Good to know

Apple, iPhone, MacBook and AirPods are trademarks of Apple Inc. This is a private person's own site, not made by Apple: nothing here is for sale, and it uses no font, photo or video of Apple. The logo on the 3D models is Apple's trademark: it is only there because the real products have it.
