# health_dashboard

A training and health dashboard in a single HTML file: ten screens, frosted glass cards over a photo, and hand-drawn SVG charts with hover readouts. There are no dependencies. The only thing it loads from the web is the Manrope font.

**Everything in this repository is sample data.** The athlete, the numbers, the competitions and the running route are invented by `make_sample.py`.

## Run it and see the dashboard

There is nothing to install and no server to start. The dashboard is one HTML file that opens in your browser. In Terminal, on a Mac:

```
cd ~/Documents/Python/health_dashboard   # or wherever you cloned it
open index.html                          # your real numbers
open sample.html                         # the invented numbers
```

Double-clicking the file in Finder does the same. On Linux use `xdg-open`, and on Windows use `start`.

A fresh clone only has `sample.html`, because `index.html` holds real data and is not in Git. If you changed `template.html` or `data.json`, build first and then open or reload the page:

```
uv run build.py && open index.html
```

To jump to one screen, open the page and add its name to the end of the address: `#today`, `#strength`, `#competitions`, `#calendar`, `#workouts`, `#analyzer`, `#health`, `#year`, `#memory` or `#wearables`.

To see it on a phone, run `python3 -m http.server 8000` in this folder and open `http://<your computer's IP address>:8000/index.html` on a phone on the same Wi-Fi. While it runs, anyone on that network can open the files in this folder, your real data included, so only do it at home and stop it with Ctrl+C.

## Continue in Claude Code

Start `claude` in this folder. If `CLAUDE.local.md` exists, Claude Code loads it by itself. It holds the owner's private context (goals, health, competitions, decisions, links) and it imports this README. It is ignored by Git, so a fresh clone does not have it.

If you are an assistant picking this up, read `CLAUDE.local.md` first if it is there, then this file.

## Files

| File | What it is | In Git |
| --- | --- | --- |
| `template.html` | The page: styles, charts and screens. Edit this to change the design | Yes |
| `build.py` | Puts a data file and the photo into the template | Yes |
| `make_sample.py` | Generates `data.sample.json` from a fixed random seed | Yes |
| `data.sample.json` | The invented data | Yes |
| `sample.html` | The built page with the invented data | Yes |
| `photo.jpg` | The background | Yes |
| `refresh.py` | Pulls new numbers from Tarin, rebuilds and opens the page | Yes |
| `cloud_refresh.py` | The same refresh for the private online page, run by a daily Claude cloud task. A copy sits beside that page; after an edit, upload it again and update the checksum in the task | Yes |
| `pyproject.toml`, `uv.lock` | The uv project: Python version, no dependencies | Yes |
| `data.json` | The real data | **No** |
| `data.backup.json` | The real data before the last refresh | **No** |
| `index.html` | The built page with the real data | **No** |
| `CLAUDE.local.md` | The owner's private context | **No** |

`index.html` and `sample.html` are built files. Do not edit them by hand, because the next build overwrites them.

## Build

```
uv run build.py            # data.json -> index.html (real data)
uv run build.py --sample   # data.sample.json -> sample.html (public)
uv run make_sample.py      # rebuild the invented data
```

After a change to `template.html`, run both builds. `python3 build.py` works too; there is nothing to install.

To start with your own numbers, copy `data.sample.json` to `data.json`, set `sample` to `false` and replace the values.

## Privacy rules

- Real numbers, health notes, competitions, routes and names never go in a tracked file. That includes commit messages and this README.
- Before every push, run `git status` and check that `data.json`, `index.html` and `CLAUDE.local.md` are not listed.
- A running route is stored as metres from its own corner, never as coordinates, with 500 m cut from each end.

## Screens

In order: Today, Strength, Competition plan, Plan calendar, Workouts, Workout analyzer, Health, Year in review, Coach's memory, Wearables.

They live in the `SC` object in `template.html`. Each screen is a function that returns a headline (`h`, whose second half gets the accent color), three facts (`f`) and a list of cards (`c`). Each has its own address.

A card is `card({...})`: `w` and `h` are its size in grid columns and rows, `t` the title, `p` the pill, `big` or `n` the large number, `sub` the line under it, `v` a chart, `html` other content and `src` the source line.

The chart helpers are `line`, `bars`, `ring`, `donut`, `route`, `hb` (horizontal bars) and `cloud` (the 3D dots).

## Data format

Everything the page shows comes from one object, `DATA`. Dates are `YYYY-MM-DD`. Rows are arrays, to keep the file small.

