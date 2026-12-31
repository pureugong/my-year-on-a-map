"""Check the film against the rules in docs/300-reference/302-rules.md (the numbers are the same). One broken rule = exit code 1.

python tools/check.py [--film my/film.js] [--found my/trips-found.json] [--wide]          before drawing: the content
python tools/check.py out/my-year.mp4 [...]                                               after drawing: the video too
Left something out on purpose? Write it under skip in choices.json, with the reason."""

import argparse
import base64
import collections
import datetime as dt
import io
import math
import os
import re

from PIL import Image, ImageDraw

import common
import render
from common import km

STAY_MINUTES = 30
MONTH = (
    "January February March April May June July August September October November December Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec"
)
A_DAY = re.compile(  # any date that shows the day, in English or Korean
    r"\b(?:{m})\.? \d{{1,2}}(?:st|nd|rd|th)?\b|\b\d{{1,2}}(?:st|nd|rd|th)? (?:of )?(?:{m})\b|\d+/\d+|\d+월 ?\d+일|\d+일(?:부터|까지)".format(
        m="|".join(MONTH.split())
    )
)


class Report:
    def __init__(self):
        self.broken = 0

    def rule(self, number, name, errors, note=""):
        self.broken += bool(errors)
        print(f"  {'BROKEN' if errors else 'ok    '}  {number} {name}" + (f"  ({note})" if note else ""))
        for e in errors[:8]:
            print("            -", e)


def md(x):
    return f"{x.month}/{x.day}"


def check_against_record(R, film, found):
    """Rules 1 to 3: the film tells what the record says, no more and no less."""
    year = film["year"]

    def date(x):
        return dt.date(year, *x)

    def skipped(*names):
        return any(str(n) in s for s in film["skip"] for n in names)

    trips, day_scenes = [q for q in film["trips"] if not q["day"]], [q for q in film["trips"] if q["day"]]
    record = [(dt.date.fromisoformat(x["start"][:10]), dt.date.fromisoformat(x["end"][:10]), x) for x in found["trips"]]

    def same(q, r):
        return date(q["a"]) <= r[1] and r[0] <= date(q["b"])

    missing = [
        f"{md(r[0])} to {md(r[1])} is not in the film" for r in record if not any(same(q, r) for q in trips) and not skipped(md(r[0]))
    ]
    R.rule("1-1", "every trip in the record is in the film", missing, f"{len(record)} in the record")
    invented = [
        f"{q['n']} {md(date(q['a']))} is not in the record" for q in trips if not any(same(q, r) for r in record) and not skipped(q["n"])
    ]
    R.rule("1-2", "no trip is made up", invented)
    shifted = [
        f"{q['n']}: film {md(date(q['a']))} to {md(date(q['b']))}, record {md(r[0])} to {md(r[1])}"
        for q in trips
        for r in record
        if same(q, r) and max(abs((date(q["a"]) - r[0]).days), abs((date(q["b"]) - r[1]).days)) > 1
    ]
    R.rule("1-3", "dates are within a day of the record", shifted)

    shown = {date(x) for q in day_scenes for x in q["days"] or []}
    wanted = {dt.date.fromisoformat(x["date"]): x for x in found["days"]}
    errors = [f"{md(k)} ({x['km']} km) is not in the film" for k, x in wanted.items() if k not in shown and not skipped(md(k))]
    errors += [f"{md(k)} is not farther than {found['near_km']} km" for k in shown if k not in wanted]
    for k, x in wanted.items():
        if k in shown and not any(km(x["at"], c[1]) < 15 for q in day_scenes for c in q["c"]):
            errors.append(f"the place visited on {md(k)} is not named on the map")
    note = f"usually {found['usual_km']} km, counted from {found['near_km']} km, {len(wanted)} days"
    R.rule("2-1", "every unusually far day is in the film", errors, note)

    errors = []
    for c in found["cities"]:
        at = [c["lon"], c["lat"]]
        if c["when"] == "home":
            home = film["homeScene"]
            good = any(km(at, x[1]) < 25 for q in day_scenes for x in q["c"])
            if home and c["areas"]:
                good |= home["areas"] == c["areas"]
            elif home:  # no district map: named places nearby
                good |= any(km(at, p) < 25 for p in home.get("at", {}).values())
        else:
            q = next((q for q in trips if date(q["a"]).isoformat() == c["when"]), None)
            if not q:
                good = False
            elif c["areas"] or not q["c"]:
                good = q["gu"] and (not c["areas"] or c["areas"] in q["areas"].split("+"))
            else:
                near = (q["GR"] or 0) >= 12000 or any(g["R"] >= 12000 and km(at, g["c"]) < 30 for g in q["legs"] or [])
                good = near and any(km(at, x[1]) < 30 for x in q["c"])
        when = c["when"] if c["when"] == "home" else md(dt.date.fromisoformat(c["when"]))
        if not good and not skipped(when, c["areas"] or "-"):
            errors.append(f"{when}, latitude {c['lat']} longitude {c['lon']}: {c['spots']} spots but no close-up")
    R.rule("3-1", "every city with enough stops gets a close-up", errors, f"{len(found['cities'])} cities")

    errors = []
    for q in trips:
        seen = {a for r in record if same(q, r) for a in r[2]["areas"]}
        for a in dict.fromkeys(q["gu"] or []):
            if a not in seen:
                errors.append(f"{q['n']}: {a}, stayed {max(r[2]['minutes'].get(a, 0) for r in record if same(q, r))} minutes")
    if film["homeScene"]:
        home, minutes = film["homeScene"], collections.Counter()
        for month, v in found["near_minutes"].items():
            if int(month) <= home["until"][0]:
                minutes.update(v)
        for name, p in home.get("at", {}).items():
            stays = [s for month, v in found["near_stays"].items() if int(month) <= home["until"][0] for s in v]
            minutes[name] = sum(m for x, y, m in stays if km(p, [x, y]) < 9)
        errors += [f"{home['n']}: {a}, stayed {minutes[a]} minutes" for a in dict.fromkeys(home["stops"]) if minutes[a] < STAY_MINUTES]
    R.rule("3-2", f"every coloured district was visited for {STAY_MINUTES} minutes or more", errors)

    def stayed(at, stays):
        return sum(m for x, y, m in stays if km(at, [x, y]) < 9)

    errors = []
    for q in film["trips"]:
        stays = [s for x in found["days"] for s in x["stays"]] if q["day"] else [s for r in record if same(q, r) for s in r[2]["stays"]]
        for x in q["c"] or []:
            if stayed(x[1], stays) < STAY_MINUTES and not skipped(x[0]):
                errors.append(f"{q['n']}: {x[0]}, stayed {stayed(x[1], stays)} minutes")
    R.rule("3-3", f"every named place was visited for {STAY_MINUTES} minutes or more", errors)


