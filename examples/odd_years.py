"""Made-up years that are nothing like the sample, to find where the film stops or goes wrong.

    uv run film.py odd            all of them, phone and PC, a few minutes
    uv run film.py odd fiji gap   only some

Nobody took these trips. No maps are downloaded: a city that did not come with the project is one without districts.
The pictures are saved as out/odd/<name>-phone.jpg and out/odd/<name>-pc.jpg. Look at them as well."""

import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HOUR = dt.timedelta(hours=1)
DAY = dt.timedelta(days=1)
OUT = "out/odd"


def iso(t):
    return t.isoformat(timespec="milliseconds")


def geo(p):
    return f"geo:{p[1]:.4f},{(p[0] + 180) % 360 - 180:.4f}"


class Year:
    """A record in the shape an iPhone writes: stays, rides and the points on the way."""

    def __init__(self, home, work, utc, year=2026):
        self.year, self.home, self.work = year, home, work
        self.zone = dt.timezone(utc * HOUR)
        self.parts, self.away = [], set()

    def at(self, month, day, hour=0):
        return dt.datetime(self.year, month, day, tzinfo=self.zone) + hour * HOUR

    def add(self, start, hours, **what):
        self.parts.append({"startTime": iso(start), "endTime": iso(start + hours * HOUR), **what})

    def stay(self, start, hours, p):
        self.add(start, hours, visit={"topCandidate": dict(placeLocation=geo(p))})

    def hours(self, p, q, least):
        """A ride on the ground takes at least this long: 200 km/h in a straight line is as fast as trains get."""
        east = ((q[0] - p[0] + 180) % 360 - 180) * math.cos(math.radians((p[1] + q[1]) / 2))
        return max(least, math.hypot(east, q[1] - p[1]) * 111 / 200)

    def ride(self, start, hours, p, q, kind="in train"):
        q = (q[0] + 360 * round((p[0] - q[0]) / 360), q[1])  # the short way over the date line
        self.add(start, hours, activity={"start": geo(p), "end": geo(q), "topCandidate": {"type": kind}})
        if kind != "flying":
            way = [(p[0] + (q[0] - p[0]) * i / 5, p[1] + (q[1] - p[1]) * i / 5) for i in range(6)]
            minutes = [str(int(hours * 60 * i / 5)) for i in range(6)]
            self.add(start, hours, timelinePath=[{"point": geo(w), "durationMinutesOffsetFromStartTime": m} for w, m in zip(way, minutes)])

    def trip(self, month, day, nights, stops, fly=None):
        """`fly` is (airport at home, airport there, hours, airport to change planes at or None)."""
        start = self.at(month, day, 8)
        end = start + nights * DAY
        self.away |= {start.date() + i * DAY for i in range(nights + 1)}
        self.stay(self.at(month, day), 6, self.home)
        here, now, ride = self.home, start, 2.2
        if fly:
            ride = 0.8
            self.ride(start - 2 * HOUR, 1, self.home, fly[0])
            self.stay(start - HOUR, 1, fly[0])
            now = self.flight(start, fly[0], *fly[1:])
            self.stay(now, 0.5, fly[1])
            here, now = fly[1], now + 0.5 * HOUR
        each = (end + 6 * HOUR - now) / HOUR / len(stops)
        for p in stops:
            h = self.hours(here, p, ride)
            self.ride(now, h, here, p)
            self.stay(now + h * HOUR, each - h - 0.1, p)
            here, now = p, now + each * HOUR
        if fly:
            h = self.hours(here, fly[1], 0.8)
            self.ride(now, h, here, fly[1])
            self.stay(now + h * HOUR, 1, fly[1])
            now = self.flight(now + (h + 1) * HOUR, fly[1], fly[0], *fly[2:])
            self.ride(now, 1, fly[0], self.home)
        else:
            self.ride(now, self.hours(here, self.home, 2.2), here, self.home)

    def flight(self, start, p, q, hours, change=None):
        for a, b in ((p, change), (change, q)) if change else ((p, q),):
            self.ride(start, hours, a, b, "flying")
            start += hours * HOUR
            if b == change:
                self.stay(start, 2.5, b)
                start += 2.5 * HOUR
        return start

    def ordinary_days(self, recorded=lambda day: True):
        """Work from Monday to Friday, at home on the weekend."""
        day = dt.date(self.year, 1, 1)
        while day.year == self.year:
            if day not in self.away and recorded(day):
                m = day.month, day.day
                if day.weekday() < 5:
                    self.stay(self.at(*m), 8, self.home)
                    self.ride(self.at(*m, 8), 0.8, self.home, self.work)
                    self.stay(self.at(*m, 9), 9, self.work)
                    self.ride(self.at(*m, 18), 0.8, self.work, self.home)
                    self.stay(self.at(*m, 19), 4.9, self.home)
                else:
                    self.stay(self.at(*m), 23.9, self.home)
            day += DAY
        return sorted(self.parts, key=lambda s: (dt.datetime.fromisoformat(s["startTime"]), s["endTime"]))


