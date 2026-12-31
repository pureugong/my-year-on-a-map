"""Draw the film in a headless browser and hand the frames to ffmpeg.

Used by film.py. On its own: python tools/render.py still 2 8 15 --film my/film.js [--wide]
still = a few pictures, film = the whole video, segment = one slice of it (run several at once)."""

import argparse
import base64
import contextlib
import functools
import glob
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

FPS = 60
PHONE, PC = (1080, 1920), (1920, 1080)
GPU = {"darwin": ["--use-angle=metal"], "win32": ["--use-angle=d3d11"]}.get(sys.platform, ["--use-angle=gl-egl"])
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
                browser = p.chromium.launch(headless=True, args=[*way, "--ignore-gpu-blocklist"])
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


def encoder(path, fps):
    cmd = [common.ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(fps), "-i", "-"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-color_range", "tv", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def segment(a):
    """Draw slice number a.part of a.parts. Prints a dot for every 30 frames."""
    with open_page(a.film, a.page, a.wide) as (tab, errors):
        frames = int(tab.evaluate("DUR") * a.fps)
        f = encoder(f"{a.out}-part{a.part}.mp4", a.fps)
        for n, k in enumerate(range(frames * a.part // a.parts, frames * (a.part + 1) // a.parts)):
            f.stdin.write(grab(tab, k / a.fps))
            if n % 30 == 29:
                print(".", end="", flush=True)
        f.stdin.close()
        if f.wait():
            raise SystemExit("ffmpeg could not write the video")
        stop_on(errors)


def workers():
    """How many browsers draw at once: one for every three processor cores, at most four. FILM_WORKERS=1 is the gentlest."""
    wanted = os.environ.get("FILM_WORKERS", "")
    return max(1, int(wanted)) if wanted.isdigit() else max(1, min(4, (os.cpu_count() or 2) // 3))


def room_for(path, gigabytes=2):
    """Stop before the disk fills up in the middle of a film."""
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(path))).free / 1e9
    if free < gigabytes:
        raise SystemExit(
            f"Only {free:.1f} GB free on this disk, and a film needs about {gigabytes} GB while it is made. Free some space first"
        )


def film(content, out, wide=False, page="film", fps=FPS):
    """The whole video without sound. `out` ends with .mp4."""
    room_for(out)
    started, parts, stem = time.time(), workers(), out[:-4]
    with open_page(content, page, wide) as (tab, _):
        frames = int(tab.evaluate("DUR") * fps)
    done, lock, shown = 0, threading.Lock(), 0

    def run(i):
        nonlocal done, shown
        cmd = [sys.executable, __file__, "segment", "--film", content, "--page", page, "--out", stem, "--fps", str(fps)]
        cmd += ["--part", str(i), "--parts", str(parts)] + ["--wide"] * wide
        job = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        while job.stdout.read(1):
            with lock:
                done += 30
                percent = min(99, done * 100 // frames)
                if percent >= shown + 20:
                    shown = percent
                    left = (time.time() - started) * (100 - percent) / percent
                    print(f"  drawing {percent}%, about {left / 60:.1f} minutes left", flush=True)
        return job.wait()

    with ThreadPoolExecutor(parts) as pool:
        if any(pool.map(run, range(parts))):
            raise SystemExit("One part of the film failed. Run the same command again.")
    listing = f"{stem}-parts.txt"
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(stem)}-part{i}.mp4'\n" for i in range(parts))
    join(listing, out)
    for i in range(parts):
        os.remove(f"{stem}-part{i}.mp4")
    os.remove(listing)
    print(f"  {out} drawn in {(time.time() - started) / 60:.1f} minutes")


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
    ap.add_argument("what", choices=["still", "film", "segment"])
    ap.add_argument("times", nargs="*", type=float, help="seconds, for still")
    ap.add_argument("--film", default="my/film.js")
    ap.add_argument("--page", default="film", choices=["film", "howto"])
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--out", default="")
    ap.add_argument("--part", type=int)
    ap.add_argument("--parts", type=int)
    a = ap.parse_args()
    os.chdir(common.ROOT)
    os.makedirs("out", exist_ok=True)
    if a.what == "still":
        print("\n".join(still(a.film, a.times, a.wide, a.page, a.out or "out/still")))
    elif a.what == "film":
        film(a.film, a.out or f"out/{a.page}{'-wide' if a.wide else ''}.mp4", a.wide, a.page, a.fps)
    else:
        segment(a)
