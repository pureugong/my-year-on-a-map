"""Lay the music and sound effects under the film.

It only cuts, overlaps and sets loudness. It never makes a sound. Effects that are missing are skipped.
film/sound/*.mp3 comes with the repo; a file with the same name in my/sound/ replaces it."""

import os
import re
import subprocess

import common
import render

LOUDEST = {"paper": -17, "jet": -17, "stamp": -13, "shade": -20, "pencil": -17, "water": -18}  # dB; the music leads
MUSIC_END = 73.2  # where the music in the repo resolves
OVERLAP = 3  # seconds of cross-fade when a long film needs the song twice


def sounds():
    found = {}
    for folder in ("film/sound", "my/sound"):
        if os.path.isdir(folder):
            found |= {n[:-4]: f"{folder}/{n}" for n in sorted(os.listdir(folder)) if n.endswith(".mp3")}
    return found


def measure(path):
    """(loudest moment in dB, seconds of silence at the start)"""
    out = common.ff_report("-i", path, "-af", "silencedetect=n=-48dB:d=0.05,volumedetect", "-f", "null", "-")
    starts = re.findall(r"silence_start: (-?[\d.]+)", out)
    ends = re.findall(r"silence_end: ([\d.]+)", out)
    quiet = float(ends[0]) if starts and float(starts[0]) <= 0.01 and ends else 0.0
    return float(re.search(r"max_volume: (-?[\d.]+)", out)[1]), quiet


def mix(video, content, out, wide=False, page="film"):
    """Write `out` = video + sound. Returns False when there is no sound at all."""
    with render.open_page(content, page, wide) as (tab, _):
        cues, length = tab.evaluate("cues"), tab.evaluate("DUR")
    length = min(length, common.probe(video)["seconds"])
    files = sounds()
    levels = {n: measure(files[n]) for n in sorted({c[0] for c in cues}) if n in files}
    inputs, filters, tracks = ["-i", video], [], []
    same = "aformat=channel_layouts=stereo:sample_rates=48000"
    if "music" in files:
        # the guide uses the last part of the same song, so the song ends properly
        start = max(0, MUSIC_END - length) if page == "howto" else 0
        volume = -3.5 - max(measure(files["music"])[0], -6)
        times, song = 1, "[1:a]"
        while times * (MUSIC_END - OVERLAP) + OVERLAP < length:  # many trips: play the song again
            times += 1
        inputs += ["-i", files["music"]]
        if times > 1:
            start = times * (MUSIC_END - OVERLAP) + OVERLAP - length
            filters.append(f"[1:a]atrim=0:{MUSIC_END},asetpts=PTS-STARTPTS,asplit={times}" + "".join(f"[r{i}]" for i in range(times)))
            song = "[r0]"
            for i in range(1, times):
                filters.append(f"{song}[r{i}]acrossfade=d={OVERLAP}[x{i}]")
                song = f"[x{i}]"
        filters.append(
            f"{song}atrim={start}:{start + length},asetpts=PTS-STARTPTS,afade=t=in:d={0.6 if start else 0.01},"
            f"afade=t=out:st={length - 0.5}:d=0.5,volume={volume:.2f}dB,{same}[m]"
        )
        tracks.append("[m]")
    for name, at, seconds, gain in cues:
        if name not in levels or at >= length:
            continue
        peak, skip = levels[name]
        k = len(inputs) // 2
        inputs += ["-i", files[name]]
        seconds = min(seconds, length - at)
        filters.append(
            f"[{k}:a]atrim={skip}:{skip + seconds},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,"
            f"afade=t=out:st={max(0, seconds - 0.3)}:d=0.3,volume={LOUDEST.get(name, -16) + gain - peak:.2f}dB,{same},"
            f"adelay={int(at * 1000)}:all=1[s{k}]"
        )
        tracks.append(f"[s{k}]")
    if not tracks:
        return False
    filters.append("".join(tracks) + f"amix=inputs={len(tracks)}:normalize=0:duration=longest,apad,atrim=0:{length}[a]")
    cmd = [common.ffmpeg(), "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)
    effects = len(tracks) - ("music" in files)
    print(f"  {out}: music {'yes' if 'music' in files else 'no'}, sound effects {effects}")
    return True
