# 304. Same result everywhere

The same Timeline file gives the same film, on any computer and on any day. Nothing is random, nothing depends on today's date, and no AI draws anything.

```bash
uv run film.py same
```

makes the rabbit's content from scratch and compares three things with the reference in `examples/`:

| What | How |
|---|---|
| Fonts, maps, code, sound | Fingerprint (SHA-256) of every file |
| The content file | Letter by letter |
| 17 scenes of the film and the guide, phone and PC | Average difference of the pixels, up to 6 of 255. Graphics chips round differently |

The sketch under the pencil look is always drawn by the processor, because a graphics chip draws small shapes a little differently from one time to the next. So on one computer the film is the same file, whether it was drawn in one go or cut off and continued, and with any number of browsers. Between computers the graphics chip still rounds a little differently.

Python, the packages and the drawing browser are pinned in [film.py](../../film.py) and [film.py.lock](../../film.py.lock).

That the rules also hold for lives unlike the rabbit's is a separate check: [odd years](../400-contributing/401-contributing.md#years-unlike-the-sample).

The district maps are part of the project, so they are the same for everybody. Two things can still change a film of your own: a map you added yourself with `city`, and Google writing the Timeline file differently one day.

Checked so far on macOS with Apple silicon, with the graphics chip and with software drawing. Windows and Linux have not been checked yet.