def check_numbers(R, tab, film, found, length, seen):
    """Rule 4: distances and totals."""
    trips = [q for q in film["trips"] if not q["day"]]
    air, ground, total = (tab.evaluate(k) for k in ("KM", "GS", "TOT"))
    errors = []
    for q in trips:
        for line, key in (("o", "okm"), ("r", "bkm")):
            stops = [q[line][0], *q["via"].get(line, []), q[line][-1]]
            ratio = q[key] / max(1, sum(km(a, b) for a, b in zip(stops, stops[1:])))
            if not 0.99 <= ratio <= 1.4:
                errors.append(f"{q['n']}: {q[key]:,.0f} km is {ratio:.2f} times the straight line")
    shown = {tuple(q["a"]) for q in trips}
    record = [x for x in found["trips"] if (int(x["start"][5:7]), int(x["start"][8:10])) in shown] if found else []
    if found:  # only what was flown counts as air
        flown = [km(h["from"], h["to"]) for x in record for h in x["hops"] if h["fly"]]
        if not 0.95 * sum(flown) - 60 * len(flown) <= air <= 1.2 * sum(flown) + 100 * len(flown):
            errors.append(f"{air:,.0f} km by air in the film, but the flights in the record add up to {sum(flown):,.0f} km")
    R.rule("4-1", "flight distances make sense", errors, f"{air:,.0f} km in total")
    if found and found.get("ground"):
        want = math.fsum(found["ground"].values())
        errors = [] if abs(ground - want) < 1 else [f"film {ground:,.0f} km, record {want:,.0f} km"]
        R.rule("4-4", "distance on land and sea is added", errors, f"{air:,.0f} by air + {ground:,.0f} by land and sea = {total:,.0f} km")
    total *= tab.evaluate("PER_KM")  # the counter on screen may be in miles
    unit = tab.evaluate("UNIT")
    errors = [f"{a} s: {x:,} {unit}, then {b} s: {y:,} {unit}" for (a, x), (b, y) in zip(seen, seen[1:]) if y <= x]
    last = tab.evaluate("t => { draw(t); return KMN }", length - 0.02)
    if abs(last - total) > 51:
        errors.append(f"ends at {last:,} {unit} but the sum is {total:,.0f} {unit}")
    R.rule("4-5", "the distance never stops growing", errors if ground else [], f"{seen[0][1]:,} to {last:,} {unit}")

    year = film["year"]
    away = set()
    for q in trips:
        a, b = dt.date(year, *q["a"]), dt.date(year, *q["b"])
        away |= {a + dt.timedelta(days=i) for i in range((b - a).days + 1)}
    counted = {"trips": len(trips), "daysAway": len(away)}
    errors = [f"{s['label']}: film {s['n']}, counted {counted[s['key']]}" for s in film["stats"] if s["n"] != counted.get(s["key"], s["n"])]
    if found:  # a border can run right beside a place, so count twice: surely visited, and possibly visited
        spots = [film["home"]["p"]]
        for x in record:
            ports = [p for h in x["hops"] if h["fly"] for p in (h["from"], h["to"])]
            stays = [s[:2] for s in x["stays"] if s[2] >= 120 and (s[2] >= 600 or all(km(s[:2], p) >= 6 for p in ports))]
            spots += stays or [x["far_at"]]
        sure, maybe = (len(tab.evaluate(f"ps => {how}(ps)", spots)) for how in ("countriesInside", "countries"))
        for s in film["stats"]:
            if s["key"] == "countries" and not sure <= s["n"] <= maybe:
                errors.append(f"countries: film {s['n']}, counted {sure} to {maybe}")
    errors += [f"{s['label']}: shows {s['value']}" for s in film["stats"] if re.sub(r"\D", "", s["value"]) != str(s["n"])]
    R.rule("4-2", "the numbers at the end are right", errors, ", ".join(f"{s['n']} {s['label']}" for s in film["stats"]))
    pairs = zip(film["trips"], film["trips"][1:])
    errors = [f"{y['n']} comes after {x['n']} but is earlier" for x, y in pairs if y["a"] < x["a"]]
    R.rule("4-3", "scenes are in date order", errors)


