# 203. When something goes wrong

| What you see | What to do |
|---|---|
| `uv: command not found` | Close the terminal and open it again, or use `~/.local/bin/uv` |
| "The download failed" | Check the internet connection and run the same command again |
| The drawing browser does not start on Linux | `uv run film.py install-linux` |
| "No Timeline file" | Put the file in `my/`, or name it: `uv run film.py make --file path/to/file.json` |
| "There is a packed file in the my folder" | Unpack the zip first. A Google Takeout zip no longer has your Timeline: [export it on the phone](201-export-your-timeline.md) |
| "that is not a Timeline export from a phone" | Another file is in `my/`. The right one comes [from the phone](201-export-your-timeline.md) |
| "cannot be read" | The file was only half copied. Copy it from the phone again |
| "There is too little recorded" | That year has only a few days in it. Try another with `--year` |
| "no trips in ..." | You get a short film about home. Another year: `--year` |
| "The free map service does not answer" | Only the extra map of that one city is missing. The film works without it. Try the same command another day: it goes on where it stopped |
| It was cut off, or "The drawing stopped" | Run the same command again. It goes on where it stopped |
| "A film is being made in this folder already" | `uv run film.py status` says how far it is |
| The computer is slow while it draws | Set `FILM_WORKERS` to `1` |
| The wrong year | `--year 2025` |
| A trip is missing | The phone was off or Timeline was paused. The film only shows what was recorded |
| A trip that was none | `"skip": {"5/2": "reason"}` in [choices](../300-reference/301-choices.md) |
| A train where you took a plane, or the other way round | `"vehicle": {"5/2": "plane"}` in [choices](../300-reference/301-choices.md) |
| A wrong or missing name | `rename` or `places` in [choices](../300-reference/301-choices.md) |
| A city without districts | It is not one of the [cities that come with the project](202-make-your-film.md#maps-of-cities). You can add it there |
| "A rule is broken" | [What each rule means](../300-reference/302-rules.md) |

Still stuck? Open an issue. Never attach your Timeline file or anything from `my/`.
