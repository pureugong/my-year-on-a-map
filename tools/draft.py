"""Turn the trips that were found into the film's content file (my/film.js).

Pure calculation: no randomness, no internet, no today's date. The same record always gives the same file, letter by letter.
Do not edit the result. Write what you want changed in my/choices.json and run again (docs/300-reference/301-choices.md)."""

import argparse
import collections
import datetime as dt
import json
import math
import os
import re

import common
from common import km
from words import Words

MARK = "// Written by tools/draft.py"
RAD = math.pi / 180
MUSIC_SECONDS = 73.2  # the music in the repo is this long; the film is fitted to it, and only repeats it when there are many trips
LAYOVER_HOURS = 18  # two flights closer together than this are one journey with a change of planes
SQUEEZE = 0.72  # trips never play faster than this
LOCAL_RIDES = [["train", "bus", "taxi"], ["bus", "taxi", "metro"], ["taxi", "metro", "bus"]]
NEIGHBOURS = {"JP": ["KR", "KP"], "KR": ["KP", "JP"], "US": ["CA", "MX"], "CN": ["KR", "KP", "JP", "MN"]}  # drawn around home
CHOICES = {"vehicle", "language", "name", "opening", "outro", "outroLines", "units", "rename", "places", "hide", "skip"}
VEHICLES = ("plane", "paperplane", "train", "bus", "taxi", "ferry")
OPENINGS = ("fly", "roll", "draw", "orbit")


# ---------- shapes and cameras ----------


def beside(p, q):
    """p written so that its longitude is next to q's, even across the date line (181 instead of -179)."""
    return [round(p[0] + 360 * round((q[0] - p[0]) / 360), 6), p[1]]


def fit(points, width=780, height=720, low=9000, high=600000):
    """Centre and zoom that bring all points onto the screen."""
    points = [beside(p, points[0]) for p in points]
    x, y = [p[0] for p in points], [p[1] for p in points]
    c = [(min(x) + max(x)) / 2, (min(y) + max(y)) / 2]
    dx = max(1e-4, (max(x) - min(x)) * math.cos(c[1] * RAD) * RAD)
    dy = max(1e-4, (max(y) - min(y)) * RAD)
    return [round(c[0], 3), round(c[1], 3)], int(round(max(low, min(high, width / dx, height / dy)), -2))


def arc(a, b, side):
    """A gently bent flight path. The way there and the way back bend to different sides."""

    def vector(p):
        return [math.cos(p[1] * RAD) * math.cos(p[0] * RAD), math.cos(p[1] * RAD) * math.sin(p[0] * RAD), math.sin(p[1] * RAD)]

    p, q = vector(a), vector(b)
    w = math.acos(max(-1, min(1, sum(i * j for i, j in zip(p, q)))))
    if w < 1e-6:
        return [a, b]
    normal = [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]]
    length = math.hypot(*normal) or 1
    steps = 12 if w > 1 else 6
    out = []
    for i in range(steps + 1):
        u = i / steps
        s, t = math.sin((1 - u) * w) / math.sin(w), math.sin(u * w) / math.sin(w)
        bend = side * min(0.09, 0.11 * w) * math.sin(math.pi * u)
        x = [s * i_ + t * j + bend * z / length for i_, j, z in zip(p, q, normal)]
        out.append([round(math.atan2(x[1], x[0]) / RAD, 3), round(math.asin(x[2] / math.hypot(*x)) / RAD, 3)])
    out[0], out[-1] = [round(z, 3) for z in a], [round(z, 3) for z in b]
    return out


def arcs(stops):
    """The flight path through every airport, one arc for each flight."""
    out = [stops[0]]
    for a, b in zip(stops, stops[1:]):
        out = out[:-1] + arc(a, b, 1)
    return out


def thin(points, tolerance):
    """Keep only the big bends of a path."""
    if len(points) < 3:
        return points
    k = math.cos(points[0][1] * RAD)
    (ax, ay), (bx, by) = points[0], points[-1]
    dx, dy = (bx - ax) * k, by - ay
    length = math.hypot(dx, dy)

    def off(x, y):
        u = max(0, min(1, ((x - ax) * k * dx + (y - ay) * dy) / (length * length))) if length > 1e-9 else 0
        return math.hypot((x - ax) * k - u * dx, y - ay - u * dy)

    d = [off(x, y) for x, y in points[1:-1]]
    i = max(range(len(d)), key=lambda j: (round(d[j], 6), -j)) + 1
    if d[i - 1] > tolerance:
        return thin(points[: i + 1], tolerance)[:-1] + thin(points[i:], tolerance)
    return [points[0], points[-1]]


