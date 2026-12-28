# Media

Images, video, audio waveforms, Lottie and Rive on the web, with the loading behaviour that keeps them out of the layout shift.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Image fade-in** | `img[data-loaded]` + an opacity transition, `decoding="async"` | 150 ms fade | 220 ms fade | 300 ms fade + 4px rise |
| **Blur-up** | A tiny inline placeholder blurred, cross-faded to the full image | 200 ms cross-fade | 320 ms cross-fade, blur 12px→0 | 450 ms cross-fade, blur 20px→0 |
| **Video controls** | Native controls, or a custom bar that fades on idle | 150 ms fade, hide after 2.5 s | 220 ms fade, hide after 3 s | 300 ms fade, hide after 3 s |
| **Waveform** | `AnalyserNode` + canvas, or a pre-computed peaks array drawn to canvas | Static bars | 60 fps bars, 1px minimum | 60 fps bars with a peak-hold cap |
| **Lottie** | `lottie-web` or `dotlottie`, one JSON, `renderer: 'svg'` | Static first frame | One-shot play on mount | One-shot play with a scroll trigger |
| **Rive** | `.riv` with a state machine, `rive-app/canvas` | Static frame | State machine on interaction | State machine + data binding |
| **Autoplay video** | `muted` + `playsinline` + `autoplay`, poster frame, paused off-screen | Do not autoplay | Autoplay only below the fold of a marketing page | Autoplay with a visible pause control |
| **Image hover zoom** | `transform: scale` inside an `overflow: hidden` frame | 150 ms, 1.02 | 220 ms, 1.04 | 300 ms, 1.06 |

## 2. Rules

1. **Reserve the space.** `width`/`height` attributes or `aspect-ratio` on every image and video, or the page shifts when they load.
2. **Never fade in the LCP image.** If the hero image is the largest paint, it is visible from the first frame. See `references/performance.md` §3.
3. **`loading="lazy"` below the fold only,** with `fetchpriority="high"` on the hero.
4. **Decode before you reveal.** Fading in a half-decoded image looks like a glitch: `await img.decode()` where the browser supports it.
5. **A canvas animation stops when it is off-screen.** `IntersectionObserver` pauses the loop; a canvas that runs behind the fold burns battery for nothing.
6. **Lottie is a file size decision.** A JSON animation is often heavier than a video or a CSS sequence; if the motion is simple, build it in CSS.
7. **Autoplay needs `muted` and `playsinline`.** Unmuted autoplay is blocked, and a video that does not play leaves a black box.
8. **A video pauses when the overlay closes.** Release the source and pause, or the decoder keeps running.
9. **Reduced motion.** No autoplay, no Lottie loop, no hover zoom: show the poster or the final frame. See `references/motion.md` §7.

## 3. Code

### Fade an image in after decode

```jsx
function Img({ src, alt, width, height }) {
  const [loaded, setLoaded] = useState(false);
  return (
    <img
      src={src} alt={alt} width={width} height={height}
      decoding="async" data-loaded={loaded}
      onLoad={() => setLoaded(true)}
    />
  );
}
```

```css
img[data-loaded="false"] { opacity: 0; }
img { transition: opacity var(--motion-move) var(--ease-out); }
@media (prefers-reduced-motion: reduce) { img { transition: none; opacity: 1; } }
```

### A canvas loop that stops off-screen

```js
const io = new IntersectionObserver(([entry]) => {
  if (entry.isIntersecting) start(); else stop();
});
io.observe(canvas);
```

### Custom video controls that fade

```css
.video-controls { transition: opacity 220ms var(--ease-out); }
.video-controls[data-idle="true"] { opacity: 0; pointer-events: none; }
```

## 4. Never

- Fade in the hero image, the LCP element.
- Autoplay with sound.
- Run a canvas or WebGL loop on a page that is scrolled away from.
- Add a 400 KB Lottie file for a checkmark.
- Animate an image's `width` on hover; scale inside a clipped frame.
- Leave a video playing behind a closed modal.

## 5. Scope

Images, video, audio visualisation, Lottie and Rive in any web stack. Streaming, transcoding and codec choice are out of scope.
