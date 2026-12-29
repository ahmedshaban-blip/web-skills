# Frames and jank

Read this when: every audit, and always in optimize mode after a change. Loading is what the user waits for once; this is what they feel the whole time they use the page.

A frame is a deadline. Work that misses it is a dropped frame, and the user sees a stutter. Every case here names what misses the deadline and why.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| R1 | page | Long tasks block the main thread, so taps and frames wait | the Performance panel's long tasks, expanded to call stacks, with the interactions recorded in the same trace | each task over the browser's own long-task definition, its duration, the function that owns it, and the frame or tap that waited |
| R2 | page | Layout is forced to run synchronously, repeatedly, from script | the trace's layout blocks interleaved with script, and the console warnings the browser emits for a forced reflow | the read and the write that alternate in one function, the elements involved, and the layout time the pattern accounts for |
| R3 | page | Animation runs on the main thread instead of the compositor | the Rendering panel's paint flashing and layer borders, and the properties the animation changes | the animated property, whether it triggers layout or paint, and the transform or opacity version that does not |
| R4 | page | Components re-render far more than the screen changes | the React profiler or the framework's equivalent, and a render counter on the component that updates | the render count, the state or context that triggers it, and how many of those renders produced different output (`F9`, `F10`) |
| R5 | page | The DOM is larger and deeper than the screen needs | the console's node count, and the Rendering panel while scrolling | the node count, the depth, the list or subtree that dominates it, and what could be rendered on demand |
| R6 | page | Heavy parsing blocks the frame: a big document, a big JSON payload, or a large inline data block | the trace's parse and compile blocks, and the payload the page parses on load or on navigation | the payload, its size, the parse time it costs, and where it is parsed |
| R7 | page | Scroll and resize handlers do work inline | the source for scroll, resize, wheel and touch listeners, and the trace while scrolling | the listener, its passive setting, the work it does per event, and the throttle or frame-batched version that fixes it |
| R8 | page | Taps and typing feel slow, and which handler is responsible | the Performance panel's interaction entries, recorded while performing the interaction, with the handler's own time | the interaction, its total duration, the handler that dominates it, and the work that could leave the handler |
| R9 | page | Things move or flicker while the user reads | the Rendering panel's layout shift regions, and the shift entries with their sources | each region, the element that moved, and the cause: a late image, injected content, a font swap, a banner, an ad slot |
| R10 | page | A long list renders every row at once | the source's list render, the node count for the list, and the scroll behaviour in a trace | the list, its row count, the nodes it creates, and the windowing boundary that would keep the screen full and the DOM small |
| R11 | page | A form validates or saves on every keystroke | the source's input handlers, and the trace while typing in the field | the handler, the work it does per keystroke, and the event or the debounce that matches what the field needs |
| R12 | page | Video and embeds cost more than the space they fill | the Network panel and the trace for the video or the embedded frame, and what it loads before the user touches it | the embed, what it loads on page load, the main-thread and network cost, and the facade or lazy mount that defers it |

## How to record a jank trace

1. Throttle the CPU to the device class the report names. A stutter on a fast laptop is not the finding; a stutter on the phone is.
2. Record the interaction or the scroll, not the idle page. A trace of nothing shows nothing.
3. Read the frames first: which frames missed the deadline, and how long each took.
4. Then read the main thread for the frames that missed: which task, which function, which line.
5. Attribute the missed frame to one case in this file, and to one location. A frame with three causes gets three findings, not one vague one.
