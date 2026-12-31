"""Download the district borders of a city that did not come with the project. Only when you ask for it.

The data is OpenStreetMap's, and the server is a free one that private.coffee runs for everybody. Use it for your own film,
a few cities at a time. Its rules: https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances

uv run film.py city 34.7,135.5               latitude,longitude of the middle of the city
uv run film.py city 48.85,2.35 --level 9     another size of district, when the first one looks wrong
Only the middle of the larger city nearby is sent. Far from any town in the list, it is the spot you typed.
Say "Map data © OpenStreetMap contributors" where you post the film."""

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import truststore

import common

SERVER = "https://overpass.private.coffee/api/interpreter"
ANSWERS = "out/map-answers"
END = time.time() + 180  # one city gets three minutes
BUSY = 3  # exit code: the server does not answer
NUMBERED = re.compile(r"(Board|District|Sector|Zone|Precinct|Division) (No\.? ?)?\d+$")  # names that say nothing on a map
# common ward names in Japan that often have no English or Korean name in the data
WARDS = {
    "中央区": ("Chuo", "주오구"),
    "北区": ("Kita", "기타구"),
    "南区": ("Minami", "미나미구"),
    "東区": ("Higashi", "히가시구"),
    "西区": ("Nishi", "니시구"),
    "港区": ("Minato", "미나토구"),
    "緑区": ("Midori", "미도리구"),
}


def ask(query):
    """Ask the map server. A busy server often answers at the next try. Answers are kept until the map is
    finished, so a second run goes on where the first one stopped."""
    kept = f"{ANSWERS}/{hashlib.sha256(query.encode()).hexdigest()[:20]}.json"
    if os.path.exists(kept):
        return common.read_json(kept)
    tries = 0
    while time.time() < END:
        tries += 1
        data = urllib.parse.urlencode({"data": "[out:json][timeout:35];" + query}).encode()
        request = urllib.request.Request(SERVER, data, {"User-Agent": "my-year-on-a-map/1.0"})
        try:
            # the certificates of the computer itself, so it also works behind a company or school proxy
            with urllib.request.urlopen(request, timeout=40, context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)) as r:
                answer = json.loads(r.read().decode("utf-8", "replace"))  # one name in the data may have a broken letter
            if "runtime error" in answer.get("remark", ""):  # an answer that was cut off
                raise ValueError(answer["remark"])
            os.makedirs(ANSWERS, exist_ok=True)
            common.write_json(kept + ".part", answer["elements"])
            os.replace(kept + ".part", kept)
            return answer["elements"]
        except (OSError, ValueError, http.client.HTTPException):
            if tries == 2:
                print("The map service is busy. Trying for up to three minutes", flush=True)
            time.sleep(min(5 * tries, 30))
    print("The free map service does not answer right now. Your film works without this map. To try again later, run the same command")
    raise SystemExit(BUSY)


def english(tags):
    name = tags.get("name:en") or WARDS.get(tags.get("name"), ("",))[0] or tags.get("int_name") or tags.get("name") or ""
    name = re.sub(r"\([^)]*\)", "", name)  # "Ildo 2(i)-dong" says the number twice
    name = re.sub(r"^(London Borough|Royal Borough|City|Municipality|District) of (the )?", "", name)
    return re.sub(r" (Ward|District|City|Municipality|Arrondissement of \w+)$|-ku$", "", common.plain(name)) or name


def korean(tags):
    return tags.get("name:ko") or WARDS.get(tags.get("name"), ("", ""))[1]


def middle_of_city(lat, lon):
    """The middle of the larger city nearby. Your own stops may lie in a suburb or just over the city limits."""
    best = (0, None, lat, lon)
    for name, _, x, y, people, *_ in common.read_json("film/data/places.json")["places"]:
        if abs(y - lat) < 0.4 and (d := common.km((lon, lat), (x, y))) < 25:
            best = max(best, (people / (d + 5) ** 2, name, y, x))
    return best[1:]


