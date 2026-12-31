<p align="center">
  <a href="docs/media/sample.mp4"><img src="docs/media/sample.webp" width="800" alt="A made-up rabbit's year of travel, drawn in pencil on a map. Click to watch with music"></a>
</p>

<h1 align="center">My Year on a Map</h1>

<p align="center">Turn your Google Timeline into a pencil-map film of your year.<br>No coding, no editing. Made on your own computer, your location file stays there.</p>

<p align="center">
  <img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-8d9a63">
  <img alt="Made with Claude Code" src="https://img.shields.io/badge/made%20with-Claude%20Code-b63d2a">
  <img alt="Tested on macOS" src="https://img.shields.io/badge/tested%20on-macOS-26241f">
  <img alt="AI pictures: none" src="https://img.shields.io/badge/AI%20pictures-none-d9a441">
</p>

Click the picture to watch it with music, or see [a real year on YouTube](https://www.youtube.com/watch?v=5rgloAimpcQ). The year above belongs to a rabbit who does not exist. Its films in full quality, tall and wide, are under [Releases](../../releases).

## Make yours

You need a computer, the phone with your Google Timeline, and the [Claude desktop app](https://claude.com/download) with a paid plan. Codex and other agents on your computer take the same sentence.

1. **Bring your Timeline file to the computer.** Five taps on your phone, then AirDrop or a cable: [how it works on iPhone and Android](docs/200-guide/201-export-your-timeline.md). Leave it in the Downloads folder
2. **Say one sentence.** In the **Code** tab of Claude, choose any folder, for example a new empty one, and paste this:

```text
Make my year film with https://github.com/pureugong/my-year-on-a-map. My Timeline file is in my Downloads folder.
```

That is all. Claude gets this project and the tools by itself. Do not drop the file into the chat: what is in the chat goes to the company behind it.

Claude shows you a table of the trips it found and asks once whether everything is right. A few minutes later the film is in the `out` folder. "Leave out the trip in May" or "do not show where I live" works too.

<details>
<summary>Rather get the folder yourself?</summary>

The green **Code** button above, then **Download ZIP**. Unpack it, copy your Timeline file into its `my` folder, open the folder in Claude and write: Make my year film.

</details>

**Are you the agent?** Your instructions are in [AGENTS.md](AGENTS.md). Read them first.

<p align="center">
  <img src="docs/media/scenes.jpg" width="860" alt="Scenes from the rabbit's film on a phone: the globe, home in Seoul, Jeju, New York, Osaka, day trips, and the total distance">
</p>

## Just looking?

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, this makes the rabbit's film from start to finish. No file of yours is needed.

```bash
uv run film.py sample
```

## Good to know

| | |
|---|---|
| **Private** | On your own computer, the program reads the file there and sends it nowhere. Claude sees the list of trips and the pictures of the scenes, not the file. [More](docs/100-overview/102-privacy.md) |
| **True** | Every line and number is calculated from your record, and the finished film is checked against it. [The rules](docs/300-reference/302-rules.md) |
| **Always the same** | The same file makes the same film on any computer. [How](docs/300-reference/304-same-result.md) |
| **Two shapes** | Tall for phones, wide for PC |
| **Two languages** | English and Korean. [Add yours](docs/300-reference/301-choices.md#another-language) |

Districts are coloured in for [30 cities](docs/200-guide/202-make-your-film.md#maps-of-cities), from Seoul and Osaka to Paris and London. Other cities appear with their name and your route. The first run [downloads the tools](docs/200-guide/202-make-your-film.md#what-the-first-run-downloads), 220 to 320 MB, which take 600 to 850 MB on the disk. After that it works without the internet.

### With another agent

Any AI agent that can run commands can make the film. Give it the same sentence.

**Does the agent run in the cloud, like Muse and others? Then your Timeline file is uploaded to that company's computers.** The file shows where you live, where you work and when you are away. If you would not send that company your diary, use an agent on your own computer, or make the film [without one](docs/200-guide/202-make-your-film.md#without-claude).

### Known limits

- Tested on a Mac with Apple silicon only. Windows, Linux, cloud agents and small computers have not been tried yet, and neither has a file from a real Android phone
- Names lose their accents: Sao Paulo

## More

- [All documentation](docs/README.md)
- [Contributing](docs/400-contributing/401-contributing.md)
- The code is under the [MIT licence](LICENSE). Maps, names, font and music keep [their own terms](NOTICE.md). Map data of Osaka, Kyoto and other cities © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
