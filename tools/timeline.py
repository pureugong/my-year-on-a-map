"""Find a year of trips in a Google Timeline file. Nothing leaves the computer: this script never uses the network.

Usage: uv run film.py trips [file] [--year 2026] [--far 60] [--near 20]
The screen shows only rough positions (two decimals, about 1 km). The result goes to my/trips-found.json."""

import argparse
import collections
import datetime as dt
import json
import math
import os
import re

import common

STAY_MINUTES = 30  # stay this long and you "went there"; anything shorter was passing through
JUMP_KM = 120  # one step longer than this is a flight, or a long ride without points in between
GROUND_SPEED = 350  # km/h; nothing on the ground is faster
FAST = 220  # km/h from door to door; over the sea or from airport to airport this is a plane, whatever the phone calls it
WIDE_SEA_KM = 60  # no bridge or tunnel is this long without land
ENOUGH_DAYS = 120  # a year with this many recorded days is worth a film


# ---------- reading the file ----------


def parse_time(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def parse_point(v):
    """'geo:37.5,126.9' (iPhone) or '37.5°, 126.9°' (Android) -> (latitude, longitude)"""
    if isinstance(v, dict):
        v = v.get("latLng") or v.get("placeLocation") or ""
    m = re.findall(r"-?\d+\.\d+|-?\d+", v if isinstance(v, str) else "")
    return (float(m[0]), float(m[1])) if len(m) >= 2 else None


def dist(a, b):
    """Kilometres between two (latitude, longitude) points."""
    return common.km((a[1], a[0]), (b[1], b[0]))


def lonlat(g):
    return [round(g[1], 2), round(g[0], 2)]


def hours(a, b):
    return (b - a).total_seconds() / 3600


class Land:
    """Where the sea is, from the world map that comes with the project."""

    def __init__(self):
        from shapely import Polygon, prepare, union_all
        from shapely.geometry import Point

        with open(common.ROOT + "/film/maps/world.js", encoding="utf-8") as f:
            line = next(x for x in f if x.startswith("const W50="))
        world = json.loads(line[line.index("{") : line.rindex("}") + 1])
        (kx, ky), (x0, y0) = world["transform"]["scale"], world["transform"]["translate"]
        lines = []
        for arc in world["arcs"]:
            x = y = 0
            lines.append([])
            for dx, dy in arc:
                x, y = x + dx, y + dy
                lines[-1].append((x * kx + x0, y * ky + y0))
        rings = []
        for g in world["objects"]["countries"]["geometries"]:
            for shape in [g["arcs"]] if g["type"] == "Polygon" else g.get("arcs", []):
                rings.append([p for i in shape[0] for p in (lines[i] if i >= 0 else lines[~i][::-1])])
        self.point, self.shape = Point, union_all([Polygon(r).buffer(0) for r in rings if len(r) > 3])
        prepare(self.shape)

    def widest_sea(self, a, b):
        """Kilometres of the longest stretch without land on the straight line between two (latitude, longitude) points."""
        far = dist(a, b)
        n = max(2, round(far / 5))
        east = (b[1] - a[1] + 180) % 360 - 180  # the short way over the date line
        longest = now = 0
        for i in range(n + 1):
            lon, lat = (a[1] + east * i / n + 180) % 360 - 180, a[0] + (b[0] - a[0]) * i / n
            now = 0 if self.shape.contains(self.point(lon, lat)) else now + 1
            longest = max(longest, now)
        return longest * far / n


class Record:
    """Everything the file knows: points in time, the recorded path, visits and rides."""

    airports, land = (), None

    def __init__(self, path):
        raw = common.read_json(path)
        # iPhone writes a plain list, Android puts the same things under semanticSegments
        segments = raw if isinstance(raw, list) else raw.get("semanticSegments", []) if isinstance(raw, dict) else []
        self.points, self.path, self.visits, self.rides = [], [], [], []
        for s in segments:
            try:
                start, end = parse_time(s["startTime"]), parse_time(s["endTime"])
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
            if "timelinePath" in s:
                for q in s["timelinePath"]:
                    if "time" in q:
                        t = parse_time(q["time"])
                    else:
                        t = start + dt.timedelta(minutes=float(q["durationMinutesOffsetFromStartTime"]))
                    self.path.append((t, parse_point(q["point"])))
                    self.points.append(self.path[-1])
            elif "visit" in s:
                g = parse_point(s["visit"].get("topCandidate", {}).get("placeLocation"))
                self.points += [(start, g), (end, g)]
                if g:
                    self.visits.append((start, end, g))
            elif "activity" in s:
                a, b = parse_point(s["activity"].get("start")), parse_point(s["activity"].get("end"))
                self.points += [(start, a), (end, b)]
                kind = str((s["activity"].get("topCandidate") or {}).get("type", "")).upper()
                if a and b and kind and "UNKNOWN" not in kind:
                    self.rides.append((start, end, "FLYING" in kind or self.surely_flown((start, a), (end, b)), dist(a, b)))
        # phones often call a flight a train or a car ride, or write down nothing but points in the air
        self.rides += [(a[0], b[0], True, dist(a[1], b[1])) for a, b in fast_stretches(self.points)]
        # some phones keep recording in the air; those points are part of one flight
        air = [(a, b) for a, b, flying, far in self.rides if flying and far > JUMP_KM]
        self.points = [p for p in self.points if not any(a < p[0] < b for a, b in air)]
        self.path = [p for p in self.path if not any(a < p[0] < b for a, b in air)]
        # count days in the time zone used most, not in the zone of the computer
        offsets = collections.Counter(t.utcoffset() for t, _ in self.points if t.utcoffset()).most_common(1)
        self.tz = dt.timezone(offsets[0][0]) if offsets else dt.UTC
        self.points = sorted((t.astimezone(self.tz), g) for t, g in self.points if g)
        self.path = sorted((t.astimezone(self.tz), g) for t, g in self.path if g)

    def is_flight(self, p, q):
        """Was this long step between two points a flight? What the phone wrote down decides, then the speed, then the map."""
        whole = max(1, (q[0] - p[0]).total_seconds())
        air = ground = 0
        for a, b, flying, _ in self.rides:
            both = (min(b, q[0]) - max(a, p[0])).total_seconds()
            if both > 0:
                air, ground = air + both * flying, ground + both * (not flying)
        if air > 0.1 * whole or self.surely_flown(p, q):
            return True
        return ground < 0.3 * whole and (self.by_airport(p[1]) and self.by_airport(q[1]) or self.over_sea(p[1], q[1]))

    def surely_flown(self, p, q):
        """Too fast for the ground, or as fast as only a plane is over the sea or from airport to airport."""
        far = dist(p[1], q[1])
        speed = far / max(1 / 60, hours(p[0], q[0]))
        if far <= JUMP_KM or speed <= FAST:
            return False
        return speed > GROUND_SPEED or self.by_airport(p[1], 6) and self.by_airport(q[1], 6) or self.over_sea(p[1], q[1])

    def over_sea(self, a, b):
        self.land = self.land or Land()
        return self.land.widest_sea(a, b) > WIDE_SEA_KM

    def by_airport(self, g, reach=30):
        if not self.airports:
            self.airports = [(a[4], a[3]) for a in common.read_json(common.ROOT + "/film/data/places.json")["airports"]]
        return any(abs(a[0] - g[0]) < 0.3 and dist(a, g) < reach for a in self.airports)

    def best_year(self):
        """The latest year that is recorded well enough. It does not depend on today's date."""
        days = collections.Counter(d.year for d in {t.date() for t, _ in self.points})
        full = [y for y, n in days.items() if n >= ENOUGH_DAYS]
        return max(full) if full else max(days, key=lambda y: (days[y], y))


def fast_stretches(points):
    """Pairs of points between which only a plane is fast enough, although points were recorded in the air.

    Measured over five minutes or more: phones cut times to the minute, so single steps say little. The climb and the
    descent, at more than FAST, belong to it. One wrong point far away does not count: it leads nowhere."""

    def fast(a, b):
        return dist(a[1], b[1]) > FAST * hours(a[0], b[0])

    points, coarse = sorted((p for p in points if p[1]), key=lambda p: p[0]), []
    for p in points:
        if not coarse or hours(coarse[-1][0], p[0]) >= 1 / 12:
            coarse.append(p)
    out, i = [], 0
    while i < len(coarse) - 1:
        j = i
        while j < len(coarse) - 1 and fast(coarse[j], coarse[j + 1]):
            j += 1
        a, b = coarse[i], coarse[j]
        far = dist(a[1], b[1])
        if j - i > 1 and far > JUMP_KM and far > GROUND_SPEED * hours(a[0], b[0]):
            out.append((a, b))
        i = max(j, i + 1)
    return out


# ---------- districts and time spent ----------


class Districts:
    def __init__(self):
        from shapely import STRtree
        from shapely.geometry import Point, shape

        self.point = Point
        rows = [(city, i["n"], shape(i["g"])) for city, pack in common.read_areas().items() for i in pack["list"]]
        self.names, self.shapes = [r[:2] for r in rows], [r[2] for r in rows]
        self.tree = STRtree(self.shapes)
        self.known = {}

    def find(self, g):
        """(city, district) that contains this spot, or (None, None)."""
        if g not in self.known:
            spot = self.point(g[1], g[0])
            inside = sorted(i for i in self.tree.query(spot) if self.shapes[i].contains(spot))
            if not inside and self.shapes:  # on the beach: the borders are simplified, so look 300 metres around
                nearest = int(self.tree.nearest(spot))
                inside = [nearest] if self.shapes[nearest].distance(spot) < 0.003 else []
            self.known[g] = self.names[inside[0]] if inside else (None, None)
        return self.known[g]

    def name(self, g):
        return self.find(g)[1]


def cell(g):
    """About a 5 km square, as (longitude, latitude)."""
    return (round(g[1] * 20) / 20, round(g[0] * 20) / 20)


def minutes_by(points, visits, area):
    """Minutes spent in each area.

    Counts the time Google wrote down as a visit, and time spent moving at walking speed inside the area.
    Time spent driving or riding through does not count. Overlaps count once."""
    first, last = points[0][0], points[-1][0]
    spans = collections.defaultdict(list)
    for a, b, g in visits:
        a, b = max(a, first), min(b, last)
        if a < b and area(g):
            spans[area(g)].append((a, b))
    for (a, g), (b, h) in zip(points, points[1:]):
        s = (b - a).total_seconds()
        if 0 < s <= 1800 and area(g) and area(g) == area(h) and dist(g, h) / (s / 3600) < 6:
            spans[area(g)].append((a, b))
    out = {}
    for name, v in spans.items():
        total, end = 0, None
        for a, b in sorted(v):
            if end is None or a > end:
                total += (b - a).total_seconds()
                end = b
            elif b > end:
                total += (b - end).total_seconds()
                end = b
        out[name] = round(total / 60)
    return out


def order_of(points, area):
    """Districts in the order they were entered."""
    out = []
    for _, g in points:
        n = area(g)
        if n and (not out or out[-1] != n):
            out.append(n)
    return out


# ---------- trips ----------


def find_trips(points, home, far):
    """Stretches farther than `far` km from home. Gaps shorter than a day belong to the same trip. Same-day returns are not trips."""
    trips, current = [], []
    for t, g in points:
        if dist(home, g) > far:
            current.append((t, g))
        elif current:
            trips.append(current)
            current = []
    if current:
        trips.append(current)
    joined = []
    for c in trips:
        if joined and (c[0][0] - joined[-1][-1][0]).total_seconds() < 86400:
            joined[-1] += c
        else:
            joined.append(c)
    return [c for c in joined if c[0][0].date() != c[-1][0].date()]


class Neighbours:
    """Looks up the points just before and just after a trip."""

    def __init__(self, points, record):
        self.points, self.first, self.last, self.is_flight = points, {}, {}, record.is_flight
        for i, p in enumerate(points):
            self.last[p] = i
            self.first.setdefault(p, i)

    def jumps(self, trip):
        """Every step longer than JUMP_KM, from the last point before leaving to the first point after coming back."""
        i, j = self.first[trip[0]], self.last[trip[-1]]
        q = self.points[max(0, i - 1) : j + 2]
        return [
            {
                "from": lonlat(a[1]),
                "to": lonlat(b[1]),
                "start": a[0].isoformat(),
                "end": b[0].isoformat(),
                "fly": bool(self.is_flight(a, b)),
            }
            for a, b in zip(q, q[1:])
            if dist(a[1], b[1]) > JUMP_KM
        ]

    def ends(self, trip):
        """When the trip really began and ended, including the flights at both ends."""
        i, j = self.first[trip[0]], self.last[trip[-1]]
        a, b = trip[0], trip[-1]
        if i and dist(self.points[i - 1][1], a[1]) > JUMP_KM:
            a = self.points[i - 1]
        if j + 1 < len(self.points) and dist(self.points[j + 1][1], b[1]) > JUMP_KM:
            b = self.points[j + 1]
        # a gap over twenty hours means the flight time is unknown
        start = a[0] if (trip[0][0] - a[0]).total_seconds() < 72000 else trip[0][0]
        end = b[0] if (b[0] - trip[-1][0]).total_seconds() < 72000 else trip[-1][0]
        return start, end


def describe_trip(trip, near, home, visits, districts):
    start, end = near.ends(trip)
    farthest = max(trip, key=lambda p: dist(home, p[1]))[1]
    minutes = minutes_by(trip, visits, districts.name)
    path = []
    for _, g in trip:
        if not path or path[-1] != lonlat(g):
            path.append(lonlat(g))
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "far_km": round(dist(home, farthest)),
        "far_at": lonlat(farthest),
        "areas": [n for n in order_of(trip, districts.name) if minutes.get(n, 0) >= STAY_MINUTES],
        "minutes": minutes,
        "stays": [[*k, v] for k, v in minutes_by(trip, visits, cell).items() if v >= 10],
        "path": path,
        "hops": near.jumps(trip),
    }


