# kenedydev

This GitHub profile is a stack of animated SVGs that looks like a single image. Python draws each section, turns the text into paths and writes the CSS animations. Each linked section has its own image, so it can point to a different URL.

## How it is made

`scripts/build.py` generates `README.md` and `assets/`. These files are never edited by hand.

| File | Role |
| --- | --- |
| `scripts/content.py` | Page text, links and image descriptions |
| `scripts/page.py` | Desktop and phone layouts, text placement and section order |
| `scripts/sections.py` | Draws the name, headings, projects, lists, links and work cycle |
| `scripts/scene.py` | The base of every image: grid, light trails, text and animation |
| `scripts/lettering.py` | Text as paths, line wrapping and the neon glow |
| `scripts/geometry.py` | Lines, round corners and SVG path data |
| `scripts/build.py` | Writes the images and the README |
| `scripts/preview.py` | Captures a local preview in Chromium, at desktop and phone widths |
| `fonts/` | Each font next to its license |

```sh
pip install -r scripts/requirements.txt
python scripts/build.py
python scripts/preview.py tmp/wide.png
python scripts/preview.py tmp/phone.png --phone
python scripts/preview.py tmp/trail.png --live --times 8.4,14.1
```

`build.py` accepts another output folder, and `preview.py --help` lists the capture options. The preview needs `chromium` on the `PATH`, or its location in `CHROMIUM`.

## Design

- **Two layouts:** every image has a wide version and a `-phone` one. `<picture>` shows the phone version in windows up to 1011 px, because the README column is much narrower than the window.
- **Grid:** each line of body text takes one grid row. All sections share the same grid, so it continues from one image to the next.
- **Animation:** the light trails draw the page once, then come back now and then. With reduced motion, the images show the finished page.
- **CPU use:** a CSS animation that never ends keeps the browser busy even when nothing moves. So SMIL `<set>` timers switch a class on for a moment, and that class starts a short CSS animation. Between them, Chromium can go idle.

## Rules

- Do not use `infinite` CSS animations or SMIL `<animate>`. For anything that repeats, use `cue()` in `scene.py`.
- Keep each SVG self-contained, with no scripts or external files.
- Keep the image descriptions in sync with the visible text.
- Some texts have separate `_WIDE` and `_PHONE` versions. The build stops if a line is too wide.
- Look at both layouts after a change, and commit the generated files with the scripts.
- `README.md` has no blank lines, because Markdown would end the HTML block there.
