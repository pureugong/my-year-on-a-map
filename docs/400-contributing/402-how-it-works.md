# 402. How it works

```mermaid
flowchart LR
  A[Timeline file] -->|timeline.py| B[trips-found.json]
  B -->|draft.py| C[film.js]
  D[choices.json] --> C
  C -->|film.html in a browser| E[pictures]
  E -->|render.py, ffmpeg| F[silent film]
  F -->|mix.py| G[film]
  B --> H{check.py}
  C --> H
  G --> H
```

[film.py](../../film.py) is the only command. It calls the tools:

| Tool | What it does |
|---|---|
| `timeline.py` | Reads both kinds of Timeline file. Finds home, trips, unusually far days, cities, minutes in each district, distance |
| `draft.py` | Turns that into scenes: names, cameras, routes, seconds |
| `words.py` | Sentences in the film's language |
| `render.py` | Opens the page without a window, asks for one picture after another, in up to four windows, fewer on a small computer |
| `computer.py` | How much memory and how many cores are free, so how many browsers may draw |
| `progress.py` | One film at a time, in the background too, and how far it is |
| `mix.py` | Fits the music to the length, repeating it for a long film, and sets the loudness |
| `check.py` | [The rules](../300-reference/302-rules.md) |
| `same.py` | [Same result everywhere](../300-reference/304-same-result.md) |
| `areas.py`, `build_cities.py` | The district maps that come with the project. Only needed to refresh them |
| `city.py` | One more city, on request |
| `build_places.py` | Builds the list of place names from GeoNames and OurAirports. Only needed to refresh it |
| `privacy_check.py` | Looks for personal things before a commit |

The page is plain JavaScript without a build step, loaded in this order:

| File in `film/js` | What it does |
|---|---|
| `pencil.js` | The pencil look, on the graphics chip |
| `paper.js` | Paper, colours, sizes |
| `plan.js` | Turns the content into scenes with start and end times |
| `camera.js` | Where the camera is at any moment |
| `ink.js` | Lines and words with a hand-drawn wobble |
| `logo.js` | The small logo at the very end, when there is one |
| `draw.js` | `draw(t)` draws the whole picture for second `t` |
| `cues.js` | When a sound would play |
| `guide-pen.js`, `guide-screens.js`, `guide.js` | The "make your own" ending on its own page, [howto.html](../../film/howto.html) |

Every picture depends only on `t`. That is why the film can be drawn in pieces at the same time.

To see single pictures while you work:

```bash
uv run film.py still both 2 8 25 49 --film examples/film.js
```