def as_android(parts):
    """The same record in the shape an Android phone writes, as far as it is known from descriptions."""

    def at(g):
        lat, lon = map(float, g[4:].split(","))
        return f"{lat:.7f}°, {lon:.7f}°"

    out = []
    for s in parts:
        seg = {"startTime": s["startTime"], "endTime": s["endTime"], "startTimeTimezoneUtcOffsetMinutes": 540}
        if "visit" in s:
            place = dict(semanticType="UNKNOWN", placeLocation=dict(latLng=at(s["visit"]["topCandidate"]["placeLocation"])))
            seg["visit"] = {"hierarchyLevel": 0, "probability": 0.8, "topCandidate": place}
        elif "activity" in s:
            kind = s["activity"]["topCandidate"]["type"].upper().replace(" ", "_")
            ends = {k: dict(latLng=at(s["activity"][k])) for k in ("start", "end")}
            seg["activity"] = {**ends, "distanceMeters": 10.0, "topCandidate": {"type": kind, "probability": 0.4}}
        else:
            t = dt.datetime.fromisoformat(s["startTime"])
            minutes = [int(p["durationMinutesOffsetFromStartTime"]) for p in s["timelinePath"]]
            seg["timelinePath"] = [{"point": at(p["point"]), "time": iso(t + m / 60 * HOUR)} for p, m in zip(s["timelinePath"], minutes)]
        out.append(seg)
    return dict(semanticSegments=out, rawSignals=[], userLocationProfile={"frequentPlaces": []})


BUSAN, DAEGU, JEONJU, POHANG = (129.16, 35.16), (128.60, 35.87), (127.14, 35.82), (129.33, 36.02)
TOWNS = [BUSAN, DAEGU, JEONJU, POHANG, (128.90, 37.75), (126.39, 34.81), (127.66, 34.76)]
INCHEON, HEATHROW, SYDNEY, HONOLULU = (126.44, 37.46), (-0.45, 51.47), (151.18, -33.94), (-157.92, 21.32)
LOS_ANGELES = [(-118.24, 34.05), (-118.49, 34.01), (-118.33, 34.10)]


# how each trip must be drawn
VEHICLES = {"planes": ["plane", "plane", "train"], "geneva": ["train", "train"], "honolulu": ["plane", "plane"]}
# seen on every trip below: the districts that must be coloured in. Rounding a city to 5 km once led to a neighbour
EXPECTED = {
    "busan": {"Haeundae", "Suyeong", "Jung (Busan)", "Saha"},
    "taipei": {"Wanhua", "Xinyi", "Shilin", "Ruifang"},
    "paris": {"19th district", "18th district", "4th district", "7th district"},
}


def seoul(year=2026):
    return Year((126.922, 37.556), (126.978, 37.571), 9, year)


def android():
    y = seoul()
    y.trip(5, 2, 3, [BUSAN, (129.04, 35.10)])
    y.trip(9, 1, 4, [(139.70, 35.69), (139.76, 35.68), (139.80, 35.71)], (INCHEON, (139.78, 35.55), 2))
    return as_android(y.ordinary_days())


def no_trips():
    return seoul().ordinary_days()


