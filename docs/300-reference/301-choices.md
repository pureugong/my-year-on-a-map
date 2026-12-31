# 301. Choices

Everything you want changed goes into `my/choices.json`. All keys are optional. Run `uv run film.py preview` afterwards.

```json
{
  "language": "en",
  "name": "Rabbit",
  "rename": { "Seogwipo": "Seogwipo harbour" },
  "places": { "33.25,126.56": "Grandma's town" },
  "hide": ["Mapo"],
  "skip": { "5/2": "a family visit" }
}
```

| Key | Value | What it does |
|---|---|---|
| `language` | `en` (default), `ko` | Language of the film |
| `name` | text | The title becomes "Rabbit's 2026" |
| `units` | `km` (default), `miles` | Distances on screen |
| `opening` | `fly` (default), `roll`, `draw`, `orbit` | How the film begins |
| `rename` | old name: new name | Another name for a city, district or airport |
| `places` | "latitude,longitude": name | A name for a spot that has none (8 km around it) |
| `hide` | list of names | Districts or places that must not be shown |
| `skip` | "month/day" the trip starts: reason | Leaves out a trip or a day trip. The reason is only for you |
| `vehicle` | "month/day" the trip starts: `plane`, `paperplane`, `train`, `bus`, `taxi`, `ferry` | Another picture for the way there and back. The distance stays the same |
| `outro` | `magic-meal-kits`, or a file such as `my/logo.json` | A small pencil-drawn logo at the very end of the film, and a large one after the `--guide` part. Off by default; the rabbit's film has it on |
| `outroLines` | list of lines | Other lines under the large logo |

A key that does not exist stops the tool, so typing mistakes do not go unnoticed.

## Your own logo

Copy [magic-meal-kits.json](../../film/outro/magic-meal-kits.json) to `my/logo.json`. `logo` is a list of pencil lines, each a list of `[x, y]` points in a square of `size`. `w` is the thickness, `shade` the hatched area, `texts` the name and lines for each language.
The Magic Meal Kits name and logo are trademarks and are not covered by this project's licence.

## Another language

Copy the `en` part of [words.json](../../film/words.json), translate it, and set `language` to its key. The font has Latin letters without accents and Korean. Other scripts need another font.

## What the film is made from

`my/film.js` is written by the tools. This is what is inside:

| Key | Meaning |
|---|---|
| `title`, `sub`, `year`, `language`, `opening` | The first scene |
| `home` | Name, position and camera of home |
| `homeScene` | The home districts: `areas` map (`none` when there is no map), `stops` in order, `at` positions of names without a district, `until` the first trip |
| `ground` | Distance on land and sea so far: `[month, day, km]` |
| `trips[].k`, `n`, `when` | "First trip", "Jeju", "May" |
| `trips[].a`, `b` | First and last day, only used for the order and the train at the bottom |
| `trips[].o`, `r` | The way there and the way back |
| `trips[].air` | Kilometres by air: there, back, and between places of the trip |
| `trips[].via` | Where planes were changed |
| `trips[].v`, `lv`, `lvs` | The vehicle for the flight and in the city |
| `trips[].areas`, `gu`, `labels` | District map, districts in order, their names |
| `trips[].legs`, `way`, `at_way` | A trip through several cities: the camera for each one, the points of the ride, and which of them are districts |
| `trips[].path`, `c` | The route on the ground and the named places |
| `trips[].R`, `mid`, `GR`, `cc` | Zoom and centre: far away, then close |
| `trips[].dur` | Seconds |
