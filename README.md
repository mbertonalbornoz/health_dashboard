# health_dashboard

A training and health dashboard in a single HTML file: ten screens, frosted glass cards over a photo, and hand-drawn SVG charts with hover readouts. There are no dependencies. The only thing it loads from the web is the Manrope font.

**Everything in this repository is sample data.** The athlete, the numbers, the competitions and the running route are invented by `make_sample.py`.

## See it

Open `sample.html` in a browser.

## Use your own numbers

1. Copy `data.sample.json` to `data.json`, set `sample` to `false` and replace the values.
2. Run `python3 build.py`.
3. Open `index.html`.

`data.json` and `index.html` are in `.gitignore`, so your real health data is not committed. Check `git status` before you push anyway.

## Files

| File | What it is |
| --- | --- |
| `template.html` | The page: styles, charts and screens |
| `build.py` | Puts the data and photo into the template |
| `make_sample.py` | Generates `data.sample.json` from a fixed random seed |
| `data.sample.json` | The invented data |
| `sample.html` | The built page with the invented data |
| `photo.jpg` | The background |

## Photo

[Black barbell on tile flooring](https://unsplash.com/photos/black-barbell-on-tile-flooring-Yuv-iwByVRQ) by Victor Freitas, under the [Unsplash License](https://unsplash.com/license).
