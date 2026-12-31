# 202. Make your film

## With Claude

1. Get the **Claude desktop app** and sign in. The Code tab needs a paid plan
2. Put your [Timeline file](201-export-your-timeline.md) into the Downloads folder. Do not attach it to the chat
3. Paste this into the **Code** tab of Claude, in any folder:

```text
Make my year film with https://github.com/pureugong/my-year-on-a-map. My Timeline file is in my Downloads folder.
```

You do not download anything yourself. The first time, Claude asks whether it may get this project, install one small tool (uv) and look into the Downloads folder. Say yes. Then it shows you the trips it found and a picture with all scenes, and asks once whether everything is right. Then it makes the film. Things you can say:

- "Leave out the trip in May"
- "Do not show where I live"
- "Call me Rabbit in the title"
- "Make it wide, for my computer"
- "Make the text Korean"

## Without Claude

Get the project with `git clone https://github.com/pureugong/my-year-on-a-map`. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), copy your [Timeline file](201-export-your-timeline.md) into its `my` folder, open a terminal in the project folder and run:

```bash
uv run film.py sample
```

```bash
uv run film.py preview
```

```bash
uv run film.py make
```

`sample` makes the rabbit's film and needs no file. `preview` prints your trips and saves `out/scenes.jpg`. `make` makes the film in `out/`.

| Add | What it does |
|---|---|
| `phone`, `pc`, `both` | Tall 1080x1920 (default), wide 1920x1080, or both |
| `--year 2026` | A certain year. Default: the latest well recorded one |
| `--guide` | Adds the 35 second "make your own" ending |
| `--fps 30` | Twice as fast to make |
| `--small` | Also saves a copy under 25 MB, for messengers |

## Maps of cities

The districts of these cities come with the project and are coloured in where you stayed:

- **Korea**: Seoul with Incheon and Gyeonggi, Busan, Daegu, Gwangju, Daejeon, Ulsan
- **Japan**: Tokyo, Osaka, Kyoto, Kobe, Nagoya, Yokohama with Kawasaki, Fukuoka, Sapporo, Hiroshima, Sendai
- **Asia**: Taipei with New Taipei, Hong Kong, Singapore, Bangkok
- **Europe**: London, Paris, Berlin, Munich, Rome, Barcelona, Madrid, Lisbon, Amsterdam, Istanbul

Every other city is shown with its name, the towns around it and your route. Nothing is downloaded for it.

You can add the districts of one more city yourself, with its latitude and longitude:

```bash
uv run film.py city 41.15,-8.6
```

That asks a free OpenStreetMap server run by [private.coffee](https://overpass.private.coffee/). It is often busy, and meant for a few questions, not for many. The film then needs the line "Map data © OpenStreetMap contributors" where you post it. `make` prints the line that belongs to your film.

## How long it takes

About a minute for each minute of film on an Apple silicon Mac, plus the first run: it downloads Python, a drawing browser and a few packages, about 830 MB once unpacked. Computers without a graphics chip need several times longer.

The film is drawn in up to four pieces at the same time, fewer on a computer with fewer cores, and everything else on the computer goes first. To choose yourself, set `FILM_WORKERS`, for example to `1`. About 2 GB of free disk space is needed while it works.

The film is saved in high quality, about 180 MB for 50 seconds, because every pencil line is kept. YouTube and photo apps take that as it is. For a messenger, add `--small`, or ask Claude for a small copy.
