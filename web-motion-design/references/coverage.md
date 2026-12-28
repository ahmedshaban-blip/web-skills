# Coverage

Complete inventory map from every motion interaction ID (A1 to O<n>) to its owning reference file and the row name in that file's decision table.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| ID | Interaction | Owning file | Row name |
|---|---|---|---|
| **A1** | Route change | `references/navigation.md` | `Route change` |
| **A2** | Cross-document transition | `references/navigation.md` | `Cross-document transition` |
| **A3** | Shared element | `references/navigation.md` | `Shared element` |
| **A4** | Tab content | `references/navigation.md` | `Tab content` |
| **A5** | Carousel | `references/navigation.md` | `Carousel` |
| **A6** | Page indicator | `references/navigation.md` | `Page indicator` |
| **A7** | Stepper | `references/navigation.md` | `Stepper` |
| **A8** | Theme change | `references/navigation.md` | `Theme change` |
| **A9** | Scroll restoration | `references/navigation.md` | `Scroll restoration` |
| **A10** | Back navigation | `references/navigation.md` | `Back navigation` |
| **B1** | Modal dialog | `references/overlays.md` | `Modal dialog` |
| **B2** | Backdrop | `references/overlays.md` | `Backdrop` |
| **B3** | Drawer | `references/overlays.md` | `Drawer` |
| **B4** | Sheet | `references/overlays.md` | `Sheet` |
| **B5** | Popover | `references/overlays.md` | `Popover` |
| **B6** | Menu | `references/overlays.md` | `Menu` |
| **B7** | Tooltip | `references/overlays.md` | `Tooltip` |
| **B8** | Toast | `references/overlays.md` | `Toast` |
| **B9** | Command palette | `references/overlays.md` | `Command palette` |
| **B10** | Coach marks | `references/overlays.md` | `Coach marks` |
| **B11** | Sheet drag to dismiss | `references/overlays.md` | `Sheet drag to dismiss` |
| **C1** | Scroll reveal | `references/scroll.md` | `Scroll reveal` |
| **C2** | Scroll-linked header | `references/scroll.md` | `Scroll-linked header` |
| **C3** | Parallax | `references/scroll.md` | `Parallax` |
| **C4** | FLIP reflow | `references/scroll.md` | `FLIP reflow` |
| **C5** | Infinite list | `references/scroll.md` | `Infinite list` |
| **C6** | Smooth anchor scroll | `references/scroll.md` | `Smooth anchor scroll` |
| **C7** | Sticky element | `references/scroll.md` | `Sticky element` |
| **C8** | Overscroll | `references/scroll.md` | `Overscroll` |
| **C9** | Scroll progress bar | `references/scroll.md` | `Scroll progress bar` |
| **D1** | Pointer drag | `references/gestures.md` | `Pointer drag` |
| **D2** | Swipe to dismiss | `references/gestures.md` | `Swipe to dismiss` |
| **D3** | Drag to reorder | `references/gestures.md` | `Drag to reorder` |
| **D4** | Slider drag | `references/gestures.md` | `Slider drag` |
| **D5** | Pinch zoom | `references/gestures.md` | `Pinch zoom` |
| **D6** | Drag to confirm | `references/gestures.md` | `Drag to confirm` |
| **D7** | Press and hold | `references/gestures.md` | `Press and hold` |
| **D8** | Long press menu | `references/gestures.md` | `Long press menu` |
| **E1** | Clip-path wipe | `references/reveals.md` | `Clip-path wipe` |
| **E2** | Mask reveal | `references/reveals.md` | `Mask reveal` |
| **E3** | 3D flip | `references/reveals.md` | `3D flip` |
| **E4** | SVG path draw | `references/reveals.md` | `SVG path draw` |
| **E5** | Circular reveal | `references/reveals.md` | `Circular reveal` |
| **E6** | Text mask reveal | `references/reveals.md` | `Text mask reveal` |
| **E7** | Gradient wipe | `references/reveals.md` | `Gradient wipe` |
| **E8** | Image mask expand | `references/reveals.md` | `Image mask expand` |
| **F1** | Image fade-in | `references/media.md` | `Image fade-in` |
| **F2** | Blur-up | `references/media.md` | `Blur-up` |
| **F3** | Video controls | `references/media.md` | `Video controls` |
| **F4** | Waveform | `references/media.md` | `Waveform` |
| **F5** | Lottie | `references/media.md` | `Lottie` |
| **F6** | Rive | `references/media.md` | `Rive` |
| **F7** | Autoplay video | `references/media.md` | `Autoplay video` |
| **F8** | Image hover zoom | `references/media.md` | `Image hover zoom` |
| **G1** | Number change | `references/data-display.md` | `Number change` |
| **G2** | Chart draw-in | `references/data-display.md` | `Chart draw-in` |
| **G3** | Live ticker | `references/data-display.md` | `Live ticker` |
| **G4** | Skeleton | `references/data-display.md` | `Skeleton` |
| **G5** | Progress bar | `references/data-display.md` | `Progress bar` |
| **G6** | Indeterminate progress | `references/data-display.md` | `Indeterminate progress` |
| **G7** | Countdown | `references/data-display.md` | `Countdown` |
| **G8** | Table row update | `references/data-display.md` | `Table row update` |
| **G9** | Sync indicator | `references/data-display.md` | `Sync indicator` |
| **G10** | Offline indicator | `references/data-display.md` | `Offline indicator` |
| **H1** | First paint | `references/brand-reveal.md` | `First paint` |
| **H2** | Hero entrance | `references/brand-reveal.md` | `Hero entrance` |
| **H3** | Logo path draw | `references/brand-reveal.md` | `Logo path draw` |
| **H4** | Logo mask reveal | `references/brand-reveal.md` | `Logo mask reveal` |
| **H5** | Wordmark stagger | `references/brand-reveal.md` | `Wordmark stagger` |
| **H6** | Logo shine sweep | `references/brand-reveal.md` | `Logo shine sweep` |
| **H7** | Preloader | `references/brand-reveal.md` | `Preloader` |
| **H8** | Preloader exit | `references/brand-reveal.md` | `Preloader exit` |
| **H9** | Font swap | `references/brand-reveal.md` | `Font swap` |
| **I1** | Hover | `references/desktop.md` | `Hover` |
| **I2** | Focus ring | `references/desktop.md` | `Focus ring` |
| **I3** | Cursor | `references/desktop.md` | `Cursor` |
| **I4** | Window resize | `references/desktop.md` | `Window resize` |
| **I5** | File drop | `references/desktop.md` | `File drop` |
| **I6** | Keyboard shortcut hint | `references/desktop.md` | `Keyboard shortcut hint` |
| **I7** | Sticky toolbar | `references/desktop.md` | `Sticky toolbar` |
| **I8** | Custom scrollbar | `references/desktop.md` | `Custom scrollbar` |
| **J1** | Haptic on toggle | `references/feedback.md` | `Haptic on toggle` |
| **J2** | Haptic on success | `references/feedback.md` | `Haptic on success` |
| **J3** | Haptic on error | `references/feedback.md` | `Haptic on error` |
| **J4** | Sound cue | `references/feedback.md` | `Sound cue` |
| **J5** | Sound on error | `references/feedback.md` | `Sound on error` |
| **J6** | Autoplay sound | `references/feedback.md` | `Autoplay sound` |
| **J7** | Visual fallback | `references/feedback.md` | `Visual fallback` |
| **K1** | Anticipation | `references/principles.md` | `Anticipation` |
| **K2** | Squash and stretch | `references/principles.md` | `Squash and stretch` |
| **K3** | Follow-through | `references/principles.md` | `Follow-through` |
| **K4** | Arcs | `references/principles.md` | `Arcs` |
| **K5** | Slow in and slow out | `references/principles.md` | `Slow in and slow out` |
| **K6** | Timing and spacing | `references/principles.md` | `Timing and spacing` |
| **K7** | Exaggeration | `references/principles.md` | `Exaggeration` |
| **K8** | Secondary action | `references/principles.md` | `Secondary action` |
| **K9** | Staging | `references/principles.md` | `Staging` |
| **L1** | Transition | `references/technique.md` | `Transition` |
| **L2** | Keyframes | `references/technique.md` | `Keyframes` |
| **L3** | WAAPI | `references/technique.md` | `WAAPI` |
| **L4** | Spring | `references/technique.md` | `Spring` |
| **L5** | Friction and momentum | `references/technique.md` | `Friction and momentum` |
| **L6** | FLIP | `references/technique.md` | `FLIP` |
| **L7** | Clip and mask | `references/technique.md` | `Clip and mask` |
| **L8** | 2D and 3D transforms | `references/technique.md` | `2D and 3D transforms` |
| **L9** | Path draw | `references/technique.md` | `Path draw` |
| **L10** | Canvas particles | `references/technique.md` | `Canvas particles` |
| **L11** | Scroll-driven | `references/technique.md` | `Scroll-driven` |
| **L12** | Text motion | `references/technique.md` | `Text motion` |
| **L13** | Image motion | `references/technique.md` | `Image motion` |
| **L14** | Procedural background | `references/technique.md` | `Procedural background` |
| **L15** | Typed custom properties | `references/technique.md` | `Typed custom properties` |
| **M1** | Reduced motion | `references/accessibility.md` | `Reduced motion` |
| **M2** | Screen reader focus | `references/accessibility.md` | `Screen reader focus` |
| **M3** | Focus visible | `references/accessibility.md` | `Focus visible` |
| **M4** | Vestibular safety | `references/accessibility.md` | `Vestibular safety` |
| **M5** | Photosensitive flashing | `references/accessibility.md` | `Photosensitive flashing` |
| **M6** | Reduced transparency | `references/accessibility.md` | `Reduced transparency` |
| **M7** | High contrast | `references/accessibility.md` | `High contrast` |
| **M8** | Autoplay control | `references/accessibility.md` | `Autoplay control` |
| **M9** | Zoom and reflow | `references/accessibility.md` | `Zoom and reflow` |
| **N1** | Motion tokens | `references/systems.md` | `Motion tokens` |
| **N2** | Choreography table | `references/systems.md` | `Choreography table` |
| **N3** | Browser conventions | `references/systems.md` | `Browser conventions` |
| **N4** | Motion audit table | `references/systems.md` | `Motion audit table` |
| **N5** | Playwright motion test | `references/systems.md` | `Playwright motion test` |
| **N6** | Reduced-motion test | `references/systems.md` | `Reduced-motion test` |
| **N7** | Visual regression | `references/systems.md` | `Visual regression` |
| **N8** | Figma handoff | `references/systems.md` | `Figma handoff` |
| **N9** | Bundle budget | `references/systems.md` | `Bundle budget` |
| **O1** | Figma to code | `references/method.md` | `Figma to code` |
| **O2** | Motion spec document | `references/method.md` | `Motion spec document` |
| **O3** | Motion audit | `references/method.md` | `Motion audit` |
| **O4** | Judging whether the motion helped | `references/method.md` | `Judging whether the motion helped` |
| **O5** | Lottie or After Effects export | `references/method.md` | `Lottie or After Effects export` |
| **O6** | Performance budget | `references/method.md` | `Performance budget` |

## 2. Rules

1. **Zero timing numbers.** This file maps interactions to files and row names only; the numbers live in the owning reference file.
2. **Exact row parity.** Every row name in the table above matches a bold row in the decision table of the file it names, character for character.
3. **Single owner.** Each interaction appears in exactly one decision table across the skill.
4. **Additive.** A new interaction row in a reference file needs a row here, and the test suite fails until it has one.
5. **Reduced motion.** The reduced-motion rule lives in `references/motion.md` §7 and is restated in each owning file; it is never redefined here.

## 3. Code

The map is data, not code. The test suite reads both sides and compares them:

```bash
python3 -m unittest discover -s tests -v
```

## 4. Never

- Never duplicate a duration, an easing or a distance in this file.
- Never add a row here for an interaction the owning file does not have.
- Never split one interaction across two owning files without saying so in the row.

## 5. Scope

All 136 interactions across the 15 area reference files of this skill.