def many():
    """24 trips, the first one in the first days of January."""
    y = seoul()
    for i in range(24):
        y.trip(1 + i // 2, 3 if i % 2 == 0 else 17, 2, [TOWNS[i % 7]])
    return y.ordinary_days()


def london():
    y = Year((-0.10, 51.53), (-0.08, 51.51), 0)
    y.trip(2, 10, 3, [(2.35, 48.86), (2.29, 48.86), (2.34, 48.89)], (HEATHROW, (2.55, 49.01), 1.2))
    y.trip(6, 5, 5, [(-9.14, 38.71), (-8.61, 41.15)], (HEATHROW, (-9.13, 38.77), 2.6))
    y.trip(8, 1, 6, [(-3.19, 55.95), (-4.25, 55.86), (-4.22, 57.48)])
    y.trip(10, 10, 8, [(-122.41, 37.78), (-122.48, 37.81), LOS_ANGELES[0]], (HEATHROW, (-122.38, 37.62), 11))
    return y.ordinary_days()


def sydney():
    y = Year((151.20, -33.88), (151.21, -33.86), 10)
    y.trip(1, 20, 3, [(144.96, -37.81), (144.98, -37.86)], (SYDNEY, (144.84, -37.67), 1.5))
    y.trip(4, 10, 6, [(174.76, -36.85), (176.25, -38.14)], (SYDNEY, (174.79, -37.01), 3))
    y.trip(7, 1, 5, [(177.44, -17.80), (178.44, -18.14)], (SYDNEY, (177.45, -17.76), 4))
    y.trip(10, 1, 8, LOS_ANGELES, (SYDNEY, (-118.41, 33.94), 13))
    return y.ordinary_days()


def geneva():
    """Only trains, and a border on every trip."""
    y = Year((6.14, 46.20), (6.15, 46.21), 1)
    y.trip(2, 2, 3, [(4.84, 45.76)])
    y.trip(6, 2, 4, [(11.58, 48.14), (13.04, 47.80)])
    return y.ordinary_days()


def fiji():
    """Small islands on both sides of the date line."""
    y = Year((178.44, -18.14), (178.45, -18.12), 12)
    y.trip(3, 2, 4, [(179.98, -16.8), (-179.97, -16.78), (-179.9, -16.7)])
    y.trip(8, 1, 5, [(-171.77, -13.83), (-172.1, -13.6)], ((177.45, -17.76), (-172.0, -13.83), 2))
    return y.ordinary_days()


def honolulu():
    y = Year((-157.83, 21.29), (-157.86, 21.31), -10)
    y.trip(4, 2, 3, [(-156.47, 20.89), (-156.68, 20.88)], (HONOLULU, (-156.43, 20.9), 0.7))
    y.trip(9, 2, 6, LOS_ANGELES, (HONOLULU, (-118.41, 33.94), 5.5))
    return y.ordinary_days()


def change_planes():
    """A change of planes on the way, and a drive across a continent."""
    y = seoul()
    y.trip(3, 3, 8, [(-0.12, 51.51), (-0.17, 51.5), (-3.19, 55.95)], (INCHEON, HEATHROW, 6, (51.6081, 25.2731)))
    across = [(-122.41, 37.78), LOS_ANGELES[0], (-112.07, 33.45), (-104.99, 39.74), (-87.63, 41.88), (-73.98, 40.75)]
    y.trip(7, 1, 9, across, (INCHEON, (-122.38, 37.62), 11))
    return y.ordinary_days()


def busan():
    """Haeundae, Gwangalli, Jagalchi and Gamcheon are four districts."""
    y = seoul()
    y.trip(5, 2, 4, [(129.160, 35.160), (129.118, 35.154), (129.030, 35.098), (129.0095, 35.097)])
    return y.ordinary_days()


def taipei():
    y = seoul()
    y.trip(5, 2, 4, [(121.500, 25.036), (121.564, 25.034), (121.525, 25.089), (121.845, 25.109)], (INCHEON, (121.233, 25.078), 2.6))
    return y.ordinary_days()


def paris():
    y = Year((-0.10, 51.53), (-0.08, 51.51), 0)
    y.trip(5, 2, 4, [(2.390, 48.891), (2.343, 48.886), (2.355, 48.856), (2.295, 48.858)], (HEATHROW, (2.55, 49.01), 1.2))
    return y.ordinary_days()


def gap():
    """Nothing recorded from April to August."""
    y = seoul()
    y.trip(3, 2, 3, [BUSAN])
    y.trip(11, 2, 3, [(135.50, 34.69), (135.768, 35.01)], (INCHEON, (135.24, 34.435), 1.8))
    return y.ordinary_days(lambda day: not 4 <= day.month <= 8)


def one_month():
    y = seoul()
    y.trip(1, 10, 2, [BUSAN])
    return y.ordinary_days(lambda day: day.month == 1)


def planes():
    """Flights the phone did not call flights: written down as a train ride, or only as points in the air. And one real train."""
    y = seoul()
    jeju, gimpo = (126.493, 33.511), (126.79, 37.558)
    y.trip(3, 3, 3, [(126.56, 33.25)], (gimpo, jeju, 1.1))
    y.trip(6, 2, 3, [(135.50, 34.69), (135.768, 35.01)], (INCHEON, (135.24, 34.435), 1.8))
    y.trip(9, 1, 3, [BUSAN])
    parts = y.ordinary_days()
    for s in parts:
        if s.get("activity", {}).get("topCandidate") == {"type": "flying"}:
            a, b = ([float(v) for v in s["activity"][k][4:].split(",")][::-1] for k in ("start", "end"))
            start, end = (dt.datetime.fromisoformat(s[k]) for k in ("startTime", "endTime"))
            n = 20
            way = [geo((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1)]
            minutes = [str(int((end - start) / HOUR * 60 * i / n)) for i in range(n + 1)]
            if start.month == 3:
                s["activity"]["topCandidate"] = {"type": "in train"}
            else:
                del s["activity"]
                s["timelinePath"] = [{"point": w, "durationMinutesOffsetFromStartTime": m} for w, m in zip(way, minutes)]
    return parts


def new_year():
    """A trip that is not over when the year is."""
    y = seoul()
    y.trip(12, 29, 2, [BUSAN])
    return y.ordinary_days()


def eleven_years():
    """One big file. The last year has only just begun, so the film must be about the year before."""
    parts = []
    for year in range(2016, 2027):
        y = seoul(year)
        y.trip(5, 2, 3, [BUSAN])
        parts += y.ordinary_days()
    return [s for s in parts if s["startTime"] < "2026-02-01"]


YEARS = [
    android,
    no_trips,
    many,
    london,
    sydney,
    geneva,
    fiji,
    honolulu,
    change_planes,
    busan,
    taipei,
    paris,
    gap,
    one_month,
    planes,
    new_year,
    eleven_years,
]


def attempt(year):
    """Record -> trips -> content -> rules in both shapes. Returns (name, passed, what the tools said)."""
    path = f"{OUT}/{year.__name__}"
    with open(f"{path}.json", "w", encoding="utf-8") as f:
        json.dump(year(), f)
    with open(f"{path}-choices.json", "w", encoding="utf-8") as f:
        json.dump({"name": "Rabbit"}, f)
    found, film = f"{path}-found.json", f"{path}.js"
    said, passed = "", True
    for cmd in (
        ["timeline", f"{path}.json", "--out", found],
        ["draft", "--found", found, "--choices", f"{path}-choices.json", "--out", film, "--force"],
        ["check", "--film", film, "--found", found, "--out", f"{path}-phone.jpg"],
        ["check", "--film", film, "--found", found, "--out", f"{path}-pc.jpg", "--wide"],
    ):
        env = {**os.environ, "BASE_ONLY": "1"}
        run = subprocess.run(
            [sys.executable, f"tools/{cmd[0]}.py", *cmd[1:]], capture_output=True, encoding="utf-8", errors="replace", env=env
        )
        if run.returncode:
            passed = False
            said += "\n".join(x for x in (run.stdout + run.stderr).splitlines() if not x.startswith("  ok")) + "\n"
            if cmd[0] != "check":
                break
    if passed and (wanted := EXPECTED.get(year.__name__)):
        with open(film, encoding="utf-8") as f:
            shown = {n for names in re.findall(r'"?gu"?:(\[[^\]]*\])', f.read()) for n in json.loads(names)}
        if missing := wanted - shown:
            passed, said = False, f"visited but not coloured in: {', '.join(sorted(missing))}\n"
    if passed and (wanted := VEHICLES.get(year.__name__)):
        with open(film, encoding="utf-8") as f:
            drawn = ["train" if v == "train" else "plane" for v in re.findall(r'"v":"(\w+)"', f.read())]
        if drawn != wanted:
            passed, said = False, f"drawn as {', '.join(drawn)} instead of {', '.join(wanted)}\n"
    return year.__name__, passed, said


def run(names, at_once):
    known = {y.__name__: y for y in YEARS}
    wrong = [n for n in names if n not in known]
    if wrong:
        raise SystemExit(f"Not one of the years: {', '.join(wrong)}. There are: {', '.join(known)}")
    os.makedirs(OUT, exist_ok=True)
    failed = 0
    with ThreadPoolExecutor(at_once) as pool:
        for name, passed, said in pool.map(attempt, [known[n] for n in names or known]):
            print(f"  {'ok    ' if passed else 'BROKEN'}  {name}\n{said}", end="")
            failed += not passed
    print(f"{failed} of {len(names or known)} years break a rule" if failed else "Every year makes a film that keeps the rules")
    print(f"Look at the pictures in {OUT} too")
    return failed