def find_day_trips(points, trips, base, near_km, visits, is_flight):
    """Days spent farther than usual, for over an hour. The days around a trip are left out (that is the way to the airport)."""
    by_day = collections.defaultdict(list)
    for t, g in points:
        by_day[t.date()].append((t, g))
    one = dt.timedelta(days=1)
    away = [(c[0][0].date() - one, c[-1][0].date() + one) for c in trips]
    reach = {d: max(dist(base, g) for _, g in v) for d, v in by_day.items() if not any(a <= d <= b for a, b in away)}
    ordered = sorted(reach.values())
    usual = ordered[int(len(ordered) * 0.9)] if ordered else 0
    near_km = near_km or max(20.0, 3 * usual)
    out, too_short = [], []

    def flew(day):
        return any(dist(a[1], b[1]) > JUMP_KM and is_flight(a, b) for a, b in zip(day, day[1:]))

    for d in sorted(reach):
        q = [(t, g) for t, g in by_day[d] if dist(base, g) > near_km]
        h = hours(q[0][0], q[-1][0]) if q else 0
        if h < 1:
            if q:
                too_short.append((d, reach[d], h * 60))
            continue
        at = max(q, key=lambda p: dist(base, p[1]))[1]
        stays = [[*k, v] for k, v in minutes_by(q, visits, cell).items() if v >= 10]
        out.append({"date": str(d), "km": round(reach[d]), "at": lonlat(at), "hours": round(h, 1), "stays": stays, "fly": flew(by_day[d])})
    return out, too_short, usual, near_km


