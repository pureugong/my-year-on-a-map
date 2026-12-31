"""Make a year of location records for a made-up rabbit. This is not a real person's record.

python examples/make_timeline.py <file to write>
The record itself is not in the repository, so nobody mistakes it for a real one. It comes out the same every time."""

import datetime as dt
import json
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HOME, WORK = (126.922, 37.556), (126.978, 37.571)  # Hongik University station and Gwanghwamun square: public places in Seoul
WEEKENDS = [(127.043, 37.545), (126.99, 37.534)]
GMP, CJU, ICN, KIX, JFK = (126.794, 37.558), (126.493, 33.507), (126.44, 37.46), (135.24, 34.435), (-73.782, 40.645)
DAY_TRIPS = {(3, 14): (127.001, 37.541), (8, 22): (127.73, 37.881), (11, 7): (126.49, 37.747)}
AWAY = {(m, d) for m, a, b in ((5, 2, 5), (7, 10, 16), (10, 9, 12)) for d in range(a, b + 1)}
segments = []


def clock(t):
    return t.isoformat(timespec="milliseconds")


def geo(p):
    return f"geo:{p[1]:.4f},{p[0]:.4f}"


def hours(h):
    return dt.timedelta(hours=h)


def at(month, day, hour):
    return dt.datetime(2026, month, day, tzinfo=KST) + hours(hour)


def stay(start, h, place):
    visit = {"topCandidate": dict(placeLocation=geo(place))}
    segments.append({"startTime": clock(start), "endTime": clock(start + hours(h)), "visit": visit})


def move(start, h, points, kind="in train"):
    span = {"startTime": clock(start), "endTime": clock(start + hours(h))}
    segments.append(span | {"activity": {"start": geo(points[0]), "end": geo(points[-1]), "topCandidate": {"type": kind}}})
    if len(points) > 2:
        minutes = [str(int(h * 60 * i / (len(points) - 1))) for i in range(len(points))]
        path = [{"point": geo(p), "durationMinutesOffsetFromStartTime": m} for p, m in zip(points, minutes)]
        segments.append(span | dict(timelinePath=path))


def day(month, date, *plan):
    """(hour, how many hours, where), one after another, with the way between them."""
    midnight, last = at(month, date, 0), None
    for hour, h, place in plan:
        if last:
            move(last[0], hour - (last[0] - midnight).total_seconds() / 3600, [last[1], place])
        stay(midnight + hours(hour), h, place)
        last = (midnight + hours(hour + h), place)


def ordinary_days():
    for i in range(365):
        x = dt.date(2026, 1, 1) + dt.timedelta(days=i)
        k = (x.month, x.day)
        if k in AWAY:
            continue
        if k in DAY_TRIPS:
            day(*k, (0, 9, HOME), (11, 5, DAY_TRIPS[k]), (18.5, 5.5, HOME))
        elif x.weekday() < 5:
            day(*k, (0, 8, HOME), (9, 9, WORK), (19, 5, HOME))
        else:
            day(*k, (0, 11, HOME), (12, 4, WEEKENDS[i % 2]), (17, 7, HOME))


def trip(out, back, airport, there, stops, flight):
    """Leave at `out` (month, day, hour), start home at `back`, and stop at each place for an equal time."""
    month, date, hour = out
    stay(at(month, date, 0), hour - 3, HOME)
    move(at(month, date, hour - 3), 1.2, [HOME, airport])
    stay(at(month, date, hour - 1.8), 1.8, airport)
    move(at(*out), flight, [airport, there], "flying")
    t = at(*out) + hours(flight)
    stay(t, 0.6, there)
    t += hours(0.6)
    here, end = there, at(*back)
    each = (end - t).total_seconds() / 3600 / len(stops)
    for p in stops:
        move(t, 0.7, [here, ((here[0] + p[0]) / 2 + 0.01, (here[1] + p[1]) / 2 - 0.01), p])
        stay(t + hours(0.7), each - 0.9, p)
        t += hours(each - 0.2)
        here = p
        t += hours(0.2)
    move(end - hours(0.2), 0.9, [here, there])
    stay(end + hours(0.7), 1.5, there)
    move(end + hours(2.2), flight, [there, airport], "flying")
    stay(end + hours(2.2 + flight), 0.5, airport)
    move(end + hours(2.7 + flight), 1.2, [airport, HOME])


ordinary_days()
trip((5, 2, 9), (5, 5, 14), GMP, CJU, [(126.53, 33.50), (126.30, 33.25), (126.56, 33.25), (126.93, 33.45), (126.53, 33.51)], 1.1)
trip((7, 10, 11), (7, 15, 14), ICN, JFK, [(-73.985, 40.757), (-73.965, 40.782), (-74.01, 40.707), (-73.957, 40.713), (-73.985, 40.759)], 14)
trip((10, 9, 9), (10, 12, 13), ICN, KIX, [(135.50, 34.69), (135.768, 35.01), (135.50, 34.67)], 1.8)
segments.sort(key=lambda s: (s["startTime"], s["endTime"]))
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(segments, f)
