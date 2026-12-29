# Versions: read them, pin nothing

Read this when: any step touches a framework, a package, a browser API or a tool.

## The rule

- This skill pins no version. Not in prose, not in a snippet, not in a table, not in a comment, not in an example.
- Read the framework and its major version from the project's own manifest, and say which one you found.
- Read the primitive you are about to use from the official documentation for that version, today.
- Write what you read, and the date, into the scratch file, and carry it into the report.
- A number you did not read today is not a version. "Latest" without a number you read is not a version either.

## The check, in order

1. **The manifest**: the framework, its version, the router, the package manager, the script runner, and the build tool.
2. **The build output**: what the current build actually produced, per route, before you judge any bundle size.
3. **The framework's own docs** for the primitive you are about to name or use: the image component, the script component, the font loader, the client boundary, the cache and revalidate controls, the dynamic import.
4. **The browser's own docs** for the API the case depends on: the observer entry types, the resource timing fields, the frame timing, the navigation and bfcache events.
5. **The tool's own docs** for the tool the case tells you to run: the browser's panels, the command line flags, the report format.

## Signatures that move

Do not trust these from memory. Re-read them for the version you found:

- The image component's props: priority, sizes, fill, quality, and how the loader and the optimizer are configured.
- The script component's loading strategies and their names.
- The font loader's API and the subsetting options it exposes.
- The client boundary directive and what it pulls into the bundle.
- The route-level cache and revalidate controls, and the fetch cache controls, which have changed more than once.
- The dynamic import helper and whether it can disable server rendering.
- The observer entry types and their fields, including which ones are deprecated in favour of a newer entry.
- The web-vitals library's function names and what it reports them to.

## Classify, do not just compare

An audit reports an available update only when it changes the work:

- **Material**: a breaking change, a deprecation that affects this site, a metric that changed meaning, a removed API the project uses.
- **Routine**: no effect on this site. Say plainly that it is not material.

The choice is the user's. An audit never performs an update.

## A dependency that fails the check

Say so and stop. Do not pin an older major to keep a remembered snippet working, and do not build advice on a package whose own page is unmaintained or marked experimental.
