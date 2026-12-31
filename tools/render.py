"""Draw the film in a headless browser and hand the frames to ffmpeg.

Used by film.py. On its own: python tools/render.py still 2 8 15 --film my/film.js [--wide]
still = a few pictures, film = the whole video, pieces = a helper that draws the pieces it is told to (several run at once).

A film is drawn in pieces of four seconds. Finished pieces stay in out/...-pieces until the film is done, so a film that was
cut off goes on where it stopped. The pieces are the same however many helpers draw them."""

import argparse
import base64
import contextlib
import functools
import glob
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import common
import progress
from computer import EACH, free_memory, workers

FPS = 30
PIECE = 4  # seconds
PHONE, PC = (1080, 1920), (1920, 1080)
GPU = {"darwin": ["--use-angle=metal"], "win32": ["--use-angle=d3d11"]}.get(sys.platform, ["--use-angle=gl-egl"])
# the sketch under the pencil look is always drawn by the processor: a graphics chip draws small shapes a little differently each time
SOFTWARE = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]  # slower, same picture, works everywhere


def serve(film):
    """A private web server on this computer only. /data/film.js is the content file, wherever it is."""
    film = os.path.abspath(film)
    words = "const WORDS = " + json.dumps(common.read_json("film/words.json"), ensure_ascii=False) + ";"

    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.split("?")[0] != "/data/words.js":
                return super().do_GET()
            body = words.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def translate_path(self, path):
            return film if path.split("?")[0] == "/data/film.js" else super().translate_path(path)

    if not os.path.exists("film/maps/city-areas.js"):  # districts downloaded for this film; none yet
        with open("film/maps/city-areas.js", "w", encoding="utf-8") as f:
            f.write("Object.assign(AREAS,{});")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory="film"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@contextlib.contextmanager
def open_page(film, page="film", wide=False, opening=""):
    """The film page, ready to draw. Yields (page, errors). Uses the graphics card, or plain software when there is none."""
    from playwright.sync_api import Error, sync_playwright

    server = serve(film)
    query = "&".join(["wide=1"] * wide + [f"opening={opening}"] * bool(opening))
    url = f"http://127.0.0.1:{server.server_port}/{page}.html?{query}"
    size = PC if wide else PHONE
    ways = [SOFTWARE] if os.environ.get("FILM_SOFTWARE") else [GPU, SOFTWARE]
    with sync_playwright() as p:
        for way in ways:
            browser, errors = None, []
            try:
                browser = p.chromium.launch(headless=True, args=[*way, "--ignore-gpu-blocklist", "--disable-accelerated-2d-canvas"])
                tab = browser.new_page(viewport={"width": size[0], "height": size[1]})
                tab.on("pageerror", lambda e: errors.append(e.stack or str(e)))  # noqa: B023
                tab.goto(url)
                tab.evaluate("ready")
                break
            except Error as e:
                if browser:
                    browser.close()
                if way is ways[-1]:
                    raise SystemExit(f"The film page did not start: {errors or e}") from None
        try:
            yield tab, errors
        finally:
            browser.close()
            server.shutdown()


def grab(tab, t, quality=0.94):
    data = tab.evaluate("([t, q]) => { draw(t); return cv.toDataURL('image/jpeg', q) }", [t, quality])
    return base64.b64decode(data.split(",")[1])


def stop_on(errors):
    if errors:
        raise SystemExit(f"Error while drawing: {errors}")


def still(film, times, wide=False, page="film", out="out/still"):
    """Save single pictures. Returns their paths."""
    paths = []
    with open_page(film, page, wide) as (tab, errors):
        for i, t in enumerate(times):
            paths.append(f"{out}-{i:02d}.jpg")
            with open(paths[-1], "wb") as f:
                f.write(grab(tab, float(t)))
        stop_on(errors)
    return paths


# always four threads: the file does not depend on the number of cores, and a big computer does not need more memory
ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-threads", "4", "-pix_fmt", "yuv420p", "-color_range", "tv"]


def encoder(path, fps):
    cmd = [common.ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(fps), "-i", "-"]
    cmd += ENCODE + [path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def pieces(a):
    """Draw the pieces whose numbers arrive on stdin. Prints a dot for every 30 frames and a new line after each piece."""
    with open_page(a.film, a.page, a.wide) as (tab, errors):
        frames, each = int(tab.evaluate("DUR") * a.fps), PIECE * a.fps
        for line in sys.stdin:
            path = piece(a.out, int(line))
            new = f"{path}.{os.getpid()}.mp4"  # a helper of an earlier try may still be busy
            f = encoder(new, a.fps)
            for n, k in enumerate(range(int(line) * each, min(frames, (int(line) + 1) * each))):
                f.stdin.write(grab(tab, k / a.fps))
                if n % 30 == 29:
                    print(".", end="", flush=True)
            f.stdin.close()
            if f.wait():
                raise SystemExit("ffmpeg could not write the video")
            stop_on(errors)
            with open(new, "rb+") as done:  # really on the disk before it counts as finished
                os.fsync(done.fileno())
            os.replace(new, path)
            print(flush=True)


def piece(folder, i):
    return f"{folder}/{i:04d}.mp4"


def fingerprint(content, wide, page, fps):
    """Changes when anything changes that the picture depends on. Pieces of another film are never used."""
    from importlib.metadata import version

    h = hashlib.sha256(repr([wide, page, fps, PIECE, ENCODE, version("playwright"), os.environ.get("FILM_SOFTWARE")]).encode())
    with open(__file__, "rb") as f:
        h.update(f.read())
    files = (f for f in glob.glob("film/**/*", recursive=True) if os.path.isfile(f) and not f.replace("\\", "/").startswith("film/sound/"))
    for path in [content, *sorted(files)]:
        with open(path, "rb") as f:
            h.update(path.encode() * (path != content) + hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def room_for(path, gigabytes=2):
    """Stop before the disk fills up in the middle of a film."""
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(path))).free / 1e9
    if free < gigabytes:
        raise SystemExit(
            f"Only {free:.1f} GB free on this disk, and a film needs about {gigabytes} GB while it is made. Free some space first"
        )