def dense(points, n=8):
    """Fill in points so the bends survive when the screen smooths the line."""
    out = []
    for a, b in zip(points, points[1:]):
        out += [[round(a[0] + (b[0] - a[0]) * i / n, 3), round(a[1] + (b[1] - a[1]) * i / n, 3)] for i in range(n)]
    return out + [points[-1]]


def label_sides(places, centre):
    """Labels sit below the dot, or above when another place is right underneath."""
    out = []
    for name, p in places:
        crowded = any(q is not p and abs(q[0] - p[0]) < 0.35 and 0 < p[1] - q[1] < 0.25 for _, q in places)
        out.append([name, p, -1 if crowded else 1])
    return out


def minutes_of(trip, district):
    return trip["minutes"].get(district, 0)


def month_day(s):
    return [int(s[5:7]), int(s[8:10])]


# ---------- names ----------


class Place:
    """A named spot. `name` is already in the film's language."""

    def __init__(self, name, lon, lat, country, region="", known=True):
        self.name, self.at, self.country, self.region, self.known = name, [lon, lat], country, region, known


class Atlas:
    """City, airport and district names, with the changes written in choices.json."""

    def __init__(self, words, choices):
        data = common.read_json("film/data/places.json")
        self.cities, self.airports, self.country_id = data["places"], data["airports"], data["countries"]
        self.near = {}
        self.korean = words.language == "ko"
        self.words = words
        self.rename = choices.get("rename", {})
        self.own = [([float(v) for v in k.split(",")][::-1], name) for k, name in choices.get("places", {}).items()]
        self.areas = common.read_areas()
        self.centre = {city: {i["n"]: i["c"] for i in pack["list"]} for city, pack in self.areas.items()}
        self.labels = {city: {i["n"]: self.district_label(i) for i in pack["list"]} for city, pack in self.areas.items()}
        self.hidden = set(choices.get("hide", []))
        self.notes = []

    def district_label(self, item):
        return self.renamed((item.get("ko") if self.korean else None) or item.get("l") or item["n"])

    def renamed(self, name):
        return self.rename.get(name, name)

    def city_name(self, pack):
        """Name of a built-in close-up city. Downloaded ones are named after where you stayed."""
        p = self.areas[pack]
        return None if p.get("own") else p["name"][1 if self.korean else 0]

    def as_place(self, c):
        en, ko, lon, lat, _, country, region_en, region_ko = c
        return Place((ko if self.korean and ko else en), lon, lat, country, region_ko if self.korean else region_en, bool(ko))

    def country(self, p):
        key = (round(p[0], 1), round(p[1], 1))
        if key not in self.near:
            self.near[key] = min(self.cities, key=lambda c: (round(km(p, c[2:4])), c[0]))[5]
        return self.near[key]

    def countries_around(self, p, reach=150):
        """Neighbours that can be seen in a close-up. Without them their land would look like sea."""
        return {c[5] for c in self.cities if abs(c[3] - p[1]) < 1.5 and km(p, c[2:4]) < reach and c[5] in self.country_id}

    def place(self, p, reach=25):
        """What to call this spot. Nearer wins, and so does bigger and better known."""
        for at, name in self.own:
            if km(p, at) < 8:
                return Place(name, *p, self.country(p))
        best = None
        for c in self.cities:
            if abs(c[3] - p[1]) < 0.6 and abs(c[2] - p[0]) < 1:
                d = km(p, c[2:4])
                if d < reach:
                    score = d / (1 + math.log10(max(c[4], 15000) / 15000)) * (1 if c[1] else 3)
                    key = (round(score, 3), c[1] or c[0])
                    if best is None or key < best[0]:
                        best = (key, c)
        return self.as_place(best[1]) if best else None

    def neighbours(self, centre, zoom, taken, n=8):
        """Towns around a city without a district map, so its close-up is not an empty field: the biggest ones that fit on screen."""

        def pixels(p, q):
            return km(p, q) / 6371 * zoom

        found, spots, names = [], [p for _, p in taken], {n for n, _ in taken}
        for c in sorted(self.cities, key=lambda c: (-c[4], c[0])):
            if abs(c[3] - centre[1]) < 1.5 and pixels(centre, c[2:4]) < 560 and all(pixels(c[2:4], q) > 120 for q in spots):
                name = self.renamed(self.as_place(c).name)
                if name in self.hidden or name in names or (self.korean and not c[1]):
                    continue
                spots.append(c[2:4])
                names.add(name)
                found.append([name, beside(c[2:4], centre)])
                if len(found) == n:
                    break
        return found

    def airport(self, p, same=None):
        """The nearest airport. If the one used on the way out is close, assume it was used on the way back too."""
        if same and km(p, same[3:5]) < 45:
            return same
        near = (a for a in self.airports if abs(a[4] - p[1]) < 1 and km(p, a[3:5]) < 100)
        return min(near, key=lambda a: (round(km(p, a[3:5]), 1), a[0]), default=None)

    def airport_name(self, a):
        return self.renamed((a[2] or a[0] + "공항") if self.korean else a[1])

    def is_hidden(self, pack, district):
        return district in self.hidden or self.labels[pack][district] in self.hidden

    def packs_near(self, p):
        """District names repeat between cities, so look only at close-up maps near this spot."""
        return [k for k, c in self.centre.items() if min(km(p, q) for q in c.values()) < 60]

    def stops(self, stays, n=5):
        """Names of the places with at least 30 minutes, longest first: (name, [lon, lat], minutes)."""
        minutes, at = collections.defaultdict(float), {}
        for x, y, m in sorted(stays, key=lambda s: (-s[2], s[0], s[1])):
            p = self.place([x, y])
            if not p:
                if m >= 60:
                    self.notes.append(f"no name for latitude,longitude {y},{x} ({m} minutes). Name it under places in choices.json")
                continue
            if self.korean and not re.search("[가-힣]", p.name):
                self.notes.append(f"no Korean name for {p.name}. Give one under rename in choices.json")
            if p.name not in self.hidden:
                minutes[p.name] += m
                at.setdefault(p.name, [round(x, 2), round(y, 2)])
        ranked = [
            k for k, m in sorted(minutes.items(), key=lambda t: (-t[1], at[t[0]])) if m >= 30
        ]  # not by name: that differs by language
        apart = []
        for k in ranked:
            if all(km(at[k], at[j]) > 6 for j in apart):
                apart.append(k)
        return [(self.renamed(k), at[k], minutes[k]) for k in apart[:n]]


