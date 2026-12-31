// Map data
const g10 = W10.objects.countries.geometries,
  LAND_WORLD = topojson.merge(W50, W50.objects.countries.geometries),
  pick = (ids) =>
    topojson.merge(
      W10,
      g10.filter((g) => ids.includes(g.id)),
    ),
  LAND_NEAR = pick(MY.home.land);
const HOME_AT = MY.home.p,
  HOME_INFO = MY.home,
  HOME_SCENE = MY.homeScene;
const toXYZ = ([l, p]) => {
    l *= Math.PI / 180;
    p *= Math.PI / 180;
    return [Math.cos(p) * Math.cos(l), Math.cos(p) * Math.sin(l), Math.sin(p)];
  },
  toLonLat = ([x, y, z]) => [(Math.atan2(y, x) * 180) / Math.PI, (Math.atan2(z, Math.hypot(x, y)) * 180) / Math.PI];
// Join waypoints on the globe with a smooth curve. at(u) reads it evenly by length, cut(u0, u1) returns a piece.
function route(q) {
  const s = q.map(toXYZ),
    f = [0, 1, 2].map((i) => {
      const n = s.length,
        c = d3.range(n).map((j) => s[j][i]);
      return (t) => {
        t = Math.max(0, Math.min(n - 1, t * (n - 1)));
        const k = Math.min(n - 2, Math.floor(t)),
          u = t - k,
          p = (j) => c[Math.max(0, Math.min(n - 1, j))];
        return (
          0.5 *
          (2 * p(k) +
            (p(k + 1) - p(k - 1)) * u +
            (2 * p(k - 1) - 5 * p(k) + 4 * p(k + 1) - p(k + 2)) * u * u +
            (-p(k - 1) + 3 * p(k) - 3 * p(k + 1) + p(k + 2)) * u * u * u)
        );
      };
    });
  const N = 160,
    P = d3.range(N + 1).map((i) => toLonLat(f.map((h) => h(i / N)))),
    L = [0];
  for (let i = 1; i <= N; i++) L.push(L[i - 1] + d3.geoDistance(P[i - 1], P[i]) * 6371);
  return {
    P,
    km: L[N],
    at(u) {
      const d = Math.max(0, Math.min(1, u)) * L[N],
        i = Math.min(N, Math.max(1, d3.bisectLeft(L, d)));
      return d3.geoInterpolate(P[i - 1], P[i])((d - L[i - 1]) / (L[i] - L[i - 1] || 1));
    },
    cut(u0, u1) {
      const r = [this.at(u0)];
      for (let i = 0; i <= N; i++) if (L[i] > u0 * L[N] && L[i] < u1 * L[N]) r.push(P[i]);
      r.push(this.at(u1));
      return r;
    },
  };
}
const beside = (p, q) => [p[0] + 360 * Math.round((q[0] - p[0]) / 360), p[1]]; // the same spot, also across the date line
const smooth = (q) => {
  let r = q.map((p) => beside(p, q[0]));
  for (let k = 0; k < 2; k++)
    r = r.map((_, i) => {
      const w = r.slice(Math.max(0, i - 2), i + 3);
      return [d3.mean(w, (p) => p[0]), d3.mean(w, (p) => p[1])];
    });
  return r;
};
const dayOfYear = (m, d) => d3.timeDay.count(new Date(MY.year, 0, 1), new Date(MY.year, m - 1, d));
// Districts are looked up by id; what the screen shows is in labels
const districtCenter = (q, n) => q.at?.[n] || AREAS[q.areas].list.find((g) => g.n == n).c,
  homeDistrictCenter = (n) => HOME_SCENE.at?.[n] || AREAS[HOME_SCENE.areas].list.find((g) => g.n == n).c;
AREAS.none = { list: [], under: 1 }; // a city without a district map: only its name and the route
const SAY = WORDS[MY.language || "en"];
// A trip through several cities uses their maps together
for (const q of MY.trips)
  if (Array.isArray(q.areas)) {
    if (!q.areas.length) q.areas = ["none"];
    const key = q.areas.join("+");
    AREAS[key] = { list: q.areas.flatMap((k) => AREAS[k].list), under: 1 };
    q.areas = key;
  }
// Every scene in order. Day trips start and end at home, so their "flight" is a tiny step
const trips = MY.trips.map((q) =>
  q.day
    ? {
        R: 14000,
        ...q,
        o: [HOME_AT, [HOME_AT[0] + 0.001, HOME_AT[1]]],
        r: [[HOME_AT[0] + 0.001, HOME_AT[1]], HOME_AT],
        L: route(q.path).P,
        air: [0, 0, 0],
      }
    : { R: 3900, ...q, L: q.path && smooth(q.path) },
);
const OPENING = new URLSearchParams(location.search).get("opening") || MY.opening || "fly",
  LONG_OPENING = OPENING == "fly",
  T_TITLE = LONG_OPENING ? 5.2 : 3.4,
  T_TRIPS = HOME_SCENE ? T_TITLE + (LONG_OPENING ? 6.2 : 7) : T_TITLE + 0.4,
  ENDING = MY.outro ? 9.4 : 7.6, // a little longer when a logo follows
  HOME_STOPS = HOME_SCENE ? HOME_SCENE.stops : [],
  HOME_ROUTE = HOME_SCENE && route(HOME_STOPS.map(homeDistrictCenter)),
  HOME_CENTER = HOME_SCENE?.c,
  HOME_ZOOM = HOME_SCENE?.R;
