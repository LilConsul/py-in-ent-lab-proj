# Geralt's images and lines

- One image per mood state: `happy`, `fine`, `grumpy`, `sad`, `dying`, `dead`.
- File name = state name, extension `png`, `jpg`, `webp` or `svg`.
- A photo (`png`/`jpg`/`webp`) wins over the `svg` placeholder of the same state,
  so to use a real photo just drop e.g. `sad.jpg` here; no code changes.
- If a state has no image at all, the card falls back to another state's image.
- The dashboard shrinks and greys the image by health; do not pre-shrink photos.
  About 800 px on the long side is plenty.
- `lines.json`: Geralt's lines by mood state and by situation. Keep them original
  (no quotes from the games or books), at most 120 characters each.
