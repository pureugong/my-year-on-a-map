# 202. Make your film

## With Claude

1. Get the **Claude desktop app** and sign in. The Code tab needs a paid plan
2. On this page's repository choose **Code**, then **Download ZIP**, and unpack it
3. In Claude open the **Code** tab, choose **Open folder** and pick the unpacked folder
4. Copy your [Timeline file](201-export-your-timeline.md) into the `my` folder, not into the chat
5. Write: **Make my year film**

The first time, Claude asks whether it may install one small tool (uv) and run it. Say yes: it brings everything else. Then it shows you the trips it found and a picture with all scenes, and asks once whether everything is right. Then it makes the film. Things you can say:

- "Leave out the trip in May"
- "Do not show where I live"
- "Call me Rabbit in the title"
- "Make it wide, for my computer"
- "Make the text Korean"

## Without Claude

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), copy your [Timeline file](201-export-your-timeline.md) into the `my` folder, open a terminal in this folder and run:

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

About a minute for each minute of film on an Apple silicon Mac, plus the first run: it downloads Python, a drawing browser and a few packages, about 830 MB once unpacked. Computers without a graphics chip need several times longer.

Up to four browsers draw at the same time: one for every three processor cores and every 1.5 GB of free memory, but at least one. Everything else on the computer goes first. To choose yourself, set `FILM_WORKERS`, for example to `1`.

The film is drawn in pieces of four seconds. When it is cut off, run the same command again: finished pieces are kept, and the film is the same as one drawn in one go. About 2 GB of free disk space is needed while it works.

The film is saved in high quality, about 180 MB for 50 seconds, because every pencil line is kept. YouTube and photo apps take that as it is. For a messenger, add `--small`, or ask Claude for a small copy.