def find_cities(points, when, districts, visits, ports):
    """Places worth a close-up: over three hours and three different spots within about 25 km, and a stay, not only passing through.

    A few hours at an airport that was flown to or from (`ports`) are no stay."""
    groups = collections.defaultdict(list)
    for t, g in points:
        groups[next((k for k in groups if dist(k, g) < 25), g)].append((t, g))
    out = []
    for k, v in groups.items():
        inside = [x for x in visits if dist(k, x[2]) < 25]
        stays = [m for c, m in minutes_by(v, inside, cell).items() if m >= 600 or all(dist(c[::-1], p) > 6 for p in ports)]
        h = sum(min(6, hours(a[0], b[0])) for a, b in zip(v, v[1:]))
        n = len({(round(g[0], 2), round(g[1], 2)) for _, g in v})
        if h >= 3 and n >= 3 and max(stays, default=0) >= STAY_MINUTES:
            packs = collections.Counter(districts.find(g)[0] for _, g in v).most_common()
            lat, lon = (sorted(g[i] for _, g in v)[len(v) // 2] for i in (0, 1))
            pack = next((c for c, _ in packs if c), None)
            out.append(
                {"when": when, "lat": round(lat * 20) / 20, "lon": round(lon * 20) / 20, "hours": round(h), "spots": n, "areas": pack}
            )
    return out


def ground_distance(points, path, is_flight):
    """Kilometres on land and sea, day by day.

    Joins only the recorded path, one point every minute or so. Mixing in visits would bounce between two records and
    inflate the number, so visits help only on days without a path. Leaves out jitter (under 0.5 km), flights and impossible speeds.
    A long train ride without points in between counts as a straight line."""
    per_day = collections.Counter(t.date() for t, _ in path)
    track = sorted([p for p in path if per_day[p[0].date()] > 1] + [p for p in points if per_day[p[0].date()] < 2])
    out = collections.Counter()
    last = track[0]
    for p in track[1:]:
        x, h = dist(last[1], p[1]), hours(last[0], p[0])
        if x < 0.5:
            continue
        if x <= GROUND_SPEED * max(h, 1 / 60) and (x <= JUMP_KM or not is_flight(last, p)):
            out[f"{p[0]:%m-%d}"] += x
        last = p
    return {k: round(v, 1) for k, v in sorted(out.items())}


# ---------- the whole thing ----------


def report(found, record, too_short, gaps):
    p = print
    p(
        f"Year {found['year']}. Most time was spent around latitude, longitude {found['home']} (rounded to about 10 km). Dates in {record.tz}.\n"
    )
    p(f"Trips (more than {found['far_km']:.0f} km from home, with a night away)")
    for t in found["trips"]:
        a, b = (dt.datetime.fromisoformat(t[k]) for k in ("start", "end"))
        p(f"  {a:%b %d} to {b:%b %d}  up to {t['far_km']:,} km away, near longitude, latitude {t['far_at']}")
        stayed = sorted(((v, n) for n, v in t["minutes"].items() if v >= STAY_MINUTES), reverse=True)
        passed = [n for n, v in t["minutes"].items() if v < STAY_MINUTES]
        if stayed:
            p("      stayed (minutes):", ", ".join(f"{n} {v}" for v, n in stayed))
            p("      only passed through:", ", ".join(passed[:20]) or "none")
    if not found["trips"]:
        p("  none")
    p(f"\nDay trips (more than {found['near_km']} km from home for over an hour; nine days out of ten stay within {found['usual_km']} km)")
    for d in found["days"]:
        p(f"  {dt.date.fromisoformat(d['date']):%b %d}  up to {d['km']} km away, near longitude, latitude {d['at']}, {d['hours']} hours")
    for d, far, minutes in too_short:
        p(f"  {d:%b %d}  up to {far:.0f} km away but only {minutes:.0f} minutes, left out")
    if not found["days"]:
        p("  none")
    p("\nCities with enough stops for a close-up")
    for c in found["cities"]:
        ready = f"map ready ({c['areas']})" if c["areas"] else "no district map: the film shows its name and the route"
        p(f"  {c['when']:<11} latitude, longitude {c['lat']:.2f},{c['lon']:.2f}  {c['spots']} spots  {ready}")
    p(f"\nAbout {math.fsum(found['ground'].values()):,.0f} km on land and sea, from the recorded points.")
    empty = ", ".join(f"{a:%b %d} to {b:%b %d}" for a, b in gaps)
    p("Three days or more without any record (a trip may be missing here):", empty or "none")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--year", type=int, help="default: the latest well recorded year in the file")
    ap.add_argument("--far", type=float, default=60.0, help="a trip starts this many km from home")
    ap.add_argument("--near", type=float, default=0.0, help="a day trip starts this many km from home (default: 3 times the usual day)")
    ap.add_argument("--out", default="my/trips-found.json")
    a = ap.parse_args()
    if a.file:
        a.file = os.path.abspath(a.file)
    os.chdir(common.ROOT)
    file = a.file or common.find_timeline()
    if not file:
        raise SystemExit(common.why_no_timeline())

    record = Record(file)
    if not record.points:
        raise SystemExit(
            f"{file} has no trips and visits that can be read. It has to be the Timeline export from the phone, "
            "not a file from Google Takeout. How to get it: docs/200-guide/201-export-your-timeline.md"
        )
    year = a.year or record.best_year()
    points = [p for p in record.points if p[0].year == year]
    path = [p for p in record.path if p[0].year == year]
    if not points:
        years = sorted({t.year for t, _ in record.points})
        raise SystemExit(f"Nothing recorded in {year}. Years in this file: {', '.join(map(str, years))}")

    # home = where the most time was spent. The exact spot is used for distances only and is never printed or saved
    rough, fine = collections.Counter(), collections.defaultdict(list)
    for start, end, g in record.visits:
        if start.year == year:
            seconds = (end - start).total_seconds()
            rough[(round(g[0], 1), round(g[1], 1))] += seconds
            fine[(round(g[0], 2), round(g[1], 2))].append((seconds, g))
    first = points[0][1]
    home = rough.most_common(1)[0][0] if rough else (round(first[0], 1), round(first[1], 1))
    base = max(fine.values(), key=lambda v: sum(s for s, _ in v))[0][1] if fine else home

    districts = Districts()
    trips = find_trips(points, home, a.far)
    near = Neighbours(points, record)
    around = [p for p in points if dist(home, p[1]) <= a.far]
    days, too_short, usual, near_km = find_day_trips(points, trips, base, a.near, record.visits, record.is_flight)
    ports = {tuple(h[k][::-1]) for c in trips for h in near.jumps(c) if h["fly"] for k in ("from", "to")}
    cities = find_cities(around, "home", districts, record.visits, ports)
    for c in trips:
        cities += find_cities(c, f"{near.ends(c)[0]:%Y-%m-%d}", districts, record.visits, ports)
    by_month = {m: [p for p in around if p[0].month == m] for m in range(1, 13)}
    found = {
        "year": year,
        "home": home,
        "far_km": a.far,
        "usual_km": round(usual),
        "near_km": round(near_km),
        "ground": ground_distance(points, path, record.is_flight),
        "near_minutes": {m: minutes_by(v, record.visits, districts.name) for m, v in by_month.items() if v},
        "near_stays": {
            m: [[*k, x] for k, x in sorted(minutes_by(v, record.visits, cell).items()) if x >= 30] for m, v in by_month.items() if v
        },
        "cities": cities,
        "days": days,
        "trips": [describe_trip(c, near, home, record.visits, districts) for c in trips],
    }
    gaps = [(p[0], q[0]) for p, q in zip(points, points[1:]) if (q[0] - p[0]).days >= 3]
    report(found, record, too_short, gaps)
    common.write_json(a.out, found, indent=1)
    print(f"\nSaved to {a.out}")


if __name__ == "__main__":
    main()
