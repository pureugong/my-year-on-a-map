const clamp = (v, p = 0, q = 1) => Math.max(p, Math.min(q, v)),
  ease = (t) => {
    t = clamp(t);
    return t * t * t * (t * (6 * t - 15) + 10);
  },
  progress = (t, p, q) => clamp((t - p) / (q - p)),
  easeInOut = (t) => {
    t = clamp(t);
    return t * t * (3 - 2 * t);
  };
// Is there next to nothing but sea in this view? Looks at 81 spots around the middle
function onlySea(center, R) {
  const step = 0.6 / R / (Math.PI / 180);
  let land = 0;
  for (let i = -4; i <= 4; i++)
    for (let j = -4; j <= 4; j++)
      if (d3.geoContains(LAND_WORLD, [center[0] + i * step * 180, center[1] + j * step * 150])) land++;
  return land < 4;
}
// Home on a small island: from far away there would be nothing but sea, so stay close and end with the whole globe
const ISLAND = onlySea(HOME_INFO.view, HOME_INFO.R || 3000);
const HOME = ISLAND ? HOME_AT : HOME_INFO.view,
  HOME_R = ISLAND ? 15500 : HOME_INFO.R || 3000,
  KEYS = [
    [0, [HOME_AT[0] + 10, HOME_AT[1] - 12], 440],
    [(HOME_SCENE ? T_TITLE : T_TRIPS) - 1, [HOME_AT[0], HOME_AT[1] - 3], 560],
    ...(HOME_SCENE
      ? [
          [T_TITLE + 0.9, HOME_CENTER, HOME_ZOOM],
          [T_TRIPS - 0.9, HOME_CENTER, HOME_ZOOM * 1.05],
        ]
      : []),
  ];
// Several cities in one trip: close to each one in turn, and farther out on the way when they are far apart
function tour(q, from, to) {
  const at = (i) => from + ((to - from) * i) / (q.way.length - 1),
    keys = [];
  q.legs.forEach((g, i) => {
    const before = q.legs[i - 1];
    if (before?.out) keys.push([at((before.to + g.from) / 2), before.out, before.R_out]);
    keys.push([at(g.from), g.c, g.R], [at(g.to + 0.4), g.c, g.R * 1.03]);
  });
  return keys;
}
for (const q of trips) {
  const s = q.t0,
    f = s + q.fly,
    b_ = q.t1 - q.back;
  const F2 =
    q.gu || (q.L && q.cc)
      ? [
          [f + 0.75, q.cc, q.GR],
          ...(q.legs ? tour(q, f + 0.75, b_ - 0.15) : []),
          ...(q.cc2
            ? [
                [f + 2, q.cc2, q.GR2],
                [b_ - 1.1, q.cc2, q.GR2 * 1.03],
              ]
            : []),
          [b_ - 0.05, q.cc, q.GR * 1.02],
        ]
      : !q.city
        ? 0
        : [
            [f + 0.6, q.city[1], q.R],
            [b_, q.city[1], q.R * 1.2],
          ];
  // From one small island to another: the whole globe on the way, not an empty sea
  if (q.far || (ISLAND && q.fly && onlySea(q.mid || HOME, q.R)))
    KEYS.push(
      [s, HOME, HOME_R],
      [s + q.fly * 0.42, q.O.at(0.4), 450],
      [s + q.fly * 0.75, q.O.at(0.72), 560],
      ...F2,
      [b_ + q.back * 0.45, q.B.at(0.45), 450],
      [q.t1, HOME, HOME_R * 0.9],
    );
  else if (q.gu)
    KEYS.push(
      [s, HOME, HOME_R],
      [f - 0.25, q.mid || HOME, q.R],
      ...(q.cc2 || q.legs
        ? F2
        : [
            [f + 0.75, q.cc, q.GR],
            [b_ - 0.05, q.cc, q.GR * 1.05],
          ]),
      [b_ + 0.7, q.mid || HOME, q.R],
      [q.t1, HOME, HOME_R],
    );
  else if (q.L)
    KEYS.push(
      [s, HOME, HOME_R],
      [s + q.fly * 0.62, q.mid || q.O.at(0.5), q.R],
      [f + 0.75, q.cc, q.GR],
      [b_ - 0.1, q.cc, q.GR * 1.05],
      [b_ + q.back * 0.7, q.mid || q.O.at(0.5), q.R],
      [q.t1, HOME, HOME_R],
    );
  else KEYS.push([s, HOME, HOME_R], [f, q.mid || HOME, q.R], [b_, q.mid || HOME, q.R * 1.05], [q.t1, HOME, HOME_R]);
}
const FARTHEST =
    trips.filter((q) => q.far)[0] ||
    trips.reduce((a, b) => (a.O.km > b.O.km ? a : b), {
      city: [HOME_INFO.n, HOME_AT],
      O: { km: 0, at: () => HOME_AT },
    }),
  GLOBE_AT_END = !!FARTHEST.far || ISLAND,
  END_CENTER =
    MY.endView ||
    (GLOBE_AT_END
      ? toLonLat(toXYZ(FARTHEST.O.at(0.45)).map((v, i) => v + toXYZ([HOME_AT[0] + 40, 10])[i] * 0.35))
      : HOME),
  END_ZOOM = GLOBE_AT_END ? 450 : HOME_R * 0.62;
