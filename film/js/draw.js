let KM_AT_END = 0;
// The last number is rounded. The counter before it stays a little below, so that it can still grow at the end
const TOTAL = TOT * PER_KM,
  STEP = TOTAL < 2000 ? 10 : 100,
  LAST = Math.max(STEP, Math.round(TOTAL / STEP) * STEP);
// Under 100 with one decimal, so the counter also moves in a quiet month
const counted = (v) => (v < 99.95 ? Math.round(v * 10) / 10 : Math.round(v));
let SLOWER = 1;
// The largest size up to `size` at which the text is no wider than `width`
const fitted = (s, size, width) => {
  X.font = `${size}px Pen`;
  return size * Math.min(1, width / X.measureText(s).width);
};
// Where the names of districts go: on the district, or beside it with a dot when another name is in the way there.
// Decided once for the farthest view of a scene, so a name never jumps. Returns [dx, dy, beside] for each name
const spotsFor = (list, taken = []) => {
  const put = [...taken],
    spots = {};
  for (const { n, name, at, size, zoom, own } of list) {
    X.font = `${size}px Pen`;
    const w = X.measureText(name).width + 8,
      k = (zoom * Math.PI) / 180,
      free = ([dx, dy]) =>
        put.every((p) => {
          const x0 = (p.at[0] - at[0]) * Math.cos((at[1] * Math.PI) / 180) * k,
            y0 = (at[1] - p.at[1]) * k,
            // a station in the district itself: also free while the camera is still far away
            views = p.gate && Math.hypot(x0, y0) < 150 ? [1, 0.5, 0.1] : [1];
          return views.every((v) => clear(x0 * v + p.dx - dx, y0 * v + p.dy - dy, p));
        }),
      clear = (x, y, p) =>
        Math.abs(x) > (p.w + w) / 2 + 4 || y + p.size * 0.12 < -size * 0.62 - 4 || y - p.size * 0.62 > size * 0.12 + 4,
      below = [0, size * 0.62 + 16, 1],
      above = [0, -size * 0.12 - 16, 1],
      right = [w / 2 + 18, 14, 1],
      left = [-w / 2 - 18, 14, 1],
      farther = [
        [0, above[1] - size * 0.8, 1],
        [0, below[1] + size * 0.8, 1],
      ],
      ways = [...(own ? [[0, 66, 1]] : [[0, 14, 0], below]), above, right, left, ...farther];
    const way = ways.find(free) || ways[0];
    spots[n] = way;
    if (free(way)) put.push({ at, dx: way[0], dy: way[1], w, size });
  }
  return spots;
};
const tripSpots = (q) => {
  const names = [...new Set(q.gu)],
    zoomOf = (i) => q.legs?.find((g) => q.at_way[i] >= g.from && q.at_way[i] <= g.to)?.R || q.GR;
  X.font = "46px Pen";
  const airport = { at: q.ap[1], dx: 0, dy: 56, w: X.measureText(q.ap[0]).width + 8, size: 46, gate: 1 };
  return spotsFor(
    names.map((n) => ({
      n,
      name: q.labels?.[n] || n,
      at: districtCenter(q, n),
      size: 44,
      zoom: zoomOf(q.gu.indexOf(n)),
    })),
    [airport],
  );
};
const homeSize = (n) => (n == HOME_SCENE.main ? 66 : 52);
const homeSpots = () =>
  spotsFor(
    [...new Set(HOME_STOPS)].map((n) => ({
      n,
      name: HOME_SCENE.labels?.[n] || n,
      at: homeDistrictCenter(n),
      size: homeSize(n),
      zoom: HOME_ZOOM,
      own: !!HOME_SCENE.at,
    })),
  );
