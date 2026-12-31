"""Shared helpers: paths, bundled ffmpeg, facts about a video, distances, JSON files, finding the Timeline file."""

import glob
import json
import math
import os
import re
import subprocess
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def southern(args):
    """A latitude south of the equator starts with a minus. Without the space it would be read as an option."""
    return [" " + a if re.match(r"-\d+(\.\d+)?,", a) else a for a in args]


def ffmpeg():
    """The ffmpeg that ships inside the imageio-ffmpeg wheel, so nobody has to install one."""
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def ff_report(*args):
    """Run ffmpeg only to read what it prints about a file."""
    cmd = [ffmpeg(), "-hide_banner", *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL).stderr


def seconds(clock):
    h, m, s = clock.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def probe(path):
    """Size, frame rate, length and whether there is sound. Reads the file header with ffmpeg (no ffprobe needed)."""
    out = ff_report("-i", path)
    size = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", out)
    return {
        "width": int(size[1]),
        "height": int(size[2]),
        "fps": float(re.search(r"([\d.]+) fps", out)[1]),
        "seconds": seconds(re.search(r"Duration: ([\d:.]+)", out)[1]),
        "audio": "Audio:" in out,
    }


def read_json(path):
    """A JSON file. When it is damaged, one sentence for a person instead of a Python error."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"There is no file {path}") from None
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        where = f"Line {e.lineno}: {e.msg}. " if isinstance(e, json.JSONDecodeError) else ""
        raise SystemExit(f"{path} cannot be read. {where}A missing comma or quote, or a file that was only half copied") from None


def write_json(path, data, **kw):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, **kw)


def km(a, b):
    """Distance between two [longitude, latitude] points on the globe."""
    p = math.pi / 180
    x = math.sin((b[1] - a[1]) * p / 2) ** 2 + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))


BUILT_IN = ("film/maps/areas.js", "film/maps/cities.js", "film/maps/cities-cc.js")


def read_areas():
    """District maps: the built-in cities plus the ones downloaded with tools/city.py.

    With BASE_ONLY=1 only the built-in ones count, so `same` gives one answer on every computer."""
    packs = {}
    for path in (*BUILT_IN, "film/maps/city-areas.js"):
        if os.path.exists(path) and not (os.environ.get("BASE_ONLY") and path not in BUILT_IN):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            packs.update(json.loads(text[text.index("{") : text.rindex(")")]))
    return packs


CREDITS = {
    "osm": "Map data © OpenStreetMap contributors",
    "cc": "District borders: geoBoundaries (CC BY 4.0)",
    "tokyo": "Tokyo districts: MLIT Japan (CC BY 4.0)",
}


def credits(film):
    """What to write next to a film: the sources of the district maps it shows that ask for it."""
    with open(film, encoding="utf-8") as f:
        used = {k for names in re.findall(r'areas["]?:\s*(\[[^\]]*\]|"[^"]*")', f.read()) for k in re.findall(r'"([^"]+)"', names)}
    packs = read_areas()
    return [text for k, text in CREDITS.items() if k in used or any(packs[u].get(k) for u in used if u in packs)]


OURS = ("README.md", "trips-found.json", "choices.json", "film.js", "private-words.txt")  # files in my/ that are not the record


def looks_like_timeline(path):
    """Google's export has had several file names. Look inside instead of trusting the name."""
    with open(path, encoding="utf-8", errors="replace") as f:
        head = f.read(20000)
    return '"semanticSegments"' in head or (
        '"startTime"' in head and ('"visit"' in head or '"activity"' in head or '"timelinePath"' in head)
    )


def find_timeline():
    """The timeline file inside my/, whatever it is called. None when there is none."""
    files = sorted((f for f in glob.glob("my/*") if os.path.isfile(f)), key=os.path.getsize, reverse=True)
    return next((f for f in files if os.path.basename(f) not in OURS and looks_like_timeline(f)), None)


def why_no_timeline():
    """What to do when my/ has no usable Timeline file. Knows the usual wrong files."""
    guide = "How to export it on your phone: docs/200-guide/201-export-your-timeline.md"
    others = sorted(f for f in glob.glob("my/*") if os.path.basename(f) not in OURS and not f.endswith("logo.json") and os.path.isfile(f))
    if any(f.lower().endswith((".zip", ".tgz")) for f in others):
        return f"There is a packed file in the my folder. Unpack it first. If it came from Google Takeout, it no longer has your Timeline. {guide}"
    if others:
        names = ", ".join(os.path.basename(f) for f in others[:5])
        return f"The my folder has {names}, but that is not a Timeline export from a phone. {guide}"
    return f"No Timeline file in the my folder yet. {guide}"


def private_words():
    """my/private-words.txt: names, addresses, anything that must never be on screen or in the repo. One per line."""
    if not os.path.exists("my/private-words.txt"):
        return []
    with open("my/private-words.txt", encoding="utf-8") as f:
        return [w.strip() for w in f if w.strip() and not w.startswith("#")]


def plain(s):
    """Letters the film's font can draw: Latin without accents."""
    s = s.translate(
        str.maketrans({"ß": "ss", "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "æ": "ae", "Æ": "Ae", "œ": "oe", "ı": "i"})
    )
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().strip()
