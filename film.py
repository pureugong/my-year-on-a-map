# /// script
# requires-python = "==3.12.*"
# dependencies = [
#   "imageio-ffmpeg==0.8.2",
#   "pillow==13.0.0",
#   "playwright==1.66.1",
#   "shapely==2.2.0",
#   "truststore==0.10.4",
# ]
# ///
"""Turn your Google Timeline into a pencil-map film of your year.

uv run film.py                  what to do next
uv run film.py sample           try it with a made-up rabbit's year (no personal file needed)
uv run film.py trips            list the trips found in the file in my/
uv run film.py preview          calculate the film and save its scenes as one picture
uv run film.py make             make the film
uv run film.py status           how far is it? (after make --background)

Add  phone (default), pc or both  to sample, preview and make.
Everything runs on this computer, and the program sends the Timeline file nowhere."""

import argparse
import os
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
os.environ["PYTHONUTF8"] = "1"  # Windows would otherwise write text in the local code page
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import common  # noqa: E402
import mix  # noqa: E402
import progress  # noqa: E402
import render  # noqa: E402
import same  # noqa: E402

FOUND, CONTENT = "my/trips-found.json", "my/film.js"
SHAPES = {"phone": [False], "pc": [True], "both": [False, True]}
HOOK = "#!/bin/sh\n# stops personal files from being committed\nexec uv run film.py privacy --staged\n"


def tool(name, *args, quiet=False):
    """Run one of the scripts in tools/ and stop when it fails."""
    code = subprocess.run([sys.executable, f"tools/{name}.py", *args], stdout=subprocess.DEVNULL if quiet else None).returncode
    if code:
        raise SystemExit(code)