def find_city(lat, lon, level):
    """The smallest area around this spot that splits into a sensible number of districts, and that split's level."""
    around = ask(f'is_in({lat},{lon})->.a;area.a["boundary"="administrative"]["admin_level"];out tags;')
    around = sorted((e for e in around if e["tags"]["admin_level"].isdigit()), key=lambda e: -int(e["tags"]["admin_level"]))
    if not around:
        raise SystemExit("No city found at this spot")
    print("This spot is in:", " < ".join(f"{english(e['tags'])} ({e['tags']['admin_level']})" for e in around))
    for area in around:
        own = int(area["tags"]["admin_level"])
        if own <= 2:  # a whole country
            break
        counts, numbered = {}, {}
        inside = f'area({area["id"]})->.c;relation(area.c)["boundary"="administrative"]["admin_level"~"^(5|6|7|8|9|10)$"];out tags;'
        for r in ask(inside):
            n = int(r["tags"]["admin_level"])
            if n > own:
                counts[n] = counts.get(n, 0) + 1
                numbered[n] = numbered.get(n, 0) + bool(NUMBERED.search(english(r["tags"])))
        if level:
            if level in counts:
                return area, level
            continue
        good = [n for n, c in sorted(counts.items()) if 5 <= c <= 160 and numbered[n] * 2 < c]
        good = [n for n in good if counts[n] == counts[good[0]]][-1:]  # the same areas on two levels: the more local names
        if good:
            box = ask(f"relation({area['id'] - 3600000000});out bb;") if area["id"] > 3600000000 else []
            box = box[0].get("bounds") if box else None
            if box and max(box["maxlon"] - box["minlon"], box["maxlat"] - box["minlat"]) < 0.09:
                continue  # neighbourhoods inside one district: go one size up
            return area, good[0]
    raise SystemExit("This city does not split into districts in the map data. The film shows it without a close-up of districts")


def borders(area, level):
    from shapely.geometry import LineString, mapping
    from shapely.ops import polygonize, unary_union

    features = []
    for r in ask(f'area({area["id"]})->.c;relation(area.c)["boundary"="administrative"]["admin_level"="{level}"];out geom;'):
        lines = [
            LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
            for m in r.get("members", [])
            if m["type"] == "way" and m.get("role") != "inner" and len(m.get("geometry") or []) > 1
        ]
        shape = unary_union(list(polygonize(unary_union(lines)))) if lines else None
        if shape and not shape.is_empty:
            names = {"name": english(r["tags"]), "ko": korean(r["tags"])}
            features.append({"type": "Feature", "properties": names, "geometry": mapping(shape)})
    if len(features) < 3:
        raise SystemExit("Not enough borders came back. Try another size with --level")
    return features


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("where", help="latitude,longitude")
    ap.add_argument("--level", type=int)
    a = ap.parse_args(common.southern(sys.argv[1:]))
    os.chdir(common.ROOT)
    name, lat, lon = middle_of_city(*(float(v) for v in a.where.split(",")))
    print(f"Asking OpenStreetMap for the districts of {name or 'this place'}")
    area, level = find_city(lat, lon, a.level)
    features = borders(area, level)
    city = [english(area["tags"]), korean(area["tags"]) or english(area["tags"])]
    os.makedirs("film/maps/raw", exist_ok=True)
    key = f"{lat:.2f}_{lon:.2f}"
    common.write_json(f"film/maps/raw/city-{key}.json", {"type": "FeatureCollection", "city": city, "features": features})
    shutil.rmtree(ANSWERS, ignore_errors=True)
    subprocess.run([sys.executable, "tools/areas.py"], check=True, stdout=subprocess.DEVNULL)
    names = [f["properties"]["name"] for f in features]
    print(f"{city[0]}: {len(names)} districts (level {level}): {', '.join(names[:40])}")
    unreadable = [n for n in names if not n.isascii()]
    if unreadable:
        print(f"No English name for: {', '.join(unreadable[:10])}. Give one under rename in my/choices.json")


if __name__ == "__main__":
    main()
