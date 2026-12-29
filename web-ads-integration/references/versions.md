# Versions: read them at run time, pin nothing

Read this when: any step touches a dependency, a framework file, or a vendor API.

## The rule

- This skill pins no version. Not in prose, not in a snippet, not in a table, not in a comment.
- Read the framework's version from the project's own manifest, and say which one you found.
- Read the vendor's API from the vendor's own page today, and write the code against what it shows.
- Say which version you found, and the date you read it, in the plan and in the walkthrough.
- A number you did not read today is not a version. "Latest" without a number you read is not a version either.
- If a package was last published years ago, or its own page says beta, experimental or deprecated, say so before planning around it.

## The check, in order

1. The project's manifest: the framework, its major version, the router, and the script runner it uses.
2. The framework's own docs for the primitive you are about to use: the effect, the script component, the client boundary.
3. The vendor's integration guide for the route the user chose, read today.
4. The vendor's reference for each call you are about to make, including whether it is marked deprecated.
5. Write down what you found, with the date, before you write code.

## The vendor tag is a URL, not a version

- The AdSense script and the GPT library are served from Google's domains, and Google serves the current build there. Never copy the file into the repo, never bundle it, and never load it from a mirror.
- Google's own guidance is to load GPT only from a Google domain. Treat a vendored copy as a defect, not a convenience.

## Signatures that move

Do not trust these from memory. Re-read them for the version you found.

- The initial-load flag and the refresh call, which is how a consent gate holds a request back.
- The out-of-page slot call, and the enum for the interstitial and rewarded formats.
- The empty-slot collapse behaviour: the PubAdsService method is marked deprecated in the current reference, so read it for the replacement.
- The child-directed and under-age signals on the request.
- The script component's loading strategies, if the user is on Next.js.
- The framework's client boundary and its effect cleanup, which is where a slot leak comes from.

## A route or a package whose own page says beta

- Read the vendor's page and quote its own word. Amazon's Web SDK documentation describes that SDK as beta, and the plan, the walkthrough and `prerequisites.md` carry that word next to it.
- Name the alternative beside it: a direct line item in Ad Manager, or the same demand through Open Bidding. A beta integration is the user's choice with the fact in front of them.
- A managed network's door moves: a traffic or revenue floor read today is not a floor to repeat next month. Read the page again before quoting a number, and never quote one from this skill.

## A dependency that fails the check

Say so and stop. Do not pin an older major to keep a remembered snippet working, and do not build on a community wrapper whose own page is unmaintained.
