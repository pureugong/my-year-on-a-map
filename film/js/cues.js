window.cues = (() => {
  const o = [],
    p = (s, t, d, g = 0) => o.push([s, +t.toFixed(3), d, g]);
  p("pencil", 0.2, 1.5);
  if (OPENING == "orbit") {
    p("balloon", 0.5, 2.4, -3);
    p("paper", 1.4, 2);
  } else if (OPENING == "roll") {
    p("map", 0.1, 1.2);
    p("stamp", 0.62, 0.4, -6);
    p("stamp", 1.1, 0.4, -9);
  } else if (OPENING == "fly") {
    p("jet", 0, 4, 2);
    p("map", 2.5, 1.2, -2);
  } else {
    p("pencil", 1, 1.5);
    p("paper", 1.5, 1.8);
  }
  if (HOME_SCENE) {
    const a = T_TITLE + 1,
      w = T_TRIPS - 1.2 - a,
      seen = new Set();
    p("map", T_TITLE - 0.7, 1.2);
    p("metro", a - 0.2, w * 0.36);
    p("bike", a + w * 0.36, w * 0.34);
    p("scooter", a + w * 0.7, w * 0.36);
    HOME_STOPS.forEach((n, i) => {
      if (!seen.has(n)) {
        seen.add(n);
        p("shade", a + (w * i) / (HOME_STOPS.length - 1), 0.8, -4);
      }
    });
    p("map", T_TRIPS - 1.1, 1.2, -3);
  }
  const S = { paperplane: "paper", plane: "jet", paperboat: "water" },
    nm = (v) => S[v] || v;
  for (const q of trips) {
    const f = q.t0 + q.fly,
      b = q.t1 - q.back,
      z = f + (q.gu ? 0.75 : 0.45),
      w = b - (q.gu ? 0.15 : 0.3) - z;
    p("pencil", q.t0 + 0.05, 1.2, -2);
    if (!q.day) {
      p(nm(q.v), q.t0 + 0.15, q.fly + 0.4);
      p(nm(q.v), b + (q.gu ? 0.45 : 0), q.back - (q.gu ? 0.4 : 0), -2);
    }
    if (q.gu) {
      p("map", f - 0.3, 1.2, -2);
      const c = [0, (q.stop[0] ?? 40) / 160, (q.stop.at(-1) ?? 120) / 160, 1];
      q.lvs.forEach((v, i) => c[i + 1] - c[i] > 0.02 && p(nm(v), z + w * c[i], Math.max(1, w * (c[i + 1] - c[i]))));
      const seen = new Set();
      q.gu.forEach((n, i) => {
        if (!seen.has(n) && q.stop[i] > (q.stop[i - 1] || 0)) {
          seen.add(n);
          p("shade", z + (w * q.stop[i]) / 160, 0.8, -4);
        }
      });
    } else if (q.L) {
      p(nm(q.lv), z, w * 0.5);
      if (q.sea) {
        const i = q.L.findIndex((g) => g[0] < q.sea),
          j = q.L.findLastIndex((g) => g[0] < q.sea);
        if (i >= 0) p("water", z + (w * i) / (q.L.length - 1), Math.max(1.4, (w * (j - i)) / (q.L.length - 1)));
      }
    } else if (q.loc) p(nm(q.loc), f, b - f);
  }
  p("map", T_END + 0.1, 1.2);
  MY.stats.concat(0).forEach((_, k) => p("stamp", T_END + 1.75 + k * 0.32, 0.6));
  p("train", T_END + 3.4, 3.2);
  p("bike", T_END + 5.4, 2.4, -2);
  return o;
})();
window.ready = Promise.all([
  document.fonts.load("40px Pen"),
  ...Object.values(SPRITES)
    .flat()
    .map((i) => i.decode()),
]).then(() => 1);
