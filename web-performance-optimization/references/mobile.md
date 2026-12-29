# Mobile and low-end devices

Read this when: every audit. The phone is the default target, and a laptop on an office connection is the best case, not the case.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| P1 | page site | The numbers came from a device and a network the user does not have | the throttle settings and the device used for every measurement in the run | the device class, the CPU throttle, the network profile, and the same cases re-measured at the phone profile |
| P2 | page | Scrolling and tapping stutter on a phone but not on a laptop | a trace recorded on the throttled profile while scrolling and tapping, read frame by frame | the missed frames, the device profile, and the case in `runtime.md` that owns each one |
| P3 | page | The page spends battery while the user is not looking at it | the Performance panel's activity while idle and in a background tab, and the source for timers, animation loops, polling and wake locks | the work that runs while idle, its period, and the case that owns it (`A4`, `M2`, `R3`) |
| P4 | page site | Bytes shipped that the user pays for on a metered connection | the Network panel's transferred bytes for the first load and for a repeat visit, at the mobile profile | the bytes, what they buy, and the saving available from the image, font and script cases |
| P5 | page | The small screen loads the desktop's assets | the served markup's responsive rules against the viewport the profile uses | the asset chosen at the small viewport, its size, and the rule that picked it (`I2`, `C6`) |
| P6 | page | Input feels slow on a low-end phone, even when the page looks loaded | the interaction trace at the phone profile, and the main-thread tasks around each interaction | the interaction, its delay at the profile, and the task that owns it (`R8`, `J8`) |

## The profile, stated once

Pick the profile at the start, name it in the report, and do not change it mid-run. A comparison between two profiles is not a comparison.
