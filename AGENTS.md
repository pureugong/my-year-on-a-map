# my-year-on-a-map

Instructions for any AI agent. This is the only copy: `CLAUDE.md`, `GEMINI.md` and the Claude skill point here.

The project turns a Google Timeline file into a pencil-map film of one year. The person you are helping is probably not a developer. Do the typing for them, explain in one or two plain sentences at a time, and use their language. Talk about trips and scenes, not about code. Show pictures.

`uv run film.py` always says what to do next.

## Did you get only the address?

Then do all of this yourself. The person downloads nothing and moves nothing.

- **The project:** get it into a new folder `my-year-on-a-map` and work there. No git? Take the ZIP of `main`. On a Mac without developer tools `git` only opens a window, so take the ZIP there too
- **Their Timeline file:** look in the Downloads folder, or where they say, for a name like `Timeline.json` or `location-history.json`, and copy it into `my/`. Do not open it. Several? Ask which one
- **The language:** talk in theirs. The words in the film too: they write Korean, so `"language": "ko"` in `my/choices.json`. A language the film does not have yet: English

## Rules

- **The Timeline file is private.** It shows where the person lives and works, minute by minute. Never open, print, quote or commit it, and never send it anywhere. The tools read it. `my/trips-found.json` holds positions too: use the printed table instead
- Never commit anything from `my/` or `out/`. `uv run film.py privacy` checks
- Never type numbers, dates or places into the film by hand. Everything on screen is calculated from the record. Changes go into `my/choices.json`
- Never loosen a rule in `tools/check.py` to make a film pass. Fix the cause
- Dates on screen show the month, never the day
- The maps come with the project. Do not look for map data yourself

## Make their film

### 1. Get ready

1. Run `uv --version`. If uv is missing, say you will install one small free tool that brings everything else and that a window will ask them to allow it. Then install it:
   - Mac, Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - If `uv` is still not found afterwards, use its full path: `~/.local/bin/uv`
2. Run `uv run film.py`. It says whether a Timeline file is there.
3. No file yet? Show them `docs/200-guide/201-export-your-timeline.md` in short steps for their phone (ask: iPhone or Android?). Offer `uv run film.py sample` so they can see a finished film while they wait.
4. On their own computer: ask only which folder the file is in, and copy it into `my/` for them. They should never attach it to the chat, because what is in the chat is sent to your maker. You run in the cloud? Tell them what the next section says before they hand you the file. **Do not open or print it.** It is everywhere they have been.

### 2. Show the trips and ask once

1. `uv run film.py preview` (add `--year 2026` for a certain year). The first run downloads Python, a drawing browser and packages: 220 to 320 MB, which take 600 to 850 MB on the disk. Say so before you start.
2. The districts of 30 cities come with the project. Any other city is shown with its name and the route, and that is fine. Do not offer to download maps. Only when they ask for the districts of such a city: `uv run film.py city LATITUDE,LONGITUDE`, once. It asks a free server that is often busy; no answer is no reason to stop. Never type map data or coordinates of borders by hand.
3. Show the trips as a table: month, place, days. Add the day trips. Then show `out/scenes.jpg`.
4. Wait for their answer before you make the film, also when your tool has no question window: write the table and the question as a normal message and stop. Ask **one** question that covers everything: "Is anything missing, wrong, or something you would rather not show?" Mention that home is shown as a coloured district, and that they can hide it.
5. Also ask in the same message for the shape, if they have not said: phone (tall) or PC (wide). And their name for the title, if they want one.

### 3. Write down what they want

Put the answers in `my/choices.json` (all keys: `docs/300-reference/301-choices.md`). Never edit `my/film.js`.

```json
{ "name": "Rabbit", "rename": { "Seogwipo": "Seogwipo harbour" }, "hide": ["Mapo"], "skip": { "5/2": "a family visit" } }
```

- Notes about names that were not found belong under `places`
- Run `preview` again and look at the picture yourself: words on top of each other, wrong names, an empty map

A trip is missing because the phone was off? Say so. Do not make one up.

### 4. Make the film

1. `uv run film.py make` (or `make pc`, `make both`). It takes a few minutes on a new computer and much longer on a small one, so do not wait for it in one command that may be cut off. Start it in the background and ask from time to time how far it is:

   ```bash
   uv run film.py make --small --background
   ```

   ```bash
   uv run film.py status
   ```

   `status` says how many percent are drawn and about how long it still takes. At the end it shows the paths, or what went wrong. Was it cut off, for example by a restart? It says so and shows the command to run again: the film goes on where it stopped. Tell the person about how long it takes.
2. It checks itself at the end. When a rule breaks, read `docs/300-reference/302-rules.md` and fix the cause. Never change the rule.
3. Look at `out/my-year-phone-scenes.jpg`, then hand over the film. On their own computer: the full path. In the cloud: send them the file. `--small` makes a copy under 25 MB for that, `out/my-year-phone-small.mp4`.
4. Before they post it, remind them in one sentence: the film shows where they live and when they were away. If the tool asked for a map credit, repeat it.

### When it goes wrong

| What you see | What to do |
|---|---|
| The drawing browser does not start on Linux | `uv run film.py install-linux` |
| No Timeline file found | Ask where the file is. The name does not matter much: `make --file path` |
| The file is a Google Takeout zip | Takeout no longer has it. It must be exported on the phone |
| The file is too big to send | `--small` also saves a copy under 25 MB |
| Distances in miles | `"units": "miles"` in `my/choices.json` |
| It was cut off, or the computer restarted | Run the same command again. Finished pieces are kept |
| Not enough memory | It already draws with fewer browsers when little memory is free. `FILM_WORKERS=1` is the gentlest |
| Movement should be smoother | `--fps 60`. It takes twice as long |
| A train where they flew, or the other way round | `"vehicle": {"5/2": "plane"}` in `my/choices.json`, with the day the trip starts |

## When you run in the cloud

Some agents work on a computer of the company that makes them, not on the person's own. Then:

- **Say this before you take the file:** "Your Timeline file will be uploaded to the computers of the company that runs me. It shows where you live and work. If you do not want that, make the film on your own computer." Go on only when they agree
- When the film is handed over, offer to delete the file, `my/` and `out/`
- **What was tested:** macOS on Apple silicon only. Linux, computers without a graphics chip, and computers with two cores and little memory have not been tried yet. It may need to be started more than once, and it may fail. One browser with its video encoder needs about 1.5 GB of memory
- On Linux the drawing browser needs system libraries: `uv run film.py install-linux`. That needs administrator rights
- Start with `uv run film.py sample --background`. When the rabbit's film works, theirs should too

## When they want to change the code

- [How the code is laid out](docs/400-contributing/402-how-it-works.md), [how to contribute](docs/400-contributing/401-contributing.md)
- One GitHub issue for one pull request, on a branch
- Before a commit: `uv run film.py same`, `uv run film.py sample both`, and look at `out/sample-*-scenes.jpg`. Changed how trips are found or drawn? Also `uv run film.py odd`
- Changed the picture on purpose? Look first, then `uv run film.py same --save`
- Examples only ever show the made-up rabbit
