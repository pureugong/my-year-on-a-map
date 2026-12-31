# 102. Privacy

A Timeline file is a list of everywhere you have been, minute by minute. It shows where you live, where you work and when you are away. Treat it like a diary.

## Your own computer or the cloud

| Where the agent runs | What happens to your file |
|---|---|
| On your computer: Claude desktop app with a folder you opened, or no agent at all | It stays on your computer. The rest of this page is about this case |
| In the cloud: Muse and other agents that work on their company's computers, or a chat you attach the file to | **It is uploaded to that company.** Its rules decide how long the file is kept and who may read it. This project cannot change that |

How to choose: would you send that company your diary? If not, use your own computer. If yes, ask the agent to delete the file when the film is done.

## What stays on your computer

Everything in `my/` and `out/`. Git ignores both folders, and a check before every commit looks for location data, email addresses, keys and your own private words.

## What goes over the internet

| When | What is sent | To whom |
|---|---|---|
| Installing uv, once | Nothing about you. The tool is downloaded | Astral (astral.sh), GitHub |
| First run | Nothing about you. Python, its packages and a drawing browser are downloaded | GitHub, PyPI, Microsoft (playwright.dev), Google (storage.googleapis.com) |
| Only when you run `uv run film.py city ...` yourself | The middle of the larger city nearby. Far from any town, the spot you typed | private.coffee, which runs a free OpenStreetMap server |

As with every download, these services see the internet address of your computer. The maps the film needs come with the project, so after the first run it works without the internet.

## What Claude sees

You make the film by talking with Claude, and **everything Claude reads is sent to Anthropic** (with another agent, to its company):

- The printed list of trips: dates, cities, districts and how long you stayed. Your home appears as a position rounded to 5 to 10 km, and as its district
- The pictures of the scenes
- `my/choices.json`, with the names you wrote there

The Timeline file itself is not needed for that, and the project tells Claude not to open it. So leave it in the Downloads folder and **do not drop it into the chat**. Claude copies it into the `my` folder without reading it. If you ask Claude to look into the file, the part it reads is sent too.

To keep even the list of trips on your computer, make the film [without Claude](../200-guide/202-make-your-film.md#without-claude).

## Before you post the film

- It shows the district you live in. Hide it with `hide` in [choices](../300-reference/301-choices.md)
- It shows when you are usually away. Dates are only shown as months, on purpose
- Put your street, workplace or family names in `my/private-words.txt`, one per line. The check stops when one of them is on screen
