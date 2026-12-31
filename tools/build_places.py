"""Rebuild film/data/places.json (place names and airports). Maintainers only, the result is committed.

python tools/build_places.py <cities15000.txt> <countryInfo.txt> <airports.csv> <admin1CodesASCII.txt>
Places: GeoNames (CC BY 4.0). Airports: OurAirports (public domain).

places:   [english, korean, lon, lat, population, country, region english, region korean]
airports: [code, english, korean, lon, lat, country]"""

import csv
import os
import re
import sys

import common
from common import plain

cities, countries, airports, admin1 = map(os.path.abspath, sys.argv[1:5])
os.chdir(common.ROOT)
KO = common.read_json("film/data/names.json")
EN = {"New York City": "New York", "Jeju City": "Jeju"}
# GeoNames writes ue for the letter u with two dots, which no English reader does: Zuerich is Zurich
UMLAUTS = {"DE", "AT", "CH", "SE", "FI", "EE", "HU", "TR", "AZ", "TM", "IS"}
REAL = {  # here the two letters are really two letters
    *(
        "Moers",
        "Soest",
        "Coesfeld",
        "Itzehoe",
        "Kevelaer",
        "Baesweiler",
        "Bad Oldesloe",
        "Voerde",
        "Straelen",
        "Joensuu",
        "Babaeski",
        "Reykjanesbaer",
        "Zalaegerszeg",
    ),
}
KNOWN_AS = {"Koeln": "Cologne", "UEruemqi": "Urumqi", "Lueliang": "Luliang", "Lueshun": "Lushun", "Luefeng": "Lufeng"}
REGIONS_EN = {
    "Gyeongsangbuk": "North Gyeongsang",
    "Gyeongsangnam": "South Gyeongsang",
    "Jeollabuk": "North Jeolla",
    "Jeollanam": "South Jeolla",
    "Chungcheongbuk": "North Chungcheong",
    "Chungcheongnam": "South Chungcheong",
}


def lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def without_umlauts(n, country):
    if n in KNOWN_AS:
        return KNOWN_AS[n]
    if country not in UMLAUTS or n in REAL:
        return n
    n = re.sub(r"(?<![aeqAEQ])ue", "u", n)
    n = re.sub(r"ae", "a", re.sub(r"oe", "o", n))
    return re.sub(r"\b([AOU])E(?=[a-z])", r"\1", n)


def english(name, ascii_name, country):
    if name in EN:
        return EN[name]
    n = without_umlauts(ascii_name or plain(name), country)
    return re.sub(r"-(si|gun|shi)$", "", n) if country in ("KR", "KP", "JP") else n


numeric = {x.split("\t")[0]: x.split("\t")[2] for x in lines(countries) if x and x[0] != "#"}
region = {}
for x in lines(admin1):
    code, name = x.split("\t")[:2]
    en = re.sub(r"-(do|si)$", "", plain(name))
    region[code] = (REGIONS_EN.get(en, en), KO["regions"].get(code[:2], {}).get(plain(name), ""))


def korean(name, cc, alternates):
    if name in KO["places"]:
        return KO["places"][name]
    h = [x.strip() for x in alternates.split(",") if re.fullmatch(r"[가-힣 ]+", x.strip())]
    if not h:
        return ""
    if cc in ("KR", "KP", "JP", "CN", "TW"):  # elsewhere the last letter belongs to the name
        h = [re.sub(r" ?(특별시|광역시|시|정|군)$", "", x) if len(x) > 2 else x for x in h]
    return min(dict.fromkeys(h), key=len) if cc == "KR" else h[0]


places = []
for line in lines(cities):
    x = line.split("\t")
    if int(x[14]) >= 15000 and x[7] != "PPLX":
        r = region.get(f"{x[8]}.{x[10]}", ("", ""))
        places.append(
            [english(x[1], x[2], x[8]), korean(x[1], x[8], x[3]), round(float(x[5]), 2), round(float(x[4]), 2), int(x[14]), x[8], *r]
        )
places += [[en, ko, x, y, 0, cc, r_en, r_ko] for en, ko, x, y, cc, r_en, r_ko in KO["extra"]]
places.sort(key=lambda p: (-p[4], p[5], p[0], p[2], p[3]))
air = []
for r in csv.DictReader(lines(airports)):
    if r["iata_code"] and r["scheduled_service"] == "yes" and r["type"] in ("large_airport", "medium_airport"):
        name = re.sub(r"\s+", " ", re.sub(r"\b(International|Intl\.?|Regional|Municipal)\b", "", plain(r["name"]).split("/")[0])).strip()
        name = name if name.endswith("Airport") and len(name) <= 22 else r["iata_code"] + " Airport"
        air.append(
            [
                r["iata_code"],
                name,
                KO["airports"].get(r["iata_code"], ""),
                round(float(r["longitude_deg"]), 3),
                round(float(r["latitude_deg"]), 3),
                r["iso_country"],
            ]
        )
air.sort()
common.write_json("film/data/places.json", {"places": places, "airports": air, "countries": numeric}, separators=(",", ":"))
print(len(places), "places,", len(air), "airports")
