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
| `--fps 60` | Smoother movement, twice as long to make. Default: 30 |
| `--small` | Also saves a copy under 25 MB, for messengers |
| `--background` | Comes back at once and makes the film in the background. `uv run film.py status` says how far it is |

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

About a minute for each minute of film on an Apple silicon Mac, plus [the first run](#what-the-first-run-downloads). Computers without a graphics chip need several times longer.

Up to four browsers draw at the same time: one for every three processor cores and every 1.5 GB of free memory, but at least one. Everything else on the computer goes first. To choose yourself, set `FILM_WORKERS`, for example to `1`.

The film is drawn in pieces of four seconds. When it is cut off, run the same command again: finished pieces are kept, and the film is the same as one drawn in one go. About 2 GB of free disk space is needed while it works.

The film is saved in high quality, about 180 MB for 50 seconds, because every pencil line is kept. YouTube and photo apps take that as it is. For a messenger, add `--small`, or ask Claude for a small copy.

## What the first run downloads

Only once. After that the film is made without the internet.

| | Mac (Apple silicon) | Linux (x86) | Windows |
|---|---|---|---|
| Downloaded | 220 MB | 320 MB | 270 MB |
| On the disk | 580 MB | 840 MB | 700 MB |

Most of it is the drawing browser (220 to 340 MB on the disk), Playwright, which steers it (120 to 170 MB), ffmpeg, which writes the video (50 to 170 MB), and Python (65 to 100 MB). The Mac was measured with an empty home folder. Linux and Windows are the sizes of the files, added up.

A folder viewer or `du` can show about 250 MB more on a Mac: uv keeps the packages in its cache and in the film's environment, but the files share their place on the disk.
