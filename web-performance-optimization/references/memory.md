# Memory

Read this when: the scope includes a long-lived screen, a route change, a live feed, a chat, a dashboard, or the user says it gets slower the longer they stay.

Memory findings are quiet. Nothing looks broken, the tab just grows until it reloads itself, and on a phone the whole browser can be killed. Every case here needs a measurement across time, not a single snapshot.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| M1 | page | Listeners added and never removed | the source for every add listener call, against its remove call, and the Memory panel's listener count across a route change | the listener, where it is added, where the matching removal is missing, and the listener count that grows with each visit |
| M2 | page | Timers and intervals that never stop | the source for interval and timeout calls, and the Performance panel's timer activity after leaving the screen | the timer, its period, what it does, and the trace showing it still running after the screen is gone |
| M3 | page | Subscriptions and observers never disconnected | the source for observers, sockets, event streams and store subscriptions, and the count across navigations | the subscription, its creation site, the missing teardown, and the count that grows |
| M4 | page | Detached nodes kept alive by a reference | the Memory panel's heap snapshot, filtered to detached nodes, with the retainer path | the detached node, what retains it (a closure, a cache, a listener), and the size it holds |
| M5 | page | A cache or map with no bound | the source for module-level maps, caches and arrays that grow, and the heap's growth across a session | the structure, what it keys on, the entry count after a session, and the bound it needs |
| M6 | page | An effect or lifecycle hook with no cleanup | the source for every effect that subscribes, fetches, times or observes, against its return function | the effect, its dependencies, what it allocates per run, and the cleanup that is missing |
| M7 | page | A socket, stream or worker left open | the Network panel's open connections and the Application panel's workers, after leaving the screen | the connection or worker, its owner, and the fact that it is still open when the screen is gone |
| M8 | page | The heap grows over a session, and where | the Memory panel's allocation timeline recorded through a realistic session, then a comparison of snapshots taken at the start and at the end | the growth in bytes, the object types that account for it, and the retainer path to the code that creates them |

## How to prove a leak, not guess one

1. Record a realistic session: navigate in, use it the way a user does, navigate away. Twice.
2. Take a snapshot before, after the first visit, and after the second. A leak grows between the two visits; a cache that fills once does not.
3. Force garbage collection between snapshots, and say in the report that you did.
4. Compare the two snapshots, and follow the retainer path to a line of code. A leak without a retainer path is a guess.
5. A number from a development build is not the number. Measure the build that ships.
