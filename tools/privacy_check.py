#!/usr/bin/env python3
"""Stops personal things from being committed. Runs by itself before every commit; by hand: uv run film.py privacy

--history also looks at every file and message ever committed."""

import argparse
import os
import re
import subprocess
import sys

import common

PRECISE = r"-?\d{1,3}\.\d{5,}\s*,\s*-?\d{1,3}\.\d{5,}"
CHECKS = [
    ("an email address", r"[\w.+-]{1,64}@(?!example\.|users\.noreply\.)[\w-]{1,64}\.(com|net|org|kr|jp|dev|io)\b"),
    ("Timeline data", r'"(latLng|placeLocation|semanticSegments|timelinePath)"\s*:'),
    ("an exact position (five decimals or more)", PRECISE),
    ("something that looks like a key", r"AIza[\w-]{30}|sk_[0-9a-f]{40}|sk-ant-[\w-]{20}|gh[pousr]_\w{30}"),
]
MAPS = ("film/maps/", "film/lib/")  # public maps are full of positions


def git(*args):
    return subprocess.run(["git", *args], capture_output=True).stdout


def look(path, data, private):
    """Reasons why this file must not be committed."""
    found = []
    if path.startswith("my/") and path != "my/README.md":
        found.append("a file from your own folder")
    if re.search(r"(timeline|location.?history).*\.json$", path, re.IGNORECASE):
        found.append("a location record")
    if path.lower().endswith((".jpg", ".jpeg")) and b"Exif" in data[:4000]:
        found.append("hidden information in a photo (EXIF)")
    if b"\0" in data[:2000] or path.endswith("OFL-NanumPenScript.txt"):
        return found
    text = data.decode("utf-8", "replace")
    found += [f"a private word ({w[:2]}...)" for w in private if w.lower() in text.lower()]
    for name, pattern in CHECKS:
        if not (pattern == PRECISE and path.startswith(MAPS)) and re.search(pattern, text):
            found.append(name)
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staged", action="store_true", help="only what is about to be committed")
    ap.add_argument("--history", action="store_true", help="every version ever committed, and the messages")
    a = ap.parse_args()
    os.chdir(common.ROOT)
    if not os.path.exists(".git"):
        print("This folder is not a git repository, so nothing can be uploaded from here by accident.")
        return
    private, bad = common.private_words(), []
    listing = ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"] if a.staged else ["ls-files", "-z"]
    files = [f for f in git(*listing).decode().split("\0") if f]
    for path in files:
        bad += [(path, why) for why in look(path, git("show", ":" + path), private)]
    if a.history:
        objects = [line.split(" ", 1) for line in git("rev-list", "--objects", "--all").decode().splitlines() if " " in line]
        for sha, path in objects:
            if git("cat-file", "-t", sha).strip() == b"blob":
                bad += [(f"{path} ({sha[:8]})", why) for why in look(path, git("cat-file", "blob", sha), private)]
        bad += [("commit messages and authors", why) for why in look("log", git("log", "--all", "--format=%an %ae %cn %ce %B"), private)]
        files += [o[1] for o in objects]
    if bad:
        print("Stopped. This looks personal:")
        for path, why in dict.fromkeys(bad):
            print(f"  {path}: {why}")
        sys.exit(1)
    print(f"Nothing personal found in {len(files)} files ({len(private)} private words checked).")


if __name__ == "__main__":
    main()
