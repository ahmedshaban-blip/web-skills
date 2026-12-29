# Images

Read this when: the page shows an image, which is almost always, and always when the largest element is an image.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| I1 | page | The format is not the one the browser would prefer | the Network panel's mime type and size per image, against the formats the served markup offers | the image, the format served, the bytes saved by the format the markup does not offer, and the markup that would offer it |
| I2 | page | One file for every screen size | the served markup's srcset and sizes, and the image's natural size against its rendered size | the image, its natural and rendered dimensions, the bytes wasted on the device the report names, and the set of widths that fits the layout |
| I3 | page | Images with no dimensions, so the page moves when they arrive | the served markup for width, height, aspect ratio or a reserved box, and the layout shift entries that name the image | the image, the shift it causes, and the attribute or reserved box that would stop it |
| I4 | page | Loading and priority are the same for every image | every image's loading and priority attributes, and which image is the largest element | the image above the fold that waits its turn, or the image below the fold that competes with the first screen, with the attribute to change |
| I5 | page | The file is bigger than it needs to be | the file's bytes against its displayed size and the quality it is encoded at | the image, its bytes, its displayed size, and the re-encode that keeps it visually the same |
| I6 | page | No image optimisation in the pipeline at all | the project's image tooling: a loader, a CDN, a build step, or nothing | the pipeline that is missing, and the images that arrive at their original size because of it |
| I7 | page | Animated images shipped as a video-sized file | the file's format and bytes for anything animated | the file, its bytes, and the video or animated format that would replace it |
| I8 | page | Icons and decoration shipped as raster images | the markup, and the images whose rendered size is small | the images, and the vector or CSS that replaces them |
| I9 | page | Vector files carrying more than they draw | the SVG's own size and its metadata, embedded fonts or editor leftovers | the file, its bytes, and the share of it that draws nothing on screen |

## The order that matters

1. Dimensions first: a sized image cannot shift the page, and the rest is a bandwidth question.
2. Then priority: exactly one image is the first screen's hero, and it is discovered early.
3. Then format and width: the same picture, encoded for the screen that will show it.
4. Then quality: the last bytes are the ones nobody can see.