def film(content, out, wide=False, page="film", fps=FPS):
    """The whole video without sound. `out` ends with .mp4. Goes on where an earlier try stopped."""
    room_for(out)
    started, folder = time.time(), out[:-4] + "-pieces"
    with open_page(content, page, wide) as (tab, _):  # this also writes the file for downloaded maps, if it is missing
        frames = int(tab.evaluate("DUR") * fps)
    count, mark = -(-frames // (PIECE * fps)), fingerprint(content, wide, page, fps)
    if not os.path.exists(f"{folder}/{mark}"):
        tidy(out)
        os.makedirs(folder)
        open(f"{folder}/{mark}", "w").close()

    def missing():
        return [i for i in range(count) if not os.path.exists(piece(folder, i))]

    todo = missing()
    if len(todo) < count:
        print(f"  going on: {count - len(todo)} of {count} pieces are there already", flush=True)
    before, drawn, lock, shown = count - len(todo), 0, threading.Lock(), 0

    def dot():
        nonlocal drawn, shown
        with lock:
            drawn += 30
            whole = len(todo) * PIECE * fps
            percent = min(99, round((before + drawn / PIECE / fps) * 100 / count))
            left = (time.time() - started) * max(0, whole - drawn) / drawn
            progress.note(percent=percent, left=left)
            if percent >= shown + 20:
                shown = percent
                print(f"  drawing {percent}%, about {left / 60:.1f} minutes left", flush=True)

    def helper(numbers):
        """Give one browser a piece after the other. It ends early when the browser breaks down."""
        cmd = [sys.executable, __file__, "pieces", "--film", content, "--page", page, "--out", folder, "--fps", str(fps)]
        job = subprocess.Popen(cmd + ["--wide"] * wide, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        with contextlib.suppress(OSError):  # a broken pipe: the browser is gone
            while (i := next_of(numbers)) is not None:
                job.stdin.write(b"%d\n" % i)
                job.stdin.flush()
                while (said := job.stdout.read(1)) == b".":
                    dot()
                if not said:
                    break
            job.stdin.close()
        job.wait()

    def next_of(numbers):
        with lock:
            return next(numbers, None)

    crew = min(workers(), len(todo)) or 1
    free = free_memory()
    if todo and free is not None and free < EACH:
        print(
            f"  Only {free:.1f} GB of memory is free. Close other programs if you can. If it is cut off, run the same command again",
            flush=True,
        )
    for hands in (crew, 1):  # something broke, perhaps for lack of memory: the rest with a single browser
        if rest := missing():
            numbers = iter(rest)
            with ThreadPoolExecutor(hands) as pool:
                list(pool.map(helper, [numbers] * hands))
    if rest := missing():
        raise SystemExit(
            f"The drawing stopped, {count - len(rest)} of {count} pieces are ready. Run the same command again: it goes on from there"
        )
    listing = f"{folder}/list.txt"
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{i:04d}.mp4'\n" for i in range(count))
    join(listing, out)
    print(f"  {out} drawn in {(time.time() - started) / 60:.1f} minutes")


def tidy(out):
    """Remove the pieces of a film."""
    shutil.rmtree(out[:-4] + "-pieces", ignore_errors=True)


def small(path, limit=24_000_000):
    """A copy that messengers accept: 30 frames a second and as sharp as the size allows. Returns its path."""
    out, rate = path.replace(".mp4", "-small.mp4"), limit * 8 / common.probe(path)["seconds"] * 0.97 - 128_000
    start = [common.ffmpeg(), "-y", "-loglevel", "error", "-i", path, "-r", "30", "-c:v", "libx264", "-preset", "slow"]
    start += ["-b:v", str(int(min(rate, 8_000_000))), "-pix_fmt", "yuv420p", "-passlogfile", out[:-4]]
    if rate < 2_500_000:  # a long film: fewer pixels look better than coarse ones
        start += ["-vf", "scale=iw*2/3:-2"]
    subprocess.run([*start, "-pass", "1", "-an", "-f", "null", "-"], check=True, stdin=subprocess.DEVNULL)
    end = ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out]
    subprocess.run([*start, *end], check=True, stdin=subprocess.DEVNULL)
    for log in glob.glob(glob.escape(out[:-4]) + "-0.log*"):
        os.remove(log)
    return out


def join(listing, out):
    cmd = [common.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-i", listing, "-c", "copy", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["still", "film", "pieces"])
    ap.add_argument("times", nargs="*", type=float, help="seconds, for still")
    ap.add_argument("--film", default="my/film.js")
    ap.add_argument("--page", default="film", choices=["film", "howto"])
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    os.chdir(common.ROOT)
    os.makedirs("out", exist_ok=True)
    if a.what == "still":
        print("\n".join(still(a.film, a.times, a.wide, a.page, a.out or "out/still")))
    elif a.what == "film":
        a.out = a.out or f"out/{a.page}{'-wide' if a.wide else ''}.mp4"
        film(a.film, a.out, a.wide, a.page, a.fps)
        tidy(a.out)
    else:
        try:
            pieces(a)
        except BrokenPipeError:  # the program that wanted these pieces is gone
            os._exit(1)