def look_through(tab, length):
    """Draw the film once, four times a second: (time, words with their boxes, share of land, distance counter, picture or None)."""
    look = "([t, p]) => { draw(t); return [boxes, land(), KMN, p ? cv.toDataURL('image/jpeg', 0.8) : ''] }"
    seen, t = [], 0.5
    while t < length - 0.05:
        boxes, land, distance, picture = tab.evaluate(look, [t, len(seen) % 10 == 0])
        seen.append((t, boxes, land, distance, base64.b64decode(picture.split(",")[1]) if picture else None))
        t += 0.25
    return seen


NAMED = """trips.filter((q) => q.gu).map((q) => ({
  title: q.n, from: q.t0, to: q.t1, names: [...new Set(q.gu)].map((n) => q.labels?.[n] || n),
}))"""  # the districts each trip colours in


def check_screen(R, film, looks, size, private, named):
    """Rules 5 and 6: what is on screen."""
    overlaps, cut, empty, words = {}, {}, [], set()
    for t, boxes, land, _, _ in looks:
        words |= {b[0] for b in boxes}
        for i, a in enumerate(boxes):
            if (a[1] < 4 or a[3] > size[0] - 4) and a[3] > 20 and a[1] < size[0] - 20:
                cut.setdefault(a[0], []).append(t)
            for b in boxes[i + 1 :]:
                w, h = min(a[3], b[3]) - max(a[1], b[1]), min(a[4], b[4]) - max(a[2], b[2])
                if w > 6 and h > 6:
                    overlaps.setdefault(f"{a[0]} / {b[0]}", []).append(t)
        if t > 3.4 and land < 0.02:
            empty.append(t)

    def listed(found, more_than):
        return [f"{n}: from {v[0]:.1f} s for {len(v) / 4:.1f} s" for n, v in found.items() if len(v) > more_than]

    R.rule("5-1", "words do not overlap", listed(overlaps, 1))
    R.rule("5-2", "words are not cut off at the edge", listed(cut, 3))
    R.rule("5-3", "no empty map for more than a second", [f"{x:.1f} s" for x, y in zip(empty, empty[4:]) if y - x <= 1.01])
    unnamed = [
        f"{name} in {q['title']}"
        for q in named
        for name in q["names"]
        if not any(q["from"] <= t < q["to"] and any(b[0] == name for b in boxes) for t, boxes, *_ in looks)
    ]
    R.rule("5-4", "every coloured district is named", unnamed)
    hidden = [w for w in private if w not in film["shown"]]
    leaks = ["a private word is on screen (not saying which)" for w in hidden if any(w.lower() in x.lower() for x in words)]
    R.rule("6-1", "no private words on screen", leaks, f"{len(hidden)} private words")
    R.rule("6-2", "dates show the month, never the day", sorted(w for w in words if A_DAY.search(w)))


