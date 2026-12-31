# Where things come from

The code, the pencil drawing style and the drawn vehicles in `film/sprites/` were made for this project and are under the [MIT licence](LICENSE). Everything below keeps its own terms.

| What | Where | Source | Terms |
|---|---|---|---|
| World map | `film/maps/world.js` | [Natural Earth](https://www.naturalearthdata.com/), through [world-atlas](https://github.com/topojson/world-atlas) | Public domain. world-atlas: ISC, [full text](film/lib/LICENSES.txt) |
| Tokyo districts | `film/maps/areas.js` | National Land Numerical Information, administrative areas (N03), 2024, [MLIT Japan](https://nlftp.mlit.go.jp/ksj/) | CC BY 4.0. Simplified for this project |
| Districts of Seoul, Incheon, Gyeonggi, Busan, Daegu, Gwangju, Daejeon, Ulsan | `film/maps/areas.js` | Statistics Korea, through [southkorea-maps](https://github.com/southkorea/southkorea-maps) | "Free to share or remix". Simplified for this project |
| Place names | `film/data/places.json` | [GeoNames](https://www.geonames.org/) | CC BY 4.0. Shortened and partly renamed |
| Airports | `film/data/places.json` | [OurAirports](https://ourairports.com/data/) | Public domain |
| Districts of Osaka, Kyoto, Kobe, Nagoya, Yokohama, Fukuoka, Sapporo, Hiroshima, Sendai, Taipei, Hong Kong, Singapore, Paris, Berlin, Munich, Rome, Barcelona, Madrid, Lisbon, Amsterdam, Istanbul | `film/maps/cities.js` | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), through [Overture Maps](https://docs.overturemaps.org/attribution/) 2026-12-16 | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This file may be passed on and changed only under the same licence. **Write "Map data © OpenStreetMap contributors" where you post a film that shows them** |
| Districts of London and Bangkok | `film/maps/cities-cc.js` | [geoBoundaries](https://www.geoboundaries.org/), through [Overture Maps](https://docs.overturemaps.org/attribution/) 2026-12-16 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Simplified for this project |
| Districts you add yourself | `film/maps/city-areas.js`, only on your computer | © OpenStreetMap contributors | ODbL 1.0, as above |
| Font Nanum Pen Script | `film/NanumPenScript-Regular.ttf` | NAVER | [SIL Open Font License](film/OFL-NanumPenScript.txt) |
| D3, topojson-client | `film/lib/` | Mike Bostock and others | ISC, [full text](film/lib/LICENSES.txt). D3 contains parts of GeographicLib: MIT, same file |
| Pictures of the guide and the documentation | `film/howto/`, `docs/media/` | Made with this project from the rabbit's made-up year. The phone menus are our own drawings, not Google's pictures | MIT, with the terms of the maps they show. Districts of Osaka and Kyoto: © OpenStreetMap contributors |
| Music | `film/sound/music.mp3` | Made for this project with Google Gemini (Lyria). The file carries Google's mark that says so | See below |
| Magic Meal Kits name and logo | `film/outro/magic-meal-kits.json` | Magic Meal Kits | **Trademarks. Not covered by the MIT licence.** Shown small at the end of the sample film, off in films of your own |

## What we could not confirm

- **Music.** The [Gemini API terms](https://ai.google.dev/gemini-api/terms) say Google will not claim ownership of what is generated. We found no sentence about passing on generated music in particular. The piece is shared here on that basis. If you want to be safe, replace `film/sound/music.mp3` with your own

The terms were read on 31 December 2026. This is not legal advice.

Google Maps, Google Timeline, OpenStreetMap and Claude are names of their owners. This project is not connected with them.