KEYS.push(
  [T_END + 1.8, END_CENTER, END_ZOOM],
  [DUR, [END_CENTER[0] + (GLOBE_AT_END ? 12 : 0), END_CENTER[1]], END_ZOOM],
);
function cam(t) {
  let i = 0;
  while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  const p = KEYS[i],
    q = KEYS[i + 1],
    u = ease(progress(t, p[0], q[0]));
  const R0 = p[2],
    R1 = q[2],
    Rn = Math.exp(Math.log(R0) * (1 - u) + Math.log(R1) * u),
    w = Math.max(R0, R1) > 30000 && Math.abs(Math.log(R1 / R0)) > 0.5 ? (1 - R0 / Rn) / (1 - R0 / R1) : u;
  return [
    d3.geoDistance(p[1], q[1]) < 1e-6 ? p[1] : d3.geoInterpolate(p[1], q[1])(w),
    Math.exp(Math.log(p[2]) * (1 - u) + Math.log(q[2]) * u),
  ];
}
// Opening shot. MY.opening: fly (skim low, then rise), roll (the globe rolls in),
// draw (a pencil draws it, then the routes grow), orbit (vehicles circle the globe)
const T_OPENED = HOME_SCENE ? T_TITLE : T_TRIPS,
  out3 = (u) => 1 - (1 - clamp(u)) ** 3,
  lerp = (p, q, u) => p + (q - p) * u;
function opening(t) {
  const [c, R] = cam(t);
  if (OPENING == "orbit" || t >= T_OPENED) return [c, R, 0, 0, 0];
  const m = ease(progress(t, T_OPENED - 1.15, T_OPENED - 0.05));
  let c1,
    R1,
    x = 0,
    y = 0,
    g = 0;
  if (OPENING == "roll") {
    const u = progress(t, 0.1, 2.1),
      e = out3(u),
      b = 1.12 * Math.exp(-3.2 * u) * Math.sin(u * 9);
    x = -1150 * (1 - e) + 60 * b;
    R1 = 440;
    g = -(1 - e) * 175 + b * 7;
    c1 = [HOME_AT[0] + 34 - (1 - e) * 170 - t * 9, HOME_AT[1] - 14 * e - 6];
    y = -Math.abs(Math.sin(u * Math.PI * 2.5)) * 150 * (1 - u) ** 1.6;
  } else if (OPENING == "fly") {
    const u = progress(t, 0, 4),
      r = ease(progress(t, 2.3, 4.15));
    R1 = Math.exp(lerp(Math.log(1420), Math.log(500), r));
    y = lerp(1330, 0, r);
    g = lerp(-20 * Math.cos(u * 4.4), 0, r);
    const w = 1 - (1 - u) ** 1.7;
    c1 = [HOME_AT[0] - 112 + 112 * w + 8 * r, lerp(HOME_AT[1] - 34, HOME_AT[1] - 8, w) + 7 * Math.sin(u * 5) * (1 - u)];
  } else {
    const u = ease(progress(t, 0.2, 2.5)),
      f = FARTHEST.far ? toLonLat(toXYZ(FARTHEST.O.at(0.62))) : [HOME_AT[0] + 70, 20];
    c1 = d3.geoInterpolate(f, [HOME_AT[0] + 6, HOME_AT[1] - 6])(u);
    R1 = lerp(400, 470, u);
    g = lerp(-26, 0, u);
  }
  const q = d3.geoInterpolate(c1, c)(m);
  return [q, Math.exp(lerp(Math.log(R1), Math.log(R), m)), x * (1 - m), y * (1 - m), g * (1 - m)];
}
