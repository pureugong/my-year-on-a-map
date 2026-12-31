"""Does this computer make the same film? Compares three things with what is saved in examples/:

1. the fingerprint of every data and drawing file
2. the content file made from the rabbit's year, letter by letter
3. seventeen pictures of the film and the guide, allowing only the tiny difference between graphics cards

--save stores a new reference. Do that only after changing the film on purpose, and look at the pictures first."""

import argparse
import contextlib
import glob
import hashlib
import io
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageStat

import common
import render

FILES = "film/*.* film/js/* film/data/* film/lib/* film/maps/*.js film/sprites/* film/howto/* film/outro/* film/sound/*.mp3 tools/timeline.py tools/draft.py tools/words.py"
PICTURES = [  # name, page, wide, seconds
    ("phone", "film", False, [1.5, 6, 14, 21, 25, 29, 37, 43, 51.5]),
    ("pc", "film", True, [1.5, 14, 43, 51.5]),
    ("guide-phone", "howto", False, [8.15, 18.35, 36]),
    ("guide-pc", "howto", True, [36]),
]
ALLOWED = 6  # average difference, 0 to 255


def make_sample(folder="out"):
    """The rabbit's record -> trips -> content. No personal files and no internet. Returns the paths of the last two."""
    record, found, content = (f"{folder}/sample-{n}" for n in ("record.json", "found.json", "film.js"))
    env = {**os.environ, "BASE_ONLY": "1"}
    for cmd in (
        ["examples/make_timeline.py", record],
        ["tools/timeline.py", record, "--out", found],
        ["tools/draft.py", "--found", found, "--choices", "examples/choices.json", "--out", content, "--force"],
    ):
        subprocess.run([sys.executable, *cmd], check=True, stdout=subprocess.DEVNULL, env=env)
    return found, content


def compare(save=False):
    os.makedirs("out", exist_ok=True)
    os.makedirs("examples/golden", exist_ok=True)
    different = []

    files = sorted(f.replace("\\", "/") for p in FILES.split() for f in glob.glob(p) if not f.endswith("city-areas.js"))
    now = {}
    for path in files:
        with open(path, "rb") as f:
            now[path] = hashlib.sha256(f.read()).hexdigest()
    if save:
        with open("examples/assets.sha256", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(f"{h}  {path}\n" for path, h in now.items())
    with open("examples/assets.sha256", encoding="utf-8") as f:
        want = {path: h for h, path in (line.rstrip("\n").split("  ") for line in f)}
    different += [f"{'missing' if path not in now else 'changed'}: {path}" for path in want if now.get(path) != want[path]]
    different += [f"new file: {path}" for path in now if path not in want]
    print(f"  files         {len(want)} compared")

    _, content = make_sample()
    with open(content, encoding="utf-8") as f:
        new = f.read()
    if save:
        with open("examples/film.js", "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
    with open("examples/film.js", encoding="utf-8") as f:
        if new != f.read():
            different.append("the same record gave a different content file (examples/film.js)")
    print("  content       compared letter by letter")

    for name, page, wide, times in PICTURES:
        size = (480, 270) if wide else (270, 480)
        with render.open_page(content, page, wide) as (tab, errors):
            for i, t in enumerate(times):
                picture = Image.open(io.BytesIO(render.grab(tab, t))).convert("RGB").resize(size, Image.LANCZOS)
                golden = f"examples/golden/{name}-{i}.jpg"
                if save:
                    picture.save(golden, quality=92)
                with contextlib.closing(Image.open(golden)) as g:
                    d = sum(ImageStat.Stat(ImageChops.difference(picture, g.convert("RGB"))).mean) / 3
                print(f"  {name:<12}{t:>6} s  difference {d:.2f} (up to {ALLOWED})")
                if d > ALLOWED:
                    different.append(f"the {name} picture at {t} s looks different ({d:.1f})")
            render.stop_on(errors)
    print("\n".join(["", "Different:", *different]) if different else "\nAll the same")
    return len(different)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    os.chdir(common.ROOT)
    raise SystemExit(bool(compare(a.save)))