def setup():
    """Everything the first run needs: the folders, a drawing browser of its own, and the privacy check before commits."""
    for folder in ("my", "out"):
        os.makedirs(folder, exist_ok=True)
    from playwright.sync_api import Error, sync_playwright

    try:
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
    except Error as e:
        if "Executable doesn't exist" not in str(e):
            hint = "\nOn Linux, run: uv run film.py install-linux" if sys.platform == "linux" else ""
            raise SystemExit(f"The drawing browser does not start: {e}{hint}") from None
        print("First run: getting the drawing browser (110 to 150 MB, only once). Your own browser is not touched.")
        cmd = [sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"]
        if subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode:
            raise SystemExit("The download failed. Check the internet connection and run the same command again.") from None
    hook = ".git/hooks/pre-commit"
    if os.path.isdir(".git") and not os.path.exists(hook):
        os.makedirs(".git/hooks", exist_ok=True)
        with open(hook, "w", encoding="utf-8", newline="\n") as f:
            f.write(HOOK)
        os.chmod(hook, 0o755)


def check(shapes, content=CONTENT, found=FOUND, videos=()):
    """Check phone and PC, at the same time only on a strong computer. Returns how many failed."""

    def one(i):
        cmd = [sys.executable, "tools/check.py", "--film", content, "--found", found] + ["--wide"] * shapes[i]
        if videos:
            cmd += [videos[i], "--out", videos[i].replace(".mp4", "-scenes.jpg")]
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    with ThreadPoolExecutor(2 if render.workers() > 3 else 1) as pool:
        jobs = list(pool.map(one, range(len(shapes))))
    print("\n".join(job.stdout.decode("utf-8", "replace") for job in jobs))
    return sum(bool(job.returncode) for job in jobs)


def find_trips(a, quiet=False):
    tool("timeline", *([a.file] if a.file else []), *(["--year", str(a.year)] if a.year else []), quiet=quiet)


def preview(a):
    """Record -> trips -> content -> checked scenes. Stops when a rule is broken."""
    setup()
    find_trips(a)
    tool("draft")
    print()
    if check(SHAPES[a.shape]):
        raise SystemExit("A rule is broken, see above. What each one means: docs/300-reference/302-rules.md")


def draw(content, found, name, a):
    """Draw, add sound, check. One film for each shape."""
    films, done, silents = [], [], []
    for wide in SHAPES[a.shape]:
        out = f"out/{name}-{'pc' if wide else 'phone'}.mp4"
        parts = [("film", out)] + ([("howto", out.replace(".mp4", "-guide.mp4"))] if a.guide else [])
        for page, path in parts:
            silent = path.replace(".mp4", "-silent.mp4")
            silents.append(silent)
            progress.note(step=f"drawing {path}", percent=0, left=None)
            render.film(content, silent, wide, page, a.fps)
            progress.note(step=f"adding the sound to {path}", percent=100, left=None)
            if mix.mix(silent, content, path, wide, page):
                os.remove(silent)
            else:
                os.replace(silent, path)
        films.append(out)
        if a.guide:
            listing, whole = "out/join.txt", out.replace(".mp4", "-with-guide.mp4")
            with open(listing, "w", encoding="utf-8") as f:
                f.writelines(f"file '{os.path.basename(path)}'\n" for _, path in parts)
            render.join(listing, whole)
            os.remove(listing)
            out = whole
        done.append(out)
    progress.note(step="checking the film")
    if check(SHAPES[a.shape], content, found, films):
        raise SystemExit("The film breaks a rule, see above. What each one means: docs/300-reference/302-rules.md")
    for silent in silents:
        render.tidy(silent)
    return done


def finish(done, started, a):
    if a.small:
        print("Making a small copy")
        progress.note(step="making a small copy")
        done = done + [render.small(path) for path in done]
    progress.note(films=[os.path.abspath(path) for path in done])
    print(f"Done in {(time.time() - started) / 60:.1f} minutes. Your film:")
    for path in done:
        print(f"  {os.path.abspath(path)}  ({os.path.getsize(path) / 1e6:.0f} MB)")


def cmd_sample(a):
    started = time.time()
    setup()
    found, content = same.make_sample()
    os.environ["BASE_ONLY"] = "1"
    finish(draw(content, found, "sample", a), started, a)


def cmd_make(a):
    started = time.time()
    preview(a)
    finish(draw(CONTENT, FOUND, "my-year", a), started, a)
    if credits := common.credits(CONTENT):
        print(f"When you post it, write: {', '.join(credits)}")
        progress.note(credit=", ".join(credits))


def cmd_preview(a):
    preview(a)
    print("Look at the scenes. When they are right: uv run film.py make")


def cmd_status(_):
    progress.status()


def cmd_check(a):
    setup()
    raise SystemExit(bool(check(SHAPES[a.shape])))


def cmd_same(a):
    setup()
    raise SystemExit(bool(same.compare(a.save)))


def cmd_still(a):
    setup()
    for wide in SHAPES[a.shape]:
        print("\n".join(render.still(a.film, a.times, wide, a.page, f"out/still-{'pc' if wide else 'phone'}")))


def cmd_odd(a):
    setup()
    sys.path.insert(0, "examples")
    import odd_years

    raise SystemExit(bool(odd_years.run(a.years, min(3, render.workers()))))


def cmd_next(_):
    print(__doc__)
    file = common.find_timeline()
    if file:
        print(f"Next: a Timeline file is here ({file}). Run: uv run film.py preview")
    else:
        print(f"Next: {common.why_no_timeline()}")
        print("      Or try it first with: uv run film.py sample")


def main():
    if hasattr(os, "nice"):  # drawing takes minutes: let everything else on this computer go first
        os.nice(max(0, 10 - os.nice(0)))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.set_defaults(run=cmd_next)
    sub = ap.add_subparsers(title="commands", metavar="")

    def command(name, run, about, shape=False, record=False, drawing=False):
        p = sub.add_parser(name, help=about, description=about)
        p.set_defaults(run=run)
        if shape:
            p.add_argument("shape", nargs="?", choices=SHAPES, default="phone", help="tall for phones, wide for PC, or both")
        if record:
            p.add_argument("--file", default="", help="the Timeline file, when it is not in my/")
            p.add_argument("--year", type=int, help="default: the latest well recorded year")
        if drawing:
            p.add_argument("--guide", action="store_true", help="add the how-to-make-this ending")
            p.add_argument("--small", action="store_true", help="also save a copy under 25 MB, for messengers")
            p.add_argument("--background", action="store_true", help="come back at once and make it in the background, see status")
            p.add_argument(
                "--fps", type=int, default=render.FPS, help="frames a second (default 30; 60 is smoother and takes twice as long)"
            )
        return p

    command("sample", cmd_sample, "make the rabbit's film", shape=True, drawing=True)
    command("trips", lambda a: (setup(), find_trips(a)), "list the trips found in your file", record=True)
    command("preview", cmd_preview, "calculate the film and save its scenes as one picture", shape=True, record=True)
    command("make", cmd_make, "make your film", shape=True, record=True, drawing=True)
    command("status", cmd_status, "how far is the film?")
    command("check", cmd_check, "check the content against the rules again", shape=True)
    p = command("still", cmd_still, "save single pictures: still phone 2 8 15", shape=True)
    p.add_argument("times", nargs="+", type=float, help="seconds")
    p.add_argument("--film", default=CONTENT)
    p.add_argument("--page", default="film", choices=["film", "howto"])
    p = command("same", cmd_same, "does this computer make the same film as the reference?")
    p.add_argument("--save", action="store_true", help="store a new reference (after changing the film on purpose)")
    p = command("odd", cmd_odd, "check the film with made-up years that are nothing like the sample")
    p.add_argument("years", nargs="*", help="only these years")
    p = command("city", lambda a: tool("city", a.where, *(["--level", str(a.level)] if a.level else [])), "download a district map")
    p.add_argument("where", help="latitude,longitude")
    p.add_argument("--level", type=int, help="another size of district")
    p = command(
        "privacy",
        lambda a: tool("privacy_check", *["--staged"] * a.staged, *["--history"] * a.history),
        "look for personal things in this repository",
    )
    p.add_argument("--staged", action="store_true", help="only what is about to be committed")
    p.add_argument("--history", action="store_true", help="every version ever committed, and the messages")
    linux = [sys.executable, "-m", "playwright", "install-deps", "chromium"]
    command("install-linux", lambda a: sys.exit(subprocess.run(linux).returncode), "Linux only: system libraries for the drawing browser")

    a = ap.parse_args(common.southern(sys.argv[1:]))
    if a.run not in (cmd_sample, cmd_preview, cmd_make):
        a.run(a)
    elif getattr(a, "background", False) and not os.environ.get("FILM_IN_BACKGROUND"):
        os.environ["FILM_IN_BACKGROUND"] = "1"
        progress.in_background(sys.argv[1:])
    else:
        with progress.working(shlex.join(sys.argv[1:])):
            a.run(a)


if __name__ == "__main__":
    main()