| Key | Shape |
| --- | --- |
| `pulled`, `checked` | Date the numbers were pulled, and date the competition pages were checked |
| `days` | `{date: [strength, crossfit, run, walk, other]}` in minutes, one entry per active day of the year |
| `sessions` | Last 14 days: `{d, s, min, km, hr, max, src}`, where `s` is one of the five sports above |
| `runs` | Runs of 4 km or more: `[date, km, seconds, average bpm or null]` |
| `sleep` | Last 90 nights: `[date, asleep, deep, rem, light, awake, bedtime, wake time, source]`, stages in minutes |
| `metrics` | `hrv`, `rhr`, `ready`, `score`, `stress`, `steps`, `vo2`: lists of `[date, value]` for 90 days |
| `body` | `[date, kg, body fat % or null]` |
| `load` | Last 14 days: `[date, load, fitness, fatigue, form]` |
| `run` | One run: `pts` `[second, bpm or null, seconds per km, elevation]` every 30 s, `splits` `[km number, seconds per km, bpm, length in km]`, `route` `[x, y, distance]` in metres, `h1` and `h2` `[bpm, seconds per km]` for each half, `decouple` in %, `zones` minutes in five zones |
| `metcon` | One CrossFit session: `pts` `[second, bpm]`, `zones`, `avg`, `max`, `min` |
| `lifts`, `goals`, `maxHr` | Best lifts and targets, body fat goal, highest recorded heart rate |
| `returnDate`, `pattern` | First planned training day, and training weekdays (0 is Monday) |
| `comps`, `quals`, `deadlines`, `phases` | The competition plan. `dup` marks a deadline already shown as a qualifier date |
| `checklist`, `memory`, `devices` | The daily list, the notes on Coach's memory, and the connected wearables |
| `context`, `sleepNote`, `injury`, `thin`, `text` | Written sentences. Reread them on every refresh, because they go out of date |

Heart rate zones start at 50, 60, 70, 80 and 90% of `maxHr`. Heart rate drift is speed divided by heart rate in the first half against the second half.

## Refresh the numbers from Tarin

The numbers come from Tarin, through its connector. In Claude Code, `/mcp` shows whether it is connected. A connector added on claude.ai also appears in Claude Code when you are signed in with the same account.

For the daily numbers, one command pulls, rebuilds and opens the page. It needs Claude Code, signed in with the Tarin connector:

```
uv run refresh.py
```

It keeps the previous numbers in `data.backup.json`. It does not update the `run` and `metcon` charts in the analyzer, `maxHr`, the day counts in `devices`, or the written sentences. For those, or to do it all by hand:

1. Pull with the Tarin tools: `get_sources`, `get_activities`, `get_sleep`, `get_daily_metrics`, `get_training_state` and `get_strength`, and `get_activity_stream` for a new run or CrossFit session. Ask for long periods in several windows and check the first date that comes back, because long answers are cut short without much warning.
2. Update `data.json` and keep the shapes above:
   - Sports: "traditional strength training" is strength, "cross training" is CrossFit, "running" is run, "walking" and "hiking" are walk, and the rest is other.
   - Sleep: one night per date, the longest one, without naps, in the local time it was slept.
   - HRV: use only `hrv_rmssd_ms`. The SDNN value is a different measure and must not be mixed in.
   - Body: add new weigh-ins to the old ones, do not replace the list.
3. Set `pulled` to today, and reread the written sentences.
4. Run `uv run build.py`, open `index.html` and look at all ten screens.

## Rules for changes

- Real data only. Never fill a gap with an invented number. If there is no data, leave the card out or say what is missing.
- Every card names its source. If Garmin data is ever shown, put Tarin's Garmin attribution beside it.
- No emojis, clip art or filler text. Write in plain sentences.
- One color per metric, set at the top of the CSS. The accent is `--accent`.
- Keep motion off for people who ask for reduced motion, and keep a hover readout on every chart.
- Check a desktop size (1440 x 900) and a phone size (390 x 844) after each change.

## Known limits

- There is no body map or one-rep-max trend, because no sets or weights are logged anywhere yet.
- Checklist ticks are saved in the browser they were made in, and reset each day.
- The headline "Training restarts" and some sentences are about one moment in time. Update `returnDate` and the text fields when they stop being true.
- `Year in review` shows the calendar year of the `pulled` date, so the first refresh of a new year starts it again.

## Photo

[Black barbell on tile flooring](https://unsplash.com/photos/black-barbell-on-tile-flooring-Yuv-iwByVRQ) by Victor Freitas, under the [Unsplash License](https://unsplash.com/license).
