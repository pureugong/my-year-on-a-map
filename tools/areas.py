"""Turn district borders into the small shapes the film draws.

Built-in cities are committed: film/maps/areas.js (Tokyo and Korea) from here, cities.js and cities-cc.js from build_cities.py.
Cities downloaded with tools/city.py go to film/maps/city-areas.js, which stays on your computer.

Each district: n = id, l = short English label if different, ko = Korean label, g = shape, c = label position."""

import glob
import json
import os
import re
import sys

from shapely.geometry import shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

import common

os.chdir(os.path.join(common.ROOT, "film", "maps"))


def geo(g, tol):
    g = g.simplify(tol)
    parts = [orient(p, -1) for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > min(2e-5, g.area * 0.02)]
    return {"type": "MultiPolygon", "coordinates": [[[[round(x, 4), round(y, 4)] for x, y in p.exterior.coords]] for p in parts]}


def item(n, g, tol, label="", ko=""):
    big = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
    c = big.centroid if big.contains(big.centroid) else big.representative_point()
    out = {"n": n, "g": geo(g, tol), "c": [round(c.x, 3), round(c.y, 3)]}
    if label and label != n:
        out["l"] = label
    if ko:
        out["ko"] = ko
    return out


TOKYO = """千代田区 Chiyoda 지요다구|中央区 Chuo 주오구|港区 Minato 미나토구|新宿区 Shinjuku 신주쿠구|文京区 Bunkyo 분쿄구|台東区 Taito 다이토구
墨田区 Sumida 스미다구|江東区 Koto 고토구|品川区 Shinagawa 시나가와구|目黒区 Meguro 메구로구|大田区 Ota 오타구|世田谷区 Setagaya 세타가야구
渋谷区 Shibuya 시부야구|中野区 Nakano 나카노구|杉並区 Suginami 스기나미구|豊島区 Toshima 도시마구|北区 Kita 기타구|荒川区 Arakawa 아라카와구
板橋区 Itabashi 이타바시구|練馬区 Nerima 네리마구|足立区 Adachi 아다치구|葛飾区 Katsushika 가쓰시카구|江戸川区 Edogawa 에도가와구"""


def tokyo():
    names = {ja: (en, ko) for ja, en, ko in (x.split() for x in re.split(r"[|\n]", TOKYO))}
    wards = {}
    for f in common.read_json("raw/tokyo.json")["features"]:
        n = f["properties"].get("N03_004")
        if n in names and f["geometry"]:
            wards.setdefault(n, []).append(shape(f["geometry"]).buffer(0))
    return {
        "name": ["Tokyo", "도쿄"],
        "list": [item(names[n][0], unary_union(g).buffer(0.0004).buffer(-0.0004), 0.0006, ko=names[n][1]) for n, g in wards.items()],
    }


def seoul():
    shapes, out = {}, []
    for f in common.read_json("raw/korea.json")["features"]:
        p = f["properties"]
        region = str(p["code"])[:2]
        if region not in ("11", "23", "31"):  # Seoul, Incheon, Gyeonggi
            continue
        ko, short = p["name"], re.sub(r"-?(gu|si|gun)$", "", re.sub(r"si(?=[a-z]+gu$)", " ", p["name_eng"])).title()
        far = region == "23"
        shapes[("인천 " if far else "") + ko] = g = shape(f["geometry"]).buffer(0)
        out.append(item(("Incheon " if far else "") + short, g, 0.0008, label=short.split(" ")[-1], ko=ko))
    north = unary_union(
        [
            shapes[n]
            for n in shapes
            if n in ("마포구", "용산구", "성동구", "광진구", "구리시", "남양주시", "파주시") or n.startswith("고양시")
        ]
    )
    south = unary_union(
        [shapes[n] for n in ("강서구", "양천구", "영등포구", "동작구", "서초구", "강남구", "송파구", "강동구", "하남시", "김포시")]
    )
    r = north.buffer(0.0006).intersection(south.buffer(0.0006))  # where the two banks touch = the Han river
    banks = sorted(getattr(r, "geoms", [r]), key=lambda p: -p.area)[:6]
    return {"name": ["Seoul", "서울"], "list": out, "river": geo(unary_union(banks).buffer(0.0028), 0.0004)}


KOREA = {  # id: the first two digits of the district code, English, Korean
    "busan": ("21", "Busan", "부산"),
    "daegu": ("22", "Daegu", "대구"),
    "gwangju": ("24", "Gwangju", "광주"),
    "daejeon": ("25", "Daejeon", "대전"),
    "ulsan": ("26", "Ulsan", "울산"),
}


def korean_city(code, en, ko, taken):
    out = []
    for f in common.read_json("raw/korea.json")["features"]:
        p = f["properties"]
        if str(p["code"])[:2] == code:
            short = re.sub(r"-(gu|gun)$", "", p["name_eng"])
            out.append(item(unique(short, en, taken), shape(f["geometry"]).buffer(0), 0.0008, label=short, ko=p["name"]))
    return {"name": [en, ko], "list": out, "under": 1}


def save(path, packs, notice=""):
    with open(path, "w", encoding="utf-8") as f:
        f.write(notice + "Object.assign(AREAS," + json.dumps(packs, ensure_ascii=False, separators=(",", ":")) + ");")


def read_packs(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("{") : text.rindex(")")])


def unique(name, city, taken):
    """Many cities have a Kita or a Centre. The id gets the city's name, the label stays short."""
    n, k = name, 1
    while n in taken:
        n, k = f"{name} ({city}{f' {k}' if k > 1 else ''})", k + 1
    taken.add(n)
    return n


def rebuild():
    """Maintainers only: make the committed file again."""
    packs = {"tokyo": tokyo(), "seoul": seoul()}
    taken = {i["n"] for pack in packs.values() for i in pack["list"]}
    for key, city in KOREA.items():
        packs[key] = korean_city(*city, taken)
    save("areas.js", packs)
    print("rebuilt areas.js")


def main():
    if "--base" in sys.argv:
        rebuild()
    packs = {}
    taken = {i["n"] for path in common.BUILT_IN for pack in read_packs(os.path.basename(path)).values() for i in pack["list"]}
    for f in sorted(glob.glob("raw/city-*.json")):
        J = common.read_json(f)
        L = [(x["properties"], shape(x["geometry"]).buffer(0)) for x in J["features"]]
        b = unary_union([g for _, g in L]).bounds
        tol = max(0.0002, min(0.002, (b[2] - b[0]) / 700))
        packs[os.path.basename(f)[5:-5]] = {
            "name": J["city"],
            "list": [item(unique(p["name"], J["city"][0], taken), g, tol, label=p["name"], ko=p.get("ko", "")) for p, g in L],
            "under": 1,
            "osm": 1,
            "own": 1,  # downloaded on this computer
        }
    save("city-areas.js", packs)
    print({k: len(v["list"]) for k, v in packs.items()} or "no downloaded cities")


if __name__ == "__main__":
    main()
