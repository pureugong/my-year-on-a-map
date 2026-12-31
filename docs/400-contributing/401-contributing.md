# 401. Contributing

## The way work happens

1. **An issue first.** Title starts with `[Bug]`, `[Story]` or `[Task]`, with the matching label. One issue is one thing that can be finished and checked
2. **A branch and one pull request for each issue.** Write `Closes #N`
3. **Evidence in the pull request.** The commands you ran and what they printed. For a change on screen, pictures of the rabbit in both shapes. Say what you did not check
4. A maintainer merges

There are no automatic checks on GitHub. Run them on your computer:

```bash
uv run film.py same
```

```bash
uv run film.py sample both
```

```bash
uv run film.py privacy
```

```bash
uvx ruff@0.17.8 check . && uvx ruff@0.17.8 format --check .
```

```bash
npx prettier@3.6.2 --check film/js film/*.html
```

## Years unlike the sample

Changed how trips are found or drawn? This makes the film for seventeen made-up years: a home in London, Sydney, Fiji or Honolulu, no trips at all, 24 trips, months without a record, flights the phone took for train rides, a file in the Android shape, a change of planes.

```bash
uv run film.py odd
```

It takes a few minutes. Name some to run only those: `uv run film.py odd fiji gap`. The years are written by [odd_years.py](../../examples/odd_years.py). When a real file goes wrong, add a made-up year that goes wrong in the same way.

## Rules for changes

- **Only the rabbit.** No real trips, homes or dates in code, examples, issues or pictures
- **Calculated, not typed.** Randomness, today's date and AI pictures do not belong in the film
- **Words on screen live in [words.json](../../film/words.json).** Plain sentences, no jargon
- **Do not loosen a check** to make something pass
- **City maps** only from sources that allow passing them on, each with its line in [NOTICE](../../NOTICE.md). OpenStreetMap data stays in `film/maps/cities.js`, under its own licence. `tools/build_cities.py` makes the file. New York is left out on purpose
- **Everything in the repository may be passed on.** Before adding a map, font or sound, check its licence and add a line to [NOTICE](../../NOTICE.md). Sounds: CC0 only
- Changed the picture on purpose? Look at it, then store the new reference with `uv run film.py same --save` in the same pull request
- Docs have numbers: 100 overview, 200 guide, 300 reference, 400 contributing
