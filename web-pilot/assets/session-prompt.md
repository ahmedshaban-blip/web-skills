# A prompt to hand an agent

Paste this at the start of a session, with the dev server already running:

```
Use the `wp` skill to drive the running web app.

App: http://localhost:3000   (the dev server is already running)
Goal: <one sentence: the flow to walk, or the bug to reproduce>
Done when: <the observable end state>

Rules: snap once, then act on refs. If you know the sequence, use
`wp run "click #3; type #4 ...; key enter"` and read the single diff. Do not
re-print the page. Finish with one line per step you took, plus anything that
failed.
```

And this, when the agent reports a page instead of doing the work:

```
Do not paste the page. Snap once, then act: wp click <ref> / wp type <ref>,
and read only the lines that come back.
```