# ---------- scenes ----------


class Draft:
    def __init__(self, found, choices):
        self.found, self.choices = found, choices
        self.words = Words(choices.get("language", "en"))
        self.atlas = Atlas(self.words, choices)
        self.skip = choices.get("skip", {})
        lat, lon = found["home"]
        home = self.atlas.place([lon, lat], 40) or Place(self.words.say("somewhere"), lon, lat, self.atlas.country([lon, lat]))
        visited = {n for v in found["near_minutes"].values() for n in v}
        self.home_pack = next((k for k in self.atlas.packs_near([lon, lat]) if any(n in self.atlas.centre[k] for n in visited)), None)
        middle = self.atlas.centre[self.home_pack].values() if self.home_pack else ()
        middle = [sum(c[i] for c in middle) / len(middle) for i in (0, 1)] if middle else [lon, lat]
        if self.home_pack and self.atlas.city_name(self.home_pack) and km(middle, [lon, lat]) < 30:
            # living in a district of Seoul means "from Seoul"
            english = self.atlas.areas[self.home_pack]["name"][0]
            home = self.atlas.as_place(min((c for c in self.atlas.cities if c[0] == english), key=lambda c: km(c[2:4], middle)))
            home.name = self.atlas.city_name(self.home_pack)
        self.home_country = home.country
        self.home = [round(home.at[0], 2), round(home.at[1], 2)]
        self.home_name = self.atlas.renamed(home.name)
        self.near_countries, self.countries = {home.country} | self.atlas.countries_around(self.home), {home.country}
        self.visits = collections.Counter()

    def trip(self, t, number):
        """One trip with a night away."""
        atlas, words = self.atlas, self.words
        a, b = month_day(t["start"]), month_day(t["end"])
        date = f"{a[0]}/{a[1]}"
        out, more, back = self.flights(t)
        flew = bool(out or back)
        ports = [p for h in t["hops"] if h["fly"] for p in (h["from"], h["to"])]

        def waiting(stay):
            """A few hours at an airport are not a stop."""
            return stay[2] < 600 and any(km(stay[:2], p) < 6 for p in ports)

        flagged = [c for c in self.found["cities"] if c["when"] == t["start"][:10] and not c["areas"]]
        real = [s for s in t["stays"] if not waiting(s)]
        stops = atlas.stops(real, 5 + len(flagged))
        for c in flagged:  # a place that has no name in the list still gets its close-up, named after the nearest town
            p = [c["lon"], c["lat"]]
            if all(km(p, s[1]) > 25 for s in stops):
                town = atlas.place(p, 100)
                town = atlas.renamed(town.name) if town else words.say("somewhere")
                near = [s for s in real if km(s[:2], p) < 25]
                if near and town not in atlas.hidden:
                    longest = max(near, key=lambda s: (s[2], s[0]))
                    stops.append((town, longest[:2], sum(s[2] for s in near)))
        gate = out[-1] if out else back[0] if back else None
        at = gate[3:5] if gate else t["far_at"]
        around = atlas.place(at, 60) or Place(words.say("somewhere"), *t["far_at"], atlas.country(t["far_at"]))
        far = km(self.home, at) > 6000
        flew_far = flew or more > km(self.home, at) / 2  # the first airport was far from home, or has no name
        plane = "plane" if far or number % 2 == 0 else "paperplane"
        slept = {atlas.country(s[:2]) for s in real if s[2] >= 120} or {around.country}
        seen = slept | atlas.countries_around(at)
        for _, p, _ in stops:
            seen |= atlas.countries_around(p)
        self.countries |= slept
        if not far:
            self.near_countries |= seen

        # districts to colour in, in the order they were visited
        minutes = {n: m for n, m in t["minutes"].items() if m >= 30}
        pack, order = None, []
        packs = [k for k in atlas.centre if any(n in atlas.centre[k] for n in minutes)]
        if packs:
            pack = max(packs, key=lambda k: (sum(m for n, m in minutes.items() if n in atlas.centre[k]), k))
            centre = atlas.centre[pack]
            order = [n for n in t["areas"] if n in centre and n in minutes and not atlas.is_hidden(pack, n)]
            order = [n for n in order if atlas.labels[pack][n] != self.home_name]
            if flew:  # the airport's own district is not a sight
                order = [n for n in order if not ((km(centre[n], gate[3:5]) < 6 and minutes[n] < 600) or "Airport" in n)]

        spread = fit([s[1] for s in stops], 720, 640, 100, 90000)[1] if len(stops) > 1 else 90000
        legs = self.legs(t, stops, minutes, pack, gate, flagged) if order or (flagged and spread < 14000) else []
        name = atlas.city_name(pack) if order else None
        built_in = bool(name)
        if not name:
            name = max(stops, key=lambda s: s[2])[0] if stops else atlas.renamed(around.name)
        if (not order or len(legs) > 1) and not built_in and len(stops) >= 3 and max(km(x[1], y[1]) for x in stops for y in stops) > 25:
            # travelled widely: name the region instead of one town
            regions = collections.Counter(z.region for x in stops if (z := atlas.place(x[1])) and z.region).most_common(1)
            if regions and regions[0][1] * 2 > len(stops):
                name = regions[0][0]
        name = atlas.rename.get(date, atlas.renamed(name))
        self.visits[name] += 1

        there = [a[3:5] for a in out] or [a[3:5] for a in reversed(back)] or [self.home, t["far_at"]]
        home = [a[3:5] for a in back] or there[::-1]
        middle, zoom = fit([self.home, at], 620, 560, 1500, 6500)
        q = {
            "k": words.trip_number(number),
            "n": words.visit(name, self.visits[name]),
            "when": words.months(a[0], b[0]),
            "a": a,
            "b": b,
            "o": arcs(there),
            "r": arcs(home),
            "air": [int(bool(out)), int(bool(back)), round(more)],
            "v": self.choices.get("vehicle", {}).get(date) or (plane if flew_far else "train"),
            "mid": middle,
            "R": zoom,
        }
        if far:
            q["far"] = 1
            q["land"] = sorted(atlas.country_id[c] for c in seen if c in atlas.country_id)
        if via := {k: v[1:-1] for k, v in (("o", there), ("r", home)) if len(v) > 2}:
            q["via"] = via
        if len(legs) > 1:
            self.tour_scene(q, legs, name, gate, t, around, far, number)
        elif order:
            self.city_scene(q, order, minutes, pack, name, gate, t, around, far, number)
        elif len(stops) >= 2 or flagged:
            path = [beside(p, stops[0][1]) for p in t["path"] if min(km(p, s[1]) for s in stops) < (40 if len(stops) > 1 else 20)]
            stops = [(n, beside(p, stops[0][1]), m) for n, p, m in stops]
            path = thin(path, 0.03 if len(stops) > 1 else 0.008)
            path = path[:40] if len(path) > 2 else [s[1] for s in stops] + [stops[0][1]]
            c, zoom = fit([s[1] for s in stops] + path, 720, 640, 9000, 90000)
            q |= {"city": [name, stops[0][1]], "cc": c, "GR": zoom, "path": dense(path)}
            q |= {"c": label_sides([(n, p) for n, p, _ in stops], c), "lv": ["taxi", "scooter", "bus"][(number - 1) % 3]}
            q["near"] = atlas.neighbours(c, zoom, [(n, p) for n, p, _ in stops])
            q["dur"] = round(5.8 + 0.3 * len(stops) + (3 if far else 0), 1)
        else:
            q |= {
                "city": [name, stops[0][1] if stops else at],
                "loc": ["metro", "taxi", "bus"][(number - 1) % 3],
                "dur": 8.5 if far else 5.0,
            }
        for c in self.found["cities"]:
            if c["when"] == t["start"][:10] and not c["areas"] and not order:
                town = self.atlas.place([c["lon"], c["lat"]], 60)
                town = town.name if town else q["n"]
                self.atlas.notes.append(
                    f"{town}: no district map comes with the project. To add one: uv run film.py city {c['lat']},{c['lon']}"
                )
        return q

    def flights(self, t):
        """The airports on the way there, the kilometres flown in between, and the airports on the way back.

        A change of planes belongs to the way there or back. Trains and cars are not flights: their distance is on the ground."""
        home, atlas = self.home, self.atlas
        fly = [h for h in t["hops"] if h["fly"]]

        def far(p):
            return km(home, p)

        def wait(a, b):
            return (dt.datetime.fromisoformat(b["start"]) - dt.datetime.fromisoformat(a["end"])).total_seconds() / 3600

        first, last = 0, len(fly)
        if fly and far(fly[0]["from"]) < 250 and far(fly[0]["to"]) > far(fly[0]["from"]):
            first = 1
            while first < last and wait(fly[first - 1], fly[first]) < LAYOVER_HOURS and far(fly[first]["to"]) > far(fly[first]["from"]):
                first += 1
        if last > first and far(fly[-1]["to"]) < 250 and far(fly[-1]["from"]) > far(fly[-1]["to"]):
            last -= 1
            while last > first and wait(fly[last - 1], fly[last]) < LAYOVER_HOURS and far(fly[last - 1]["from"]) > far(fly[last - 1]["to"]):
                last -= 1

        def airports(hops, known=()):
            spots = [hops[0]["from"], *(h["to"] for h in hops)] if hops else []
            found = [atlas.airport(p, next((k for k in known if km(p, k[3:5]) < 45), None)) for p in spots]
            return found if all(found) else []

        out = airports(fly[:first])
        back = airports(fly[last:], out)
        if len({a[0] for a in out}) < 2:
            out = []
        if len({a[0] for a in back}) < 2:
            back = []
        used = (fly[:first] if out else []) + (fly[last:] if back else [])
        return out, math.fsum(km(h["from"], h["to"]) for h in fly if h not in used), back

    def city_scene(self, q, order, minutes, pack, name, gate, t, around, far, number):
        """A close-up that colours in the districts one by one."""
        atlas = self.atlas
        once = list(dict.fromkeys(order))
        top = sorted(once, key=lambda n: (-minutes[n], n))[:7]
        shown = [n for n in once if n in top]
        if len(shown) > 1 and shown[-1] != top[0]:
            shown.append(top[0])
        self.gate(q, gate, t, around)
        gate_at = q["ap"][1]
        points = [atlas.centre[pack][n] for n in shown]
        c1, zoom1 = fit([gate_at, *points], 700, 620, 40000)
        c2, zoom2 = fit(points, 520, 560, 40000, 480000)
        if len(set(shown)) == 1:
            c2, zoom2 = points[0], min(260000, zoom1 * 3)
        q |= {"city": [name, points[shown.index(top[0])]], "areas": pack, "gu": shown}
        q["labels"] = {n: atlas.labels[pack][n] for n in dict.fromkeys(shown)}
        q |= {"cc": c1, "GR": zoom1, "lvs": LOCAL_RIDES[(number - 1) % 3], "dur": round(5.2 + 0.35 * len(shown) + (3.8 if far else 0), 1)}
        if zoom2 > zoom1 * 1.7:
            q |= {"cc2": c2, "GR2": min(zoom2, zoom1 * 4), "dur": round(q["dur"] + 1, 1)}

    def legs(self, t, stops, minutes, main, gate, flagged):
        """The cities of one trip in the order they were reached: up to three, and every one that has enough stops for a close-up."""
        atlas, found = self.atlas, []
        wanted = {c["areas"] for c in self.found["cities"] if c["when"] == t["start"][:10] and c["areas"]} | {main}
        for pack, centre in atlas.centre.items():
            names = [n for n in dict.fromkeys(t["areas"]) if n in centre and n in minutes and not atlas.is_hidden(pack, n)]
            names = [n for n in names if atlas.labels[pack][n] != self.home_name and "Airport" not in n]
            if gate:
                names = [n for n in names if km(centre[n], gate[3:5]) >= 6 or minutes[n] >= 600]
            total = sum(minutes[n] for n in names)
            if names and (total >= 60 or pack in wanted):
                points = [beside(centre[n], t["far_at"]) for n in names]
                found.append({"pack": pack, "names": names, "points": points, "minutes": total, "must": pack in wanted})
        for name, p, m in stops:  # a town without a district map
            must = any(km(p, [c["lon"], c["lat"]]) < 25 for c in flagged)
            covered = (c for g in found for c in (atlas.centre[g["pack"]].values() if g["pack"] else g["points"]))
            if (m >= 120 or must) and all(km(p, c) > 12 for c in covered):
                found.append({"pack": None, "names": [name], "points": [beside(p, t["far_at"])], "minutes": m, "must": must})
        found.sort(key=lambda g: (not g["must"], -g["minutes"]))
        found = found[: max(3, sum(g["must"] for g in found))]
        track = t["path"]
        return sorted(found, key=lambda g: min(range(len(track)), key=lambda i: (km(track[i], g["points"][0]) > 5, i)))

    def tour_scene(self, q, legs, name, gate, t, around, far, number):
        """One close-up after another, for a trip through several cities."""
        atlas = self.atlas
        self.gate(q, gate, t, around)
        q["ap"][1] = beside(q["ap"][1], t["far_at"])
        each, between = max(1, 8 // len(legs)), 2 if len(legs) < 4 else 1
        way, shown, at_way, towns, cameras, others = [q["ap"][1]], [], [], [], [], []
        for g in legs:
            if cameras:  # points on the way, so the ride between two cities takes a moment
                a, b = way[-1], g["points"][0]
                way += [[round(a[i] + (b[i] - a[i]) * k / (between + 1), 3) for i in (0, 1)] for k in range(1, between + 1)]
                c, zoom = fit([a, b], 700, 620, 9000)
                if zoom < min(cameras[-1]["R"], 60000) * 0.8:
                    cameras[-1] |= {"out": c, "R_out": zoom}
            start = len(way)
            if g["pack"]:
                top = sorted(g["names"], key=lambda n: (-minutes_of(t, n), n))[:each]
                names = [n for n in g["names"] if n in top]
                points = [p for n, p in zip(g["names"], g["points"]) if n in top]
                shown += names
                at_way += range(start, start + len(names))
            else:
                points = g["points"]
                towns.append((g["names"][0], points[0]))
            c, zoom = fit(points, 520, 560, 46000, 300000) if len(points) > 1 else (points[0], 190000 if g["pack"] else 60000)
            x, y = points[-1]  # with only one or two places, stroll around the last one so there is time to look
            points = points + [[round(x + dx, 3), round(y + dy, 3)] for dx, dy in ((0.012, 0.006), (0.002, 0.013))[: 3 - len(points)]]
            way += points
            if not g["pack"]:
                others += atlas.neighbours(c, zoom, [(g["names"][0], p) for p in points], 6)
            cameras.append({"c": c, "R": zoom, "from": start, "to": len(way) - 1})
        way.append(q["ap"][1])
        c, zoom = fit(way, 700, 620, 9000)
        if shown:
            main = way[at_way[shown.index(max(shown, key=lambda n: (minutes_of(t, n), n)))]]
        else:
            main = next((p for n, p in towns if n == name), max(legs, key=lambda g: g["minutes"])["points"][0])
        packs = [g["pack"] for g in legs if g["pack"]]
        label = {n: atlas.labels[k][n] for k in packs for n in shown if n in atlas.centre[k]}
        q |= {"city": [name, main], "areas": packs, "gu": shown, "labels": label}
        q |= {"way": way, "at_way": at_way, "legs": cameras, "cc": c, "GR": zoom, "lvs": LOCAL_RIDES[(number - 1) % 3]}
        q["dur"] = round(4.9 + 0.42 * (len(way) - 1) + (2.5 if far else 0), 1)
        if towns:
            q["c"] = label_sides(towns, c)
        if others:
            q["near"] = [x for i, x in enumerate(others) if x not in others[:i]]

    def gate(self, q, airport, t, around):
        """The airport or station where the part in the city begins."""
        if airport:
            q["ap"] = [self.atlas.airport_name(airport), airport[3:5]]
        else:
            q["ap"] = [self.words.say("station", place=self.atlas.renamed(around.name)), t["far_at"]]

    def day_trips(self, days):
        """All day trips together in one scene."""
        atlas, home = self.atlas, self.home
        spots, minutes, path = {}, collections.Counter(), [home]
        for d in days:
            s = sorted(atlas.stops(d["stays"], 3), key=lambda s: (-km(s[1], home), s[0]))
            if s:
                name, p = s[0][0], s[0][1]
            else:
                near = atlas.place(d["at"], 60)
                name, p = atlas.renamed(near.name) if near else self.words.say("somewhere"), d["at"]
            key = next((k for k in spots if k == name or km(spots[k], p) < 12), name)
            p = beside(p, home)
            spots.setdefault(key, p)
            minutes[key] += s[0][2] if s else 0
            bend = [round((home[0] + p[0]) / 2 + (p[1] - home[1]) * 0.12, 2), round((home[1] + p[1]) / 2 - (p[0] - home[0]) * 0.12, 2)]
            path += [bend, spots[key], home]
        ranked = sorted(spots, key=lambda k: (-minutes[k], -km(spots[k], home), k))
        centre, zoom = fit([home, *spots.values()], 640, 600, 12000, 90000)
        last = month_day(days[-1]["date"])
        return {
            "k": self.words.plural("dayTrips", len(days)),
            "n": self.words.say("and", a=ranked[0], b=ranked[1]) if len(ranked) > 1 else ranked[0],
            "day": 1,
            "when": self.words.plural("dayTripDays", len(days)),
            "days": [month_day(d["date"]) for d in days],
            "a": last,
            "b": last,
            "dur": round(5.2 + 0.45 * len(days), 1),
            "cc": centre,
            "GR": zoom,
            "lv": "plane" if all(d.get("fly") for d in days) else "train",
            "c": label_sides(list(spots.items()), centre),
            "path": path,
        }

    def home_scene(self, trips):
        """The time before the first trip, spent around home: districts when there is a map, otherwise named places."""
        year, pack = self.found["year"], self.home_pack
        first = min([q["a"] for q in trips] or [[13, 1]])
        near = {int(k): v for k, v in self.found["near_minutes" if pack else "near_stays"].items() if v}
        last = max([k for k in near if k < first[0]] or [0])
        if last:
            until = [last, (dt.date(year + last // 12, last % 12 + 1, 1) - dt.timedelta(days=1)).day]
        elif first[0] in near:  # already away in the first recorded month: show the days before
            last, until = first[0], [first[0], max(1, first[1] - 1)]
        else:
            return None
        months = [k for k in sorted(near) if k <= last]
        minutes, labels = collections.Counter(), {}
        if pack:
            centre, labels = self.atlas.centre[pack], self.atlas.labels[pack]
            for k in months:
                minutes.update({n: x for n, x in near[k].items() if n in centre and not self.atlas.is_hidden(pack, n)})
            top = [n for n, m in sorted(minutes.items(), key=lambda z: (-z[1], z[0])) if m >= 30][:8]
        else:
            stops = self.atlas.stops([s for k in months for s in near[k] if km(s[:2], self.home) < 40], 6)
            top, centre = [n for n, _, _ in stops], {n: p for n, p, _ in stops}
        if not top:
            return None
        tour, rest = [top[0]], top[1:]
        while rest:
            here = centre[tour[-1]]
            nearest = min(rest, key=lambda n: (round(km(centre[n], here), 1), n))
            tour.append(nearest)
            rest.remove(nearest)
        c, zoom = fit([centre[n] for n in top], 560, 560, 60000, 300000 if pack else 110000)
        if len(top) == 1:
            zoom = 160000 if pack else 60000
        main = labels.get(top[0], top[0])
        wards = pack and (self.words.language != "ko" or all(labels[n].endswith("구") for n in top))
        say = "homeOne" if len(top) == 1 else "homeDistricts" if wards else "homeSpots"
        scene = {
            "k": self.words.months(months[0], last, "homeRange"),
            "n": self.home_name,
            "sub": self.words.say(say, main=main, n=len(top)),
            "areas": pack or "none",
            "main": top[0],
            "labels": {n: labels.get(n, n) for n in tour},
            "c": c,
            "R": zoom,
            "until": until,
            "stops": tour + [top[0]],
        }
        return scene if pack else scene | {"at": centre, "near": self.atlas.neighbours(c, zoom, [(n, centre[n]) for n in tour])}

    def ground_marks(self, scenes, home_scene):
        """[month, day, kilometres on land and sea so far] at the start and end of every scene."""
        ground = self.found.get("ground", {})
        if not ground:
            return []

        def so_far(m, d, including):
            return round(
                math.fsum(v for k, v in ground.items() if (int(k[:2]), int(k[3:])) < (m, d) or (including and k == f"{m:02d}-{d:02d}"))
            )

        marks = {(*q["a"], so_far(*q["a"], q.get("day"))) for q in scenes} | {(*q["b"], so_far(*q["b"], 1)) for q in scenes}
        if home_scene:
            marks.add((*home_scene["until"], so_far(*home_scene["until"], 1)))
        return [list(m) for m in sorted(marks | {(12, 31, so_far(12, 31, 1))})]

    def outro(self):
        """The optional logo at the end of the guide: a name in film/outro, or a file in my/."""
        name = self.choices["outro"]
        logo = common.read_json(name if name.endswith(".json") else f"film/outro/{name}.json")
        texts = logo.pop("texts")
        logo |= texts.get(self.words.language) or texts["en"]
        if "outroLines" in self.choices:
            logo["lines"] = self.choices["outroLines"]
        return logo

    def build(self):
        found, words = self.found, self.words
        year = found["year"]
        trips = []
        for t in found["trips"]:
            if "/".join(map(str, month_day(t["start"]))) not in self.skip:
                trips.append(self.trip(t, len(trips) + 1))
        days = [d for d in found["days"] if "/".join(map(str, month_day(d["date"]))) not in self.skip]
        scenes = trips + ([self.day_trips(days)] if days else [])
        scenes.sort(key=lambda q: (q["a"], q.get("day", 0)))
        home_scene = self.home_scene(trips)
        if not scenes and not home_scene:
            raise SystemExit(f"There is too little recorded in {year} to draw a film. Try another year: --year")
        if not scenes:
            self.atlas.notes.append(f"no trips in {year}, so this is a short film about home. Another year: --year")

        near = [q["o"][-1] for q in trips if not q.get("far")]
        view, zoom = fit([self.home, *near], 700, 800, 1800, 3600) if near else (self.home, 3000)
        lands = self.near_countries | set(NEIGHBOURS.get(self.home_country, []))

        away = set()
        for q in trips:
            x, y = dt.date(year, *q["a"]), dt.date(year, *q["b"])
            while x <= y:
                away.add(x)
                x += dt.timedelta(days=1)

        opening = self.choices.get("opening", "fly")
        long = opening == "fly"
        fixed = (5.2 if long else 3.4) + ((6.2 if long else 7) if home_scene else 0.4)
        fixed += 9.4 if "outro" in self.choices else 7.6
        k = max(SQUEEZE, min(1, (MUSIC_SECONDS - fixed) / max(1, sum(q["dur"] for q in scenes))))
        for q in scenes:
            q["dur"] = math.floor(q["dur"] * k * 10) / 10

        name = self.choices.get("name", "")
        movie = {
            "language": words.language,
            "year": year,
            "title": words.title(name, year),
            "sub": words.plural("subtitle", len(trips), home=self.home_name),
            "home": {
                "n": self.home_name,
                "p": self.home,
                "view": view,
                "R": zoom,
                "land": sorted({self.atlas.country_id[c] for c in lands}),
            },
        }
        if home_scene:
            movie["homeScene"] = home_scene
        movie["opening"] = opening
        if self.choices.get("units") == "miles":
            movie["units"] = "miles"
        if "outro" in self.choices:
            movie["outro"] = self.outro()
        movie |= {
            "ground": self.ground_marks(scenes, home_scene),
            "trips": scenes,
            "stats": [words.stat("trips", len(trips)), words.stat("countries", len(self.countries)), words.stat("daysAway", len(away))]
            if trips
            else [],
            "skip": [f"{a}: {b}" for a, b in sorted(self.skip.items())] + [f"{a}: hidden" for a in sorted(self.atlas.hidden)],
            "shown": [name] if name else [],
        }
        length = fixed + sum(q["dur"] for q in scenes)
        return movie, f"{len(trips)} trips, {len(days)} day trips, about {length:.0f} seconds"


def read_choices(path):
    choices = common.read_json(path) if os.path.exists(path) else {}
    unknown = set(choices) - CHOICES
    if unknown:
        raise SystemExit(f"{path}: unknown {', '.join(sorted(unknown))}. Known: {', '.join(sorted(CHOICES))}")
    if choices.get("opening", "fly") not in OPENINGS:
        raise SystemExit(f"{path}: opening must be one of {', '.join(OPENINGS)}")
    if choices.get("units", "km") not in ("km", "miles"):
        raise SystemExit(f"{path}: units must be km or miles")
    if wrong := set(choices.get("vehicle", {}).values()) - set(VEHICLES):
        raise SystemExit(f"{path}: vehicle {', '.join(map(str, sorted(wrong, key=str)))} is not known. Known: {', '.join(VEHICLES)}")
    return choices


def as_js(movie):
    def one(v):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))

    lines = [f"{k}:" + ("[\n  " + ",\n  ".join(map(one, v)) + "]" if k == "trips" else one(v)) for k, v in movie.items()]
    head = f"{MARK}. Do not edit it: change my/choices.json and run again\n"
    return head + "const MY={\n " + ",\n ".join(lines) + "\n};\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--found", default="my/trips-found.json")
    ap.add_argument("--choices", default="my/choices.json")
    ap.add_argument("--out", default="my/film.js")
    ap.add_argument("--force", action="store_true", help="overwrite a film.js that was edited by hand")
    a = ap.parse_args()
    os.chdir(common.ROOT)
    if os.path.exists(a.out) and not a.force:
        with open(a.out, encoding="utf-8") as f:
            if not f.read().startswith(MARK):
                print(f"{a.out} was edited by hand, so it is used as it is. To write a new one: --force")
                return
    draft = Draft(common.read_json(a.found), read_choices(a.choices))
    movie, summary = draft.build()
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(as_js(movie))
    print(f"{a.out}: {summary}")
    for note in dict.fromkeys(draft.atlas.notes):
        print("  note:", note)


if __name__ == "__main__":
    main()
