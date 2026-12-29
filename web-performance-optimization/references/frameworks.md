# Next.js and React

Read this when: the project is Next.js or React. These cases are about the framework's own decisions, not about JavaScript in general.

## Next.js

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| F1 | next | A client boundary sits too high, so the whole tree ships | the client boundary directive in the source tree, and the build output's client chunks per route | the file that declares the boundary, how many components sit under it, and which of them need interactivity |
| F2 | next | The rendering strategy per route is not the one the route needs | the route's own segment config, its data functions, and the response headers of a built and served page | the route, the strategy it actually uses (static, revalidated, dynamic, client only), and the work that runs per request because of it |
| F3 | next | The image component is bypassed or misconfigured | the source for plain image tags, the image config, and the served markup's srcset and sizes | the image, the loader or config it bypasses, the bytes it ships, and the sizes attribute that would fix it |
| F4 | next | Fonts load late or badly | the font loader's use, the generated font CSS, and the trace's font requests | the font, how it is loaded, whether it blocks text, and the loader option that changes it |
| F5 | next | Third-party scripts ignore the script component's strategies | every external script in the source, and the strategy each is given | the script, the strategy, what it delays, and the strategy its job actually needs |
| F6 | next | A heavy client component is imported eagerly | the imports in the route, and the build output's chunks for that route | the component, the chunk it pulls into the first load, and whether it can be deferred to interaction or to a later route |
| F7 | next | Link prefetch floods the network, or navigation pays full price | the links on the page, their prefetch settings, and the Network panel while hovering and scrolling a list | the links that prefetch on view, the requests they fire, and the setting that matches the page's real navigation pattern |
| F8 | next | The route or fetch cache is disabled, or set to cache what must be fresh | the route segment config, the fetch options, and the response headers | the route or fetch, the cache setting, and the request that runs when it should have been served from cache, or the stale data served when it should not |

## React

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| F9 | react next | Global state or a context value re-renders a whole subtree | the React profiler's commit list and why-did-this-render on the components that update | the state or context, the components that re-render with it, and how many of them render different output |
| F10 | react next | Memoisation is missing where it matters, or everywhere it does not | the profiler's render counts, and the props that change identity on every parent render | a component that re-renders on every parent render with props that did not change, named with the prop and its source |
| F11 | react next | List identity is unstable, so the list rebuilds | the source's keys, and the profiler when an item is added or removed | the key, why it changes, and the remount it causes |
| F12 | react next | Nothing streams and no boundary suspends, so the page waits for the slowest data | the route's data fetching, the suspense boundaries, and the trace's content paint against the data requests | the data that holds the paint, and the boundary that would let the rest paint first |
| F13 | react next | Effects fetch or subscribe on mount, and the mount happens more than once | the effect, its dependencies, and the Network panel's request count on a mount, a route change, and a development reload | the effect, its dependency array, the requests it fires per mount, and the cleanup it is missing |

## Examples

One example per framework, in `examples/`: the same four fixes written three ways, the smallest version that shows the shape. Read the one for the framework in front of you, and do not carry an API from one to another.

- `examples/next_example.tsx` - the image, the script, the client boundary and the dynamic import, in the Next.js form.
- `examples/react_example.jsx` - the deferred import, the effect with its cleanup, and the list key, in plain React.
- `examples/html_example.html` - the preload, the deferred script and the sized image, in plain HTML.

## Framework rules that outlive a version

- The boundary, the loader and the cache controls are the framework's own API: read them for the version in the project before you name them.
- A framework feature that removes a whole class of work (an image loader, a font loader, a streaming boundary) is worth more than a micro-optimisation in a component.
- Never move work to the client to make a number smaller on the server. The user pays for it on their device.