def check_video(R, video, length, size):
    """Rules 7 and 8: the finished file."""
    v = common.probe(video)
    shape = f"{v['width']}x{v['height']}"
    errors = [shape] * ((v["width"], v["height"]) != size)
    if abs(v["seconds"] - length) > 0.1:
        errors.append(f"the video is {v['seconds']:.2f} s but the content is {length:.2f} s. It was drawn before the last change")
    R.rule("7-2", "size and length", errors, f"{shape}, {v['fps']:g} frames a second, {v['seconds']:.1f} s")
    filters = "scale=270:-2,freezedetect=n=0.0005:d=1.5,blackdetect=d=0.3"
    out = common.ff_report("-i", video, "-vf", filters, "-an", "-f", "null", "-")
    R.rule("7-3", "nothing freezes or goes black", re.findall(r"freeze_start: [\d.]+|black_start:[\d.]+", out))
    if not v["audio"]:
        R.rule("8-1", "there is sound", ["no sound"])
        return
    out = common.ff_report("-i", video, "-vn", "-af", "ebur128=peak=true,silencedetect=n=-50dB:d=1", "-f", "null", "-")
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+)", out)[-1])
    sound = common.seconds(re.findall(r"time=([\d:.]+)", out)[-1])
    errors = [f"loudness {loud}"] * (not -20 <= loud <= -13) + [f"peak {peak} dB"] * (peak > -1)
    errors += [f"sound lasts {sound:.1f} s"] * (abs(sound - v["seconds"]) > 0.2) + re.findall(r"silence_start: [\d.]+", out)
    R.rule("8-1", "loudness, and no gaps in the sound", errors, f"{loud} LUFS, peak {peak} dB")


def contact_sheet(sheet, wide, out):
    cols, w, h = (4, 480, 270) if wide else (7, 270, 480)
    im = Image.new("RGB", (cols * w, -(-len(sheet) // cols) * (h + 30)), "white")
    pen = ImageDraw.Draw(im)
    for i, (t, jpeg) in enumerate(sheet):
        x, y = i % cols * w, i // cols * (h + 30)
        im.paste(Image.open(io.BytesIO(jpeg)).resize((w, h)), (x, y + 30))
        pen.text((x + 8, y + 6), f"{t:.1f}s", fill="black", font_size=20)
    im.save(out, quality=88)


def check(content, found_path="", wide=False, video="", out=""):
    """Run every rule. Returns the number of broken ones."""
    size = render.PC if wide else render.PHONE
    out = out or f"out/scenes{'-wide' if wide else ''}.jpg"
    R = Report()
    with render.open_page(content, "film", wide) as (tab, errors):
        film, length = tab.evaluate("plan()"), tab.evaluate("DUR")
        found = common.read_json(found_path) if found_path and os.path.exists(found_path) else None
        scenes = [q for q in film["trips"] if not q["day"]]
        shape = "PC, wide" if wide else "phone, tall"
        print(f"{content} ({shape}): {length:.1f} seconds, {len(scenes)} trips, {len(film['trips']) - len(scenes)} day trip scene")
        if found and found["year"] == film["year"]:
            check_against_record(R, film, found)
        else:
            print("  skipped 1, 2, 3 (there is no list of found trips for this content)")
            found = None
        looks = look_through(tab, length)
        distances = [(t, d) for t, _, _, d, _ in looks if t % 0.5 == 0 and 1 <= t < length - 1.1]
        check_numbers(R, tab, film, found, length, distances)
        check_screen(R, film, looks, size, common.private_words(), tab.evaluate(NAMED))
        R.rule("7-1", "no errors while drawing", errors)
    if video:
        check_video(R, video, length, size)
    contact_sheet([(t, p) for t, _, _, _, p in looks if p], wide, out)
    print(f"  {f'{R.broken} rules broken' if R.broken else 'all rules pass'}. Look at the scenes with your own eyes: {out}\n")
    return R.broken


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?", default="")
    ap.add_argument("--film", default="my/film.js")
    ap.add_argument("--found", default="my/trips-found.json")
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--out", default="", help="where to save the picture with all scenes")
    a = ap.parse_args()
    os.chdir(common.ROOT)
    os.makedirs("out", exist_ok=True)
    raise SystemExit(bool(check(a.film, a.found, a.wide, a.video, a.out)))