window.draw = (t) => {
  if (!KM_AT_END) {
    // the first call: see how far the counter gets before the ending
    KM_AT_END = 1;
    draw(T_END - 0.001);
    if (KMN > LAST - 20) SLOWER = Math.max(0.5, (LAST - 20) / KMN);
    draw(T_END - 0.001);
    KM_AT_END = KMN;
  }
  boxes.length = 0;
  const [c, R, ox, oy, roll] = opening(t),
    fin = t > T_END,
    cy = MAP_Y + oy + (fin ? -ease((t - T_END) / 1.8) * (WIDE ? 30 : 330) : 0),
    CX = MAP_X + ox + (WIDE && fin ? ease((t - T_END) / 1.8) * 70 : 0),
    RP = R * SCALE;
  BOIL = Math.floor(t * 7.5);
  // nothing may stay from the picture before: a film is drawn in pieces, in any order
  for (const g of [a, b, X]) {
    g.lineCap = g.lineJoin = "round";
    g.setLineDash([]);
  }
  for (const g of [a, b]) {
    g.globalAlpha = 1;
    g.fillStyle = "#000";
    g.fillRect(0, 0, W, H);
  }
  const P = d3
    .geoOrthographic()
    .rotate([-c[0], -c[1], roll])
    .scale(RP)
    .translate([CX, cy])
    .clipAngle(90)
    .precision(0.7);
  if (R > 1500)
    P.clipExtent([
      [-80, -80],
      [W + 80, H + 80],
    ]);
  const vis = (p) => d3.geoDistance(p, c) < 1.5;
  const fill = (o, A_, id) => {
    for (const [g, s] of [
      [a, A_],
      [b, rgb(id, 0, 0)],
    ]) {
      g.beginPath();
      d3.geoPath(P, g)(o);
      g.fillStyle = s;
      g.fill();
    }
  };
  // The sea stays paper, land gets green hatching
  if (R < 1500) {
    b.beginPath();
    b.arc(CX, cy, RP, 0, 7);
    b.fillStyle = rgb(0.2, 0, 0);
    b.fill();
    a.beginPath();
    a.arc(CX, cy, RP, 0, 7);
    a.fillStyle = rgb(0, 0.0, 0);
    a.fill();
    const s = a.createRadialGradient(CX - RP * 0.3, cy - RP * 0.35, RP * 0.5, CX, cy, RP * 1.02);
    s.addColorStop(0, "rgb(0,0,0)");
    s.addColorStop(0.72, "rgb(0,0,0)");
    s.addColorStop(1, "rgb(0,110,0)");
    a.fillStyle = s;
    a.fill();
  }
  const LAND = rgb(0.5, 0, 0.161);
  if (R < 2300) fill(LAND_WORLD, LAND, 0.5);
  else {
    const cq = trips.find((q) => q.land && t >= q.t0 && t < q.t1);
    if (cq) fill((cq.LX ||= pick(cq.land)), LAND, 0.5);
    const tk = HOME_SCENE && t > T_TITLE - 1 && t < T_TRIPS,
      sg = trips.find((q) => q.gu && t >= q.t0 && t < q.t1),
      big = R > 30000 && (tk || sg);
    if (R < 16000) fill(LAND_WORLD, LAND, 0.5);
    if (!big) fill(LAND_NEAR, LAND, 0.5);
    else {
      if (tk || R < 60000 || AREAS[(tk ? HOME_SCENE : sg).areas].under)
        fill(sg?.land ? (sg.LX ||= pick(sg.land)) : LAND_NEAR, LAND, 0.5);
      const A_ = AREAS[tk ? HOME_SCENE.areas : sg.areas],
        G = A_.list,
        on = new Set();
      if (tk) {
        const u = progress(t, T_TITLE + 1, T_TRIPS - 1.2);
        HOME_STOPS.forEach((n, i) => {
          if (u >= i / (HOME_STOPS.length - 1) - 0.02 && t > T_TITLE + 0.8) on.add(n);
        });
      } else {
        const n = progress(t, sg.t0 + sg.fly + 0.75, sg.t1 - sg.back - 0.15) * (sg.L.length - 1);
        sg.gu.forEach((g, i) => {
          if (n >= sg.stop[i] - 3) on.add(g);
        });
      }
      G.forEach((g, i) =>
        fill(
          g.g,
          on.has(g.n) ? (g.n == HOME_SCENE?.main ? rgb(0.5, 0, 0.121) : rgb(0.5, 0, 0.081)) : LAND,
          // outlines appear where this number changes. 0.5 is the land around the city, so no district may have it
          0.3 + (((i * 37) % 23) + ((i * 37) % 23 > 7)) / 40,
        ),
      );
      if (A_.river) fill(A_.river, rgb(0, 0, 0), 0.02);
    }
  }
  const line = (q, w, col, dash) => {
      a.save();
      a.beginPath();
      d3.geoPath(P, a)({ type: "LineString", coordinates: q });
      a.strokeStyle = col;
      a.lineWidth = w;
      a.lineCap = "round";
      a.lineJoin = "round";
      if (dash) a.setLineDash(dash);
      a.stroke();
      a.restore();
    },
    REDL = rgb(0.93, 0, 0),
    INKL = rgb(0, 0, 1);
  if (OPENING == "draw" && t < T_OPENED)
    trips.forEach((q, i) => {
      const u = easeInOut(progress(t, 0.95 + i * 0.16, 1.6 + i * 0.16));
      if (u > 0 && !q.day) line(q.O.cut(0, Math.max(0.002, u)), 7, REDL);
    });
  let km = 0,
    cur = null;
  const heads = [];
  for (const q of trips) {
    const f = q.t0 + q.fly,
      b_ = q.t1 - q.back;
    if (t >= q.t1) {
      km += q.airThere + q.airBetween + q.airBack;
      if (fin || R < 8000) {
        line(q.O.P, fin ? 7 : 4, fin ? REDL : rgb(0.5, 0, 0), fin ? 0 : [14, 16]);
      }
      continue;
    }
    if (t < q.t0) continue;
    cur = q;
    const o = easeInOut(progress(t, q.t0 + 0.1, f)),
      r = easeInOut(progress(t, b_ + (q.gu ? 0.45 : 0), q.t1 - 0.1));
    km += q.airThere * o + q.airBetween * progress(t, f, b_) + q.airBack * r;
    if (q.day) q.v = null;
    const near = R > 16000,
      nyc = q.far && R > 6500;
    if (!near) {
      if (o > 0 && !nyc)
        line(q.O.cut(0, Math.max(0.002, o)), r > 0 ? 4 : 8, r > 0 ? rgb(0.5, 0, 0) : REDL, r > 0 ? [14, 16] : [26, 18]);
      if (r > 0) line(q.B.cut(0, Math.max(0.002, r)), 8, REDL, [26, 18]);
    }
    if (q.v && o > 0 && (o < 1 || r > 0) && !(near && (o < 0.5 || r > 0.5)))
      heads.push([q, r > 0 ? q.B : q.O, r > 0 ? r : o]);
    if (q.L) {
      const u = q.gu ? progress(t, f + 0.75, b_ - 0.15) : progress(t, f + 0.45, b_ - 0.3),
        n = u * (q.L.length - 1),
        k = Math.floor(n),
        A = q.legs ? R > 8000 : q.gu ? R > 30000 : near || R > 12000;
      q.lu = u;
      if (u > 0 && A) {
        let pt = q.L.slice(0, k + 1);
        if (k < q.L.length - 1)
          pt.push([
            q.L[k][0] + (q.L[k + 1][0] - q.L[k][0]) * (n - k),
            q.L[k][1] + (q.L[k + 1][1] - q.L[k][1]) * (n - k),
          ]);
        const z = pt.map(P).filter(Boolean),
          g = a;
        g.beginPath();
        d3.line().curve(d3.curveCatmullRom.alpha(0.5)).context(g)(z);
        g.strokeStyle = REDL;
        g.lineWidth = 9;
        g.lineCap = g.lineJoin = "round";
        g.stroke();
        // which way the vehicle looks: where it came from, farther back while it moves straight up or down
        const e = z[z.length - 1];
        let j = Math.max(0, z.length - 9);
        while (j > 0 && Math.abs(e[0] - z[j][0]) <= 6) j--;
        q.now = [pt[pt.length - 1], e, e[0] - z[j][0]];
      } else q.now = null;
    }
  }
  if (HOME_SCENE && t > T_TITLE + 0.8 && t < T_TRIPS - 0.6) {
    const u = progress(t, T_TITLE + 1, T_TRIPS - 1.2);
    if (u > 0) line(HOME_ROUTE.cut(0, Math.max(0.002, u)), 7, REDL, [22, 16]);
  }
  const dot = (p, s = 11) => {
    if (!vis(p)) return;
    const z = P(p);
    if (!z) return;
    a.beginPath();
    a.arc(z[0], z[1], s, 0, 7);
    a.fillStyle = INKL;
    a.fill();
    return z;
  };
  const labels = [];
  if (R < 16000) {
    const z = dot(HOME_AT, 10);
    if (z && t > { orbit: 0.5, roll: 1.5, fly: 3.9, draw: 1.4 }[OPENING])
      labels.push([HOME_INFO.n, z[0] + (fin ? -22 : 20), z[1] + (fin ? 46 : 44), fin ? "right" : "left"]);
  }
  // closer in, the named places take over from the one name of the trip
  if (cur?.city && R < (cur.c ? 12000 : 20000)) {
    const [nm, p] = cur.city,
      z = (t > cur.t0 + cur.fly * 0.5 || (cur.far && R < 900)) && dot(p, 11);
    if (z) labels.push([nm, z[0] - 20, z[1] - 20, "right"]);
  }
  if (fin && trips.length) {
    const z = dot(FARTHEST.city[1], 10);
    if (z && t > T_END + 1.4) labels.push([FARTHEST.city[0], z[0] + 18, z[1] + 44, "left"]);
  }
  if (cur?.gu && R > 45000) {
    const spots = (cur.spots ??= tripSpots(cur));
    const z = dot(cur.ap[1], 12);
    if (z) labels.push([cur.ap[0], z[0], z[1] + 56, "center", 46]);
    for (const n of new Set(cur.gu)) {
      const [dx, dy, beside] = spots[n],
        y = P(districtCenter(cur, n));
      if (beside) dot(districtCenter(cur, n), 7);
      labels.push([cur.labels?.[n] || n, y[0] + dx, y[1] + dy, "center", 44]);
    }
  }
  if (HOME_SCENE && t > T_TITLE && t < T_TRIPS && R > (HOME_SCENE.at ? 20000 : 70000))
    for (const n of new Set(HOME_STOPS)) {
      const [dx, dy, beside] = (HOME_SCENE.spots ??= homeSpots())[n],
        y = P(homeDistrictCenter(n));
      if (HOME_SCENE.at || beside) dot(homeDistrictCenter(n), HOME_SCENE.at ? 9 : 7);
      labels.push([HOME_SCENE.labels?.[n] || n, y[0] + dx, y[1] + dy, "center", homeSize(n)]);
    }
  if (cur?.c && R > 12000)
    for (const [nm, p, up] of cur.c) {
      const z = dot(p, 9);
      if (z)
        labels.push([
          nm,
          up ? z[0] : z[0] - 24,
          up < 0 ? z[1] - 26 : up ? z[1] + 66 : z[1] + 14,
          up ? "center" : "right",
        ]);
    }
  const others = t < T_TRIPS ? t > T_TITLE && HOME_SCENE?.near : cur?.near;
  if (others && R > Math.max(12000, (t < T_TRIPS ? HOME_ZOOM : cur.GR || 0) * 0.5))
    for (const [nm, p] of others) {
      const z = dot(p, 5);
      if (z) labels.push([nm, z[0], z[1] + 42, "center", 36, FAINT]);
    }
  // A few waves on the sea. They stick to the map and avoid land
  if (R > 1500) {
    a.strokeStyle = rgb(0, 0, 0.62);
    a.lineWidth = 3.5;
    a.lineCap = "round";
    const st = R > 60000 ? (0.16 * 42000) / R : R > 16000 ? 0.16 : cur?.far ? 1.6 : 3.2;
    for (let i = WIDE ? -9 : -5; i <= (WIDE ? 9 : 5); i++)
      for (let j = -7; j <= 7; j++) {
        const lo = (Math.round(c[0] / st) + i) * st,
          la = (Math.round(c[1] / st) + j) * st,
          h = Math.abs(Math.sin((lo * 127.1) / st + (la * 311.7) / st) * 43758.5) % 1;
        if (h > 0.34) continue;
        const z = P([lo + h * st, la + h * 0.7 * st]);
        if (!z || z[0] < WAVE_BOX[0] || z[0] > WAVE_BOX[1] || z[1] < WAVE_BOX[2] || z[1] > WAVE_BOX[3]) continue;
        const px = b.getImageData(Math.round(z[0]), Math.round(z[1]), 1, 1).data[0],
          p2 = b.getImageData(clamp(Math.round(z[0] + 34), 0, W - 1), Math.round(z[1]), 1, 1).data[0];
        if (px > 60 || p2 > 60) continue;
        a.beginPath();
        a.moveTo(z[0] - 18, z[1]);
        a.quadraticCurveTo(z[0] - 9, z[1] - 13, z[0], z[1]);
        a.quadraticCurveTo(z[0] + 9, z[1] - 13, z[0] + 18, z[1]);
        a.stroke();
      }
  }
  // Which day of the year this moment is, and how many km had been covered by then
  let kd = HOME_SCENE
    ? [
        [0, 0],
        [0.5, 0],
        [T_TITLE + 0.6, Math.min(20, dayOfYear(...HOME_SCENE.until) / 3)],
        [T_TRIPS - 0.3, dayOfYear(...HOME_SCENE.until)],
      ]
    : [
        [0, 0],
        [0.5, 0],
      ];
  for (const q of trips)
    kd.push(
      [q.t0 + 0.25, q.day ? kd.at(-1)[1] + (dayOfYear(...q.b) - kd.at(-1)[1]) * 0.12 : dayOfYear(...q.a)],
      [q.t1 - 0.25, dayOfYear(...q.b)],
    );
  kd.push([T_END + 1.5, 364], [1e6, 364]);
  let i = 0;
  while (t > kd[i + 1][0]) i++;
  const day = kd[i][1] + (kd[i + 1][1] - kd[i][1]) * progress(t, kd[i][0], kd[i + 1][0]),
    bx = (d) => 90 + (BAR_W * d) / 364,
    by = BAR_Y;
  {
    let d0 = 0,
      g0 = 0,
      g = GS;
    for (const [m, d, v] of GROUND) {
      const e = dayOfYear(m, d);
      if (day < e) {
        g = g0 + (v - g0) * progress(day, d0, e);
        break;
      }
      d0 = e;
      g0 = v;
    }
    km += g;
  }
  km *= SLOWER;
  if (!fin) window.KMN = counted(km * PER_KM);
  // Hand both canvases to the pencil shader
  gl.activeTexture(gl.TEXTURE0);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvasA);
  gl.activeTexture(gl.TEXTURE1);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvasB);
  const an = P(
    (R > 16000 && (cur?.cc || (t < T_TRIPS && HOME_CENTER))) || (cur?.far && R > 5000 ? cur.city[1] : HOME_AT),
  ) || [CX, cy];
  gl.uniform2f(U("uPan"), an[0] % 6000, (H - an[1]) % 6000);
  gl.uniform1f(U("uSeed"), 1 + (BOIL % 5) * 1.37);
  gl.viewport(0, 0, W, H);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  X.globalAlpha = 1;
  X.drawImage(pencilCanvas, 0, 0);
  if (OPENING == "draw" && t < 1.35) {
    const u = ease(progress(t, 0.05, 1.3)),
      e = -Math.PI / 2 + u * 6.283;
    X.save();
    X.fillStyle = PAPER;
    X.beginPath();
    X.moveTo(CX, cy);
    X.arc(CX, cy, RP + 60, e, -Math.PI / 2 + 6.2832);
    X.closePath();
    X.fill();
    X.restore();
    drawPencil(CX + Math.cos(e) * RP, cy + Math.sin(e) * RP);
  }
  // Fade back to bare paper where text will sit
  let s = WIDE ? X.createLinearGradient(0, 0, 900, 0) : X.createLinearGradient(0, 0, 0, 520);
  s.addColorStop(0, "rgba(241,235,218,1)");
  s.addColorStop(0.7, "rgba(241,235,218,.86)");
  s.addColorStop(1, "rgba(241,235,218,0)");
  if (t > (HOME_SCENE ? T_TITLE : T_TRIPS) - 0.6 && !fin) {
    X.fillStyle = s;
    WIDE ? X.fillRect(0, 0, 900, H) : X.fillRect(0, 0, W, 520);
  }
  s = WIDE ? X.createLinearGradient(0, 850, 0, 935) : X.createLinearGradient(0, 1440, 0, 1640);
  s.addColorStop(0, "rgba(241,235,218,0)");
  s.addColorStop(1, "rgba(241,235,218,1)");
  X.fillStyle = s;
  X.fillRect(0, WIDE ? 850 : 1440, W, 480);
  if (fin && !GLOBE_AT_END) {
    const k = ease(progress(t, T_END + 0.9, T_END + 1.6)),
      g = WIDE ? X.createLinearGradient(1080, 0, 860, 0) : X.createLinearGradient(0, 1000, 0, 1110);
    g.addColorStop(0, "rgba(241,235,218,0)");
    g.addColorStop(1, `rgba(241,235,218,${k})`);
    X.fillStyle = g;
    WIDE ? X.fillRect(0, 0, 1080, H) : X.fillRect(0, 1000, W, 920);
  }
  const put = [];
  for (const l of labels) {
    const z = l[4] || 50;
    X.font = `${z}px Pen`;
    const w = X.measureText(l[0]).width + 8;
    if (l[1] < -20 || l[1] > W + 20) continue; // the place itself is outside the picture
    if (l[3] == "right" && l[1] - w < 12) ((l[1] += 44), (l[3] = "left"));
    else if (l[3] == "left" && l[1] + w > W - 12) ((l[1] -= 44), (l[3] = "right"));
    else if (l[3] == "center") l[1] = clamp(l[1], w / 2 + 12, W - w / 2 - 12);
    if (l[3] == "left") l[1] = Math.max(l[1], 12);
    if (l[3] == "right") l[1] = Math.min(l[1], W - 12);
    const x = l[3] == "center" ? l[1] - w / 2 : l[3] == "right" ? l[1] - w : l[1],
      B = [x, l[2] - z * 0.62, x + w, l[2] + z * 0.12];
    // while the camera moves from city to city, names outside the clear part of the map are left out
    const [x0, x1, y0, y1] = WIDE ? [620, W - 20, 20, 850] : [20, W - 20, 430, 1480];
    if ((cur?.legs || l[5]) && R > 12000 && (B[0] < x0 || B[2] > x1 || B[1] < y0 || B[3] > y1)) continue;
    if (put.some((p) => p[0] < B[2] && B[0] < p[2] && p[1] < B[3] && B[1] < p[3])) continue;
    put.push(B);
    text(l[0], l[1], l[2], z, l[5] || INK, l[3]);
  }
  // Vehicles
  for (const [q, rt, u] of heads) {
    const p = rt.at(u);
    if (!vis(p)) continue;
    const z = P(p),
      y = P(rt.at(Math.min(1, u + 0.02))) || z,
      w = P(rt.at(Math.max(0, u - 0.02))) || z,
      dx = y[0] - w[0],
      dy = y[1] - w[1],
      g = Math.min(1, u / 0.1, (1 - u) / 0.1),
      L = dx < 0;
    sprite(q.v, z[0], z[1] - 26 * g + Math.sin(t * 6) * 4, (q.v == "plane" ? 250 : 215) * (0.45 + 0.55 * g), {
      flip: L,
      rot: clamp(Math.atan2(dy, Math.abs(dx)), -0.5, 0.5) * (L ? -1 : 1) * 0.8,
      op: clamp(g * 4),
    });
  }
  if (cur) {
    const q = cur,
      f = q.t0 + q.fly,
      b_ = q.t1 - q.back;
    if (q.loc && t > f - 0.1 && t < b_ + 0.2) {
      const z = P(q.city[1]),
        A = ease(progress(t, f - 0.05, f + 0.35)) * (1 - ease(progress(t, b_ - 0.1, b_ + 0.2))),
        u = progress(t, f, b_);
      sprite(
        q.loc,
        z[0] + (q.far ? -330 + 190 * u : 30 + 60 * u),
        z[1] + (q.far ? 150 : 165) + Math.abs(Math.sin(t * 9)) * -5,
        q.far ? 270 : 230,
        { op: A },
      );
    }
    if (q.now) {
      const [p, z, dx] = q.now,
        sea = q.sea && p[0] < q.sea,
        nv = q.lvs ? q.lvs[q.lu < (q.stop[0] ?? 40) / 160 ? 0 : q.lu > (q.stop.at(-1) ?? 120) / 160 ? 2 : 1] : q.lv,
        L = dx < -6,
        A = ease(progress(t, f + 0.35, f + 0.7)) * (1 - ease(progress(t, b_ - 0.25, b_ + 0.05)));
      sprite(sea ? "paperboat" : nv, z[0], z[1] - 44 + Math.sin(t * (sea ? 5 : 13)) * (sea ? 7 : 3), sea ? 200 : 170, {
        flip: L,
        rot: sea ? Math.sin(t * 4) * 0.07 : 0,
        op: A,
      });
    }
    const A = ease(progress(t, q.t0 + 0.05, q.t0 + 0.5)) * (1 - ease(progress(t, q.t1 - 0.35, q.t1 - 0.02)));
    text(q.k, 92, 190, 54, INK, "left", A);
    text(q.n, 86, 330, fitted(q.n, 172, TITLE_W), INK, "left", A);
    text(q.when, 92, 408, 62, RED, "left", A);
  }
  if (HOME_SCENE && t > T_TITLE - 0.2 && t < T_TRIPS) {
    const A = ease(progress(t, T_TITLE + 0.2, T_TITLE + 0.7)) * (1 - ease(progress(t, T_TRIPS - 0.5, T_TRIPS - 0.05)));
    text(HOME_SCENE.k, 92, 190, 54, INK, "left", A);
    text(HOME_SCENE.n, 86, 330, fitted(HOME_SCENE.n, 172, TITLE_W), INK, "left", A);
    text(HOME_SCENE.sub, 92, 408, fitted(HOME_SCENE.sub, 62, TITLE_W), RED, "left", A);
    const u = progress(t, T_TITLE + 1, T_TRIPS - 1.2),
      p = HOME_ROUTE.at(u),
      z = P(p),
      y = P(HOME_ROUTE.at(Math.min(1, u + 0.01))),
      dx = y[0] - z[0];
    sprite(u < 0.36 ? "metro" : u < 0.7 ? "bike" : "scooter", z[0], z[1] - 58 + Math.sin(t * 12) * 3, 185, {
      flip: u < 1 && dx < 0,
      op: ease(progress(t, T_TITLE + 0.7, T_TITLE + 1)) * (1 - ease(progress(t, T_TRIPS - 1.1, T_TRIPS - 0.8))),
    });
  }
  const I0 = HOME_SCENE ? T_TITLE : T_TRIPS;
  if (t < I0) {
    const A = ease(progress(t, 0.15, 0.7)) * (1 - ease(progress(t, I0 - 0.75, I0 - 0.15)));
    if (WIDE) {
      text(MY.title, 86, 330, fitted(MY.title, 150, 720), INK, "left", A);
      text(MY.sub, 92, 420, fitted(MY.sub, 64, 720), RED, "left", A);
    } else {
      text(MY.title, 540, 240, fitted(MY.title, 150, 960), INK, "center", A);
      text(MY.sub, 540, 330, fitted(MY.sub, 64, 960), RED, "center", A);
    }
    const u = progress(t, 0.3, T_TITLE - 0.2);
    X.save();
    if (OPENING == "orbit")
      for (const [n, ph, w] of [
        ["balloon", 0.0, 190],
        ["paperplane", 0.33, 240],
        ["plane", 0.66, 260],
      ]) {
        const g = ph * 6.28 + u * 2.4 + 2.6,
          x = MAP_X + Math.cos(g) * 455,
          y = MAP_Y + Math.sin(g) * 430;
        sprite(n, x, y, w, { flip: Math.sin(g) > 0, op: A });
      }
    X.restore();
  }
  // The year bar along the bottom
  const wobblyLine = (x0, x1, y, w, col) => {
    X.strokeStyle = col;
    X.lineWidth = w;
    X.lineCap = "round";
    X.beginPath();
    x1 = Math.max(x1, x0 + 6);
    for (let x = x0, k = 0; x <= x1 + 0.1; x += Math.max(3, (x1 - x0) / 40), k++) {
      const j = Math.sin(k * 2.3 + (BOIL % 3) * 1.7) * 1.6;
      k ? X.lineTo(x, y + j) : X.moveTo(x, y + j);
    }
    X.stroke();
  };
  wobblyLine(90, 90 + BAR_W, by, 5, INK);
  for (let m = 1; m <= 12; m++) {
    const mx = bx((dayOfYear(m, 1) + (m < 12 ? dayOfYear(m + 1, 1) : 365)) / 2),
      on = !fin && d3.timeDay.offset(new Date(MY.year, 0, 1), Math.floor(day)).getMonth() + 1 == m;
    text(SAY.yearBar[m - 1], mx, by + 62, on ? 50 : 40, on ? RED : INK, "center", on ? 1 : 0.7, 0);
  }
  for (const q of trips) {
    const p = dayOfYear(...q.a),
      e = dayOfYear(...q.b);
    if (day > p) wobblyLine(bx(p), Math.max(bx(p) + 1, bx(Math.min(e, day))), by, 17, RED);
  }
  if (!fin) {
    sprite("train", bx(day), by - 44, 118, {});
    if (t > 0.3) {
      const A = ease(progress(t, 0.3, 0.8)),
        n = counted(km * PER_KM).toLocaleString("en", { minimumFractionDigits: km * PER_KM < 99.95 ? 1 : 0 });
      X.font = "118px Pen";
      const w = X.measureText(n).width;
      text(n, 90, KM_Y, 118, INK, "left", A);
      text(UNIT, 90 + w + 18, KM_Y, 62, INK, "left", A);
    }
  } else {
    const lines = !GS ? SAY.aroundTheEarthByAir : KM ? SAY.aroundTheEarth : SAY.aroundTheEarthOnTheGround;
    const S = (k) => ease(progress(t, T_END + 1.6 + k * 0.32, T_END + 2.2 + k * 0.32));
    {
      const u = ease(progress(t, T_END + 0.15, T_END + 1.9)),
        gap = LAST - KM_AT_END,
        n = Math.round(LAST - gap * (1 - progress(t, T_END, DUR - 1.1)) ** (gap < 120 ? 1 : 1.6)),
        z = 118 + 50 * u;
      window.KMN = n;
      const distance = n.toLocaleString("en"),
        s = u > 0.6 ? SAY.about.replace("{distance}", distance).replace("{unit}", UNIT) : `${distance} ${UNIT}`,
        size = fitted(s, z, WIDE ? 800 : 880);
      X.font = `${size}px Pen`;
      const w = X.measureText(s).width;
      text(
        s,
        (90 + w / 2) * (1 - u) + (WIDE ? 480 : 540) * u,
        KM_Y - (WIDE ? 470 : lines.length > 1 ? 440 : 420) * u,
        size,
        u > 0.5 ? RED : INK,
        "center",
        1,
      );
    }
    window.KMN ??= 0;
    {
      // One line, or two when the language needs more room. The last line stays where it is, the others go above it
      const rounded = (v) => (Math.round((v * PER_KM) / STEP) * STEP).toLocaleString("en"),
        facts = {
          laps: GS ? (TOT / 40075).toFixed(2) : (KM / 40075).toFixed(1),
          air: rounded(KM),
          ground: rounded(GS),
        },
        size = lines.length > 1 ? (WIDE ? 50 : 58) : WIDE ? 54 : 66;
      lines.forEach((line, i) =>
        text(
          line.replace(/{(\w+)}/g, (_, k) => facts[k]),
          WIDE ? 480 : 540,
          (WIDE ? 425 : 1268) + (i - lines.length + 1) * size * 1.08 + (lines.length > 1 ? 32 : 0),
          size,
          INK,
          "center",
          S(0),
        ),
      );
    }
    MY.stats.forEach(({ label, value }, k) => {
      const x = WIDE ? 210 + k * 270 : 200 + k * 340,
        y = WIDE ? 590 : 1400;
      text(value, x, y, 112, INK, "center", S(1 + k));
      text(label, x, y + 58, 50, INK, "center", S(1 + k));
    });
    const all = [
      "paperplane",
      "taxi",
      "paperboat",
      "bus",
      "bike",
      "train",
      "scooter",
      "metro",
      "ferry",
      "shoes",
      "plane",
      "balloon",
    ];
    all.forEach((n, k) => {
      const x = -200 + (t - T_END - 1.5) * (WIDE ? 760 : 600) - k * 235;
      if (x > -200 && x < W + 200) sprite(n, x, (WIDE ? 868 : 1612) + Math.abs(Math.sin(t * 8 + k)) * -9, 205);
    });
    if (MY.outro) smallLogo(MY.outro, t - T_END - 7.2);
  }
  if (t < 0.35) {
    X.globalAlpha = 1 - t / 0.35;
    X.fillStyle = PAPER;
    X.fillRect(0, 0, W, H);
  }
  X.globalAlpha = 1;
};