let T_END = T_TRIPS;
for (const q of trips) {
  q.t0 = T_END;
  T_END += q.dur;
  q.t1 = T_END;
  q.fly = q.day ? 1 : q.far ? 3.1 : q.gu ? 1.9 : 1.75;
  q.back = q.day ? 0.9 : q.far ? 2.4 : q.gu ? 1.9 : 1.25;
  if (q.gu) {
    q.gc = q.gu.map((n) => districtCenter(q, n));
    const way = q.way || [q.ap[1], ...q.gc, q.ap[1]];
    q.L = route(way).P;
    q.stop = q.gc.map((_, i) => Math.round((160 * (q.at_way?.[i] ?? i + 1)) / (way.length - 1)));
  }
  q.O = route(q.o);
  q.B = route(q.r);
  // Kilometres by air: the way there, in between, and the way back. A train ride counts on the ground instead
  const [there, back, between] = q.air || [1, 1, 0];
  q.airThere = there ? q.O.km : 0;
  q.airBack = back ? q.B.km : 0;
  q.airBetween = between;
}
const DUR = T_END + ENDING,
  KM = d3.sum(trips, (q) => q.airThere + q.airBetween + q.airBack);
window.DUR = DUR;
window.KM = KM;
const GROUND = MY.ground || [],
  GS = GROUND.length ? GROUND.at(-1)[2] : 0,
  TOT = KM + GS;
// Distances are calculated in kilometres. PER_KM and UNIT are only for what the screen shows
const PER_KM = MY.units == "miles" ? 1 / 1.609344 : 1,
  UNIT = SAY.units[MY.units || "km"];
window.PER_KM = PER_KM;
window.GS = GS;
window.TOT = TOT;
window.land = () => {
  const d = (WIDE ? b.getImageData(660, 0, 1260, 900) : b.getImageData(0, 470, W, 1000)).data;
  let n = 0,
    k = 0;
  for (let i = 0; i < d.length; i += 4 * 97) {
    k++;
    if (d[i] > 60) n++;
  }
  return n / k;
};
window.plan = () => ({
  opening: OPENING,
  trips: trips.map((q) => ({
    n: q.n,
    a: q.a,
    b: q.b,
    day: !!q.day,
    days: q.days,
    far: !!q.far,
    gu: q.gu,
    areas: q.areas,
    path: q.path,
    GR: q.GR,
    cc: q.cc,
    city: q.city,
    c: q.c,
    o: q.o,
    r: q.r,
    t0: q.t0,
    t1: q.t1,
    via: q.via || {},
    air: q.air,
    legs: q.legs,
    okm: q.O.km,
    bkm: q.B.km,
  })),
  home: MY.home,
  homeScene: HOME_SCENE,
  stats: MY.stats,
  skip: MY.skip || [],
  shown: MY.shown || [],
  year: MY.year,
  names: Object.fromEntries(Object.entries(AREAS).map(([k, v]) => [k, v.list.map((g) => g.n)])),
  text: JSON.stringify(MY),
});
// Which countries these places are in. countries: beside a border counts for both. countriesInside: well inside only
const SHAPES = () =>
  (SHAPES.known ??= W10.objects.countries.geometries.map((g) => {
    const f = topojson.feature(W10, g);
    // one tiny island in the map data is drawn inside out and would contain the whole world
    if (f.geometry?.type == "MultiPolygon")
      f.geometry.coordinates = f.geometry.coordinates.filter(
        (c) => d3.geoArea({ type: "Polygon", coordinates: c }) < 2 * Math.PI,
      );
    return [g.id, f];
  }));
const countriesNear = (p) => [
  ...new Set(
    [0, 0.08, 0.2]
      .flatMap((r) =>
        [
          [1, 0],
          [-1, 0],
          [0, 1],
          [0, -1],
        ].map(([x, y]) => SHAPES().find(([, f]) => d3.geoContains(f, [p[0] + x * r, p[1] + y * r]))?.[0]),
      )
      .filter(Boolean),
  ),
];
window.countries = (ps) => [...new Set(ps.flatMap(countriesNear))];
window.countriesInside = (ps) => [...new Set(ps.map(countriesNear).flatMap((c) => (c.length == 1 ? c : [])))];
window.info = trips.map((q) => [q.n, Math.round(q.O.km), Math.round(q.B.km)]);
