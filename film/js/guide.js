// The how-to guide, part 3: seven steps from Google Maps to the finished film
const G = WORDS[MY.language || "en"].guide;
const T_FIRST = 2.8,
  STEP = 3.4,
  T_SAVE = T_FIRST + STEP * 5,
  T_HAND = T_SAVE + 4.8,
  T_CLOSE = T_HAND + 8.2,
  OUTRO = MY.outro,
  T_END = T_CLOSE + (OUTRO ? 5.4 : 0);
window.DUR = T_END;
window.KM = 0;
window.info = "";
const stepAt = (i) => (i < 5 ? T_FIRST + STEP * i : i == 5 ? T_SAVE : T_HAND);
let SCREENS = [];
const IMAGES = {},
  load = (n, s) => (IMAGES[n] = Object.assign(new Image(), { src: s }));
for (const n of "abc") load(n, `howto/${n}.jpg`);
for (const n of ["train", "paperplane"]) for (let i = 0; i < 3; i++) load(n + i, `sprites/${n}${i}.png`);
// The pencil comes in, marks the spot (from a to b) and taps it (at p)
function mark(kind, B, t, a, b, p, off, z = 1) {
  const u = ease(progress(t, a, b)),
    cx = (B[0] + B[2]) / 2,
    cy = (B[1] + B[3]) / 2,
    rx = (B[2] - B[0]) / 2,
    ry = (B[3] - B[1]) / 2;
  let tip = [cx, cy];
  const P =
    kind == "o"
      ? loop(cx, cy, rx * 1.28, ry * 1.28)
      : roundRect(B[0] - 8, B[1] - 6, B[2] - B[0] + 16, B[3] - B[1] + 12, 18);
  const ph = progress(t, p - 0.02, p + 0.16),
    q = progress(t, p, p + 0.55);
  if (ph > 0 && t < off) {
    X.save();
    X.globalAlpha = 0.3 * (1 - q);
    X.fillStyle = RED;
    X.beginPath();
    X.ellipse(cx, cy, Math.min(rx, 120) * (0.5 + q * 1.2), Math.min(rx, 120) * (0.5 + q * 1.2), 0, 0, 7);
    X.fill();
    X.restore();
  }
  if (u > 0) {
    const e = pen(P, { w: 8 * z, c: RED, u, j: 1.4, s: 3, close: kind != "o" });
    pen(P, { w: 4 * z, c: RED, u: u * 0.98, j: 2.6, s: 9, close: kind != "o" });
    tip = u < 1 ? e : [cx, cy];
  }
  const inn = ease(progress(t, a - 0.35, a)),
    go = ease(progress(t, b + 0.05, p - 0.08)),
    end = u < 1 && u > 0 ? tip : P[P.length - 1],
    s = u >= 1 ? [lerp(end[0], cx + 6, go), lerp(end[1], cy + 6, go)] : u > 0 ? tip : P[0],
    press = Math.sin(ph * Math.PI) * 14,
    out = ease(progress(t, p + 0.3, p + 0.65));
  if (t > a - 0.35 && out < 1)
    pencil(s[0] + (1 - inn) * 420 + out * 420, s[1] + (1 - inn) * 300 + out * 260 - 10 + press, z * 1.05);
}
const PX = 262,
  PY = 505,
  PW = 556,
  PH = (PW * 1704) / 786,
  f = PW / 786;
function phone(img, next, sl, Z, dim = 0) {
  X.save();
  X.translate(540, 1130);
  X.scale(Z[2], Z[2]);
  X.translate(-Z[0], -Z[1]);
  hatch(PX + 40, PY + 60, PW + 75, PH - 20, GREEN, 0.55);
  pen(roundRect(PX - 24, PY - 24, PW + 48, PH + 48, 84), { w: 7, close: 1, fill: "#fbf7ea" });
  pen(
    [
      [PX + PW + 25, PY + 230],
      [PX + PW + 33, PY + 232],
      [PX + PW + 33, PY + 350],
      [PX + PW + 25, PY + 352],
    ],
    { w: 6 },
  );
  X.save();
  X.beginPath();
  roundRect(PX, PY, PW, PH, 62).forEach((p, i) => (i ? X.lineTo(...p) : X.moveTo(...p)));
  X.closePath();
  X.clip();
  if (img != null) X.drawImage(SCREENS[img][BOIL % 3], PX - sl * PW * 0.35, PY, PW, PH);
  else {
    X.fillStyle = "#fff";
    X.fillRect(PX, PY, PW, PH);
  }
  if (next != null && sl > 0) {
    X.fillStyle = "rgba(38,36,31,.25)";
    X.fillRect(PX + PW * (1 - sl) - 14, PY, 14, PH);
    X.drawImage(SCREENS[next][BOIL % 3], PX + PW * (1 - sl), PY, PW, PH);
  }
  X.globalCompositeOperation = "multiply";
  X.fillStyle = "#f6f0e0";
  X.fillRect(PX, PY, PW, PH);
  X.globalCompositeOperation = "source-over";
  if (dim) {
    X.fillStyle = `rgba(38,36,31,${dim})`;
    X.fillRect(PX, PY, PW, PH);
  }
  X.restore();
  pen(roundRect(PX, PY, PW, PH, 62), { w: 4, close: 1 });
  return () => X.restore();
}
function file(x, y, z, rot = 0, op = 1) {
  X.save();
  X.globalAlpha *= op;
  X.translate(x, y);
  X.rotate(rot);
  X.scale(z, z);
  pen(
    [
      [-95, -125],
      [45, -125],
      [95, -75],
      [95, 125],
      [-95, 125],
    ],
    { close: 1, w: 6, fill: "#fffdf4" },
  );
  pen(
    [
      [45, -125],
      [45, -75],
      [95, -75],
    ],
    { w: 5 },
  );
  pen(
    [
      [-55, -55],
      [-20, -20],
      [10, -45],
      [52, -5],
    ],
    { w: 7, c: RED },
  );
  for (const p of [
    [-55, -55],
    [-20, -20],
    [10, -45],
    [52, -5],
  ]) {
    X.beginPath();
    X.arc(...p, 8, 0, 7);
    X.fillStyle = INK;
    X.fill();
  }
  text(G.file, 0, 72, 44, { al: "center", halo: 0 });
  X.restore();
}
function laptop(x, y, z, body) {
  X.save();
  X.translate(x, y);
  X.scale(z, z);
  hatch(-420, -40, 960, 700, GREEN, 0.5);
  pen(roundRect(-460, -330, 920, 640, 34), { w: 7, close: 1, fill: "#fbf7ea" });
  pen(roundRect(-425, -298, 850, 574, 16), { w: 5, close: 1, fill: "#fffdf4" });
  pen(
    [
      [-460, 316],
      [460, 316],
      [540, 430],
      [-540, 430],
    ],
    { w: 7, close: 1, fill: "#efe6cf" },
  );
  for (let r = 0; r < 3; r++)
    pen(
      [
        [-420 - r * 24, 344 + r * 25],
        [420 + r * 24, 344 + r * 25],
      ],
      { w: 3, j: 1 },
    );
  body && body();
  X.restore();
}
// A logo at the very end, only when the content has outro: {logo, size, name, lines}. A pencil draws its lines one by one
const curve = (P) =>
    P.length < 3
      ? P
      : range(25).map((i) => {
          const u = (i / 24) * (P.length - 1),
            k = Math.min(P.length - 2, Math.floor(u)),
            f = u - k,
            p = (j) => P[Math.max(0, Math.min(P.length - 1, j))];
          return [0, 1].map(
            (n) =>
              0.5 *
              (2 * p(k)[n] +
                (p(k + 1)[n] - p(k - 1)[n]) * f +
                (2 * p(k - 1)[n] - 5 * p(k)[n] + 4 * p(k + 1)[n] - p(k + 2)[n]) * f * f +
                (3 * p(k)[n] - p(k - 1)[n] - 3 * p(k + 1)[n] + p(k + 2)[n]) * f * f * f),
          );
        }),
  OUTRO_LINES = [0.35, 2.35];
function outro(s) {
  const cx = W / 2,
    y0 = WIDE ? 290 : 760,
    z = (WIDE ? 430 : 560) / OUTRO.size,
    op = 1 - ease(progress(s, 4.95, 5.35)),
    L = OUTRO.logo,
    len = L.map((P) =>
      P.length < 2 ? 60 : P.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - P[i][0], p[1] - P[i][1]), 0) + 30,
    ),
    all = len.reduce((a, b) => a + b);
  let a0 = 0,
    tip = null;
  const go = progress(s, ...OUTRO_LINES) * all;
  X.save();
  X.globalAlpha = op;
  const Q = (p) => [cx + (p[0] - OUTRO.size / 2) * z, y0 + (p[1] - OUTRO.size / 2) * z],
    dn = ease(progress(s, OUTRO_LINES[1], OUTRO_LINES[1] + 0.5));
  if (dn > 0) {
    X.save();
    X.globalAlpha *= dn;
    const f = OUTRO.shade?.map(Q);
    if (f) {
      X.beginPath();
      f.forEach((p, i) => (i ? X.lineTo(...p) : X.moveTo(...p)));
      X.closePath();
      X.clip();
      hatch(cx - 400, y0 - 400, 800, 800, GREEN, 0.75, 15);
    }
    X.restore();
  }
  L.forEach((P, i) => {
    const u = clamp((go - a0) / len[i]);
    a0 += len[i];
    if (u <= 0) return;
    if (P.length < 2) {
      const p = Q(P[0]);
      X.beginPath();
      X.arc(...p, OUTRO.w * z * 0.62, 0, 7);
      X.fillStyle = INK;
      X.fill();
      if (u < 1) tip = p;
      return;
    }
    const e = pen(curve(P).map(Q), { w: OUTRO.w * z, u, j: 1.3, s: i + 1 });
    if (u < 1) tip = e;
  });
  if (tip) pencil(tip[0] + 4, tip[1], 1.15);
  const A = ease(progress(s, 2.2, 2.7)),
    ny = y0 + (WIDE ? 345 : 440);
  text(OUTRO.name, cx, ny, WIDE ? 150 : 176, { al: "center", op: A, max: W - 160 });
  OUTRO.lines.forEach((l, i) =>
    text(l, cx, ny + (WIDE ? 88 : 104) + i * (WIDE ? 74 : 86), WIDE ? 60 : 68, {
      al: "center",
      c: i ? INK : RED,
      op: ease(progress(s, 2.6 + i * 0.35, 3.1 + i * 0.35)),
      max: W - 160,
    }),
  );
  const px = progress(s, 2.5, 4.9);
  if (px > 0 && px < 1)
    sprite(
      "paperplane",
      lerp(-160, W + 160, px),
      (WIDE ? 965 : 360) + Math.sin(px * 6) * (WIDE ? 25 : 50) - px * 60,
      WIDE ? 200 : 230,
      -0.1,
    );
  X.restore();
}
const by = WIDE ? 985 : 1836,
  BAR_W = WIDE ? 1740 : 900,
  bx = (i) => 90 + (BAR_W * i) / 7;
window.draw = (t) => {
  boxes.length = 0;
  BOIL = Math.floor(t * 7.5);
  X.globalAlpha = 1;
  X.fillStyle = PAPER;
  X.fillRect(0, 0, W, H);
  if (t >= T_CLOSE) {
    outro(t - T_CLOSE);
    return;
  }
  X.save();
  if (WIDE) {
    X.beginPath();
    X.rect(790, 0, W, H);
    X.clip();
    X.translate(1370 - 540 * 0.72, -316);
    X.scale(0.72, 0.72);
  }
  if (t < T_SAVE + 0.01 || (t < T_HAND && t >= T_SAVE)) {
    let i = Math.max(0, Math.min(4, Math.floor((t - T_FIRST) / STEP))),
      s = t - T_FIRST - i * STEP,
      B = TAPS[i].box.map((v, n) => v * f + (n % 2 ? PY : PX)),
      up = ease(progress(t, T_FIRST - 1.5, T_FIRST - 0.5)),
      c = [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2];
    if (t < T_SAVE) {
      const z = t < T_FIRST ? 0 : ease(progress(s, 0.35, 1.05)) * (1 - ease(progress(s, 2.75, 3.3))),
        zz = TAPS[i].mark == "o" ? 1.55 : 1.42,
        cx = lerp(540, Math.max(PX + PW * 0.33, Math.min(PX + PW * 0.67, c[0])), z),
        cy = lerp(1112, c[1] + (TAPS[i].mark == "o" ? 170 : 0), z);
      X.save();
      X.translate(0, (1 - up) * 1500);
      const done = phone(i, i < 4 ? i + 1 : null, i < 4 && t >= T_FIRST ? ease(progress(s, 2.85, 3.38)) : 0, [
        cx,
        cy,
        lerp(1, zz, z),
      ]);
      if (t >= T_FIRST && (s < 2.85 || i == 4)) {
        X.save();
        X.globalAlpha = i == 4 ? 1 : 1 - progress(s, 2.65, 2.84);
        mark(TAPS[i].mark, B, s, 1.05, 1.75, 2.3, 9, 0.8);
        X.restore();
      }
      done();
      X.restore();
    } else {
      const s = t - T_SAVE,
        go = ease(progress(s, 2.3, 3)),
        done = phone(
          4,
          null,
          0,
          [lerp(540, 850, go), lerp(1112, 1240, go), lerp(1, 0.72, go)],
          0.28 * ease(progress(s, 0, 0.4)),
        );
      const y = PY + PH - 560 * back(progress(s, 0.05, 0.5)) + 20;
      X.save();
      X.beginPath();
      roundRect(PX, PY, PW, PH, 62).forEach((p, i) => (i ? X.lineTo(...p) : X.moveTo(...p)));
      X.closePath();
      X.clip();
      pen(roundRect(PX + 8, y, PW - 16, 700, 44), { w: 5, close: 1, fill: "#fffdf4" });
      pen(
        [
          [540 - 45, y + 28],
          [540 + 45, y + 28],
        ],
        { w: 7, c: "#b9b09a" },
      );
      file(PX + 88, y + 118, 0.42);
      text(G.file, PX + 150, y + 112, 56, { halo: 0 });
      text(G.fileKind, PX + 150, y + 158, 40, { halo: 0, c: "#7d7563" });
      for (const [n, a] of G.share.map((n, i) => [n, 235 + 110 * i])) {
        pen(
          [
            [PX + 34, y + a - 32],
            [PX + PW - 34, y + a - 32],
          ],
          { w: 3, c: "#cfc6ad" },
        );
        text(n, PX + 130, y + a + 42, 60, { halo: 0, op: n == G.share[2] ? 0.45 : 1 });
        const q = [PX + 76, y + a + 24];
        if (n == G.share[0])
          for (const r of [10, 20, 30])
            pen(
              range(9).map((i) => [q[0] + Math.cos(-2.6 + i * 0.26) * r, q[1] + 6 + Math.sin(-2.6 + i * 0.26) * r]),
              { w: 4 },
            );
        else
          pen(
            n == G.share[2]
              ? [
                  [q[0] - 26, q[1] - 18],
                  [q[0] + 26, q[1] - 18],
                  [q[0] + 26, q[1] + 18],
                  [q[0] - 26, q[1] + 18],
                ]
              : [
                  [q[0] - 28, q[1] - 20],
                  [q[0] - 6, q[1] - 20],
                  [q[0] + 2, q[1] - 10],
                  [q[0] + 28, q[1] - 10],
                  [q[0] + 28, q[1] + 20],
                  [q[0] - 28, q[1] + 20],
                ],
            { w: 4, close: 1, j: 0.8 },
          );
      }
      X.restore();
      mark("r", [PX + 38, y + 322, PX + PW - 38, y + 410], s, 0.75, 1.35, 1.8, 9, 0.8);
      done();
      if (s > 2.3) {
        const L = back(progress(s, 2.35, 2.95));
        laptop(715, 1400 + (1 - L) * 900, 0.54, () => {
          pen(
            [
              [-150, -90],
              [-40, -90],
              [-10, -55],
              [150, -55],
              [150, 130],
              [-150, 130],
            ],
            { close: 1, w: 7, fill: YELLOW },
          );
          text(G.folder, 0, 75, 110, { al: "center", halo: 0 });
        });
        const u = ease(progress(s, 2.9, 4.1)),
          x = lerp(330, 712, u),
          yy = lerp(900, 1290, u) - Math.sin(u * Math.PI) * 330;
        if (u < 1) {
          if (s < 2.95) file(330, 900, 0.9 * back(progress(s, 2.3, 2.7)));
          else sprite("paperplane", x, yy, lerp(330, 190, u), lerp(-0.5, 0.85, u));
        } else file(712, 1318, 0.54 * back(progress(s, 4.1, 4.4)), 0.06);
      }
    }
  }
  if (t >= T_HAND - 0.001) {
    const s = t - T_HAND;
    laptop(
      lerp(715, 540, ease(progress(s, 0, 0.5))),
      lerp(1400, 1010, ease(progress(s, 0, 0.5))),
      lerp(0.54, 0.92, ease(progress(s, 0, 0.5))),
      () => {
        if (s < 0.45) return;
        text(G.app, -385, -226, 56, { halo: 0, c: RED });
        pen(
          [
            [-390, -196],
            [390, -196],
          ],
          { w: 3, c: "#cfc6ad" },
        );
        const L = G.ask,
          n = Math.floor(progress(s, 0.8, 3.3) * (L[0].length + L[1].length)),
          a = L[0].slice(0, n),
          b = L[1].slice(0, Math.max(0, n - L[0].length));
        text(">", -385, -116, 70, { halo: 0, c: RED });
        X.font = "66px Pen";
        const z = 66 * Math.min(1, 730 / Math.max(...L.map((l) => X.measureText(l).width)));
        text(a, -340, -116, z, { halo: 0 });
        text(b, -340, -40, z, { halo: 0 });
        X.font = `${z}px Pen`;
        const cx = X.measureText(b || a).width;
        if (BOIL % 6 < 4 && s < 3.7) {
          X.fillStyle = INK;
          X.fillRect(-334 + cx, b ? -88 : -164, 6, 56);
        }
        const r = progress(s, 3.7, 3.9),
          r2 = progress(s, 4.4, 4.6);
        X.globalAlpha = 1;
        for (const [m, q, o] of [
          [G.answers[0], 72, r],
          [G.answers[1], 150, r2],
        ]) {
          if (o <= 0) continue;
          pen(
            [
              [-378, q - 22],
              [-364, q - 6],
              [-338, q - 42],
            ],
            { w: 7, c: RED, u: o, j: 0.8 },
          );
          text(m, -316, q, 60, { halo: 0, op: o, max: 700 });
        }
      },
    );
    // Finished scenes pop out of the laptop (the made-up rabbit's year)
    if (s > 5) {
      for (const [n, i, x, r] of [
        ["a", 0, -275, -0.1],
        ["c", 2, 275, 0.1],
        ["b", 1, 0, 0],
      ]) {
        const u = back(progress(s, 5.05 + i * 0.22, 5.6 + i * 0.22));
        if (s < 5.05 + i * 0.22) continue;
        X.save();
        X.translate(540 + x * u, lerp(1010, 1080, u) + (i == 1 ? 18 : 0) + Math.sin(t * 2 + i) * 5);
        X.rotate(r * u);
        X.scale(lerp(0.25, 1, u), lerp(0.25, 1, u));
        pen(roundRect(-182, -318, 364, 636, 14), { close: 1, w: 6, fill: "#fffdf4" });
        X.drawImage(IMAGES[n], -164, -300, 328, 583);
        pen(roundRect(-164, -300, 328, 583, 3), { close: 1, w: 3, j: 1 });
        X.restore();
      }
    }
  }
  X.restore();
  // Titles at the top sit on paper, so the enlarged phone never covers them
  const hd = X.createLinearGradient(0, 400, 0, 480);
  hd.addColorStop(0, PAPER);
  hd.addColorStop(1, "rgba(241,235,218,0)");
  if (WIDE) {
    const g = X.createLinearGradient(790, 0, 850, 0);
    g.addColorStop(0, PAPER);
    g.addColorStop(1, "rgba(241,235,218,0)");
    X.fillStyle = g;
    X.fillRect(790, 0, 60, H);
  } else if (t > T_FIRST - 0.4) {
    X.fillStyle = PAPER;
    X.fillRect(0, 0, W, 401);
    X.fillStyle = hd;
    X.fillRect(0, 400, W, 80);
  }
  const fy = WIDE ? 870 : 1690,
    ft = X.createLinearGradient(0, fy, 0, fy + 60);
  ft.addColorStop(0, "rgba(241,235,218,0)");
  ft.addColorStop(1, PAPER);
  X.fillStyle = ft;
  X.fillRect(0, fy, W, 60);
  X.fillStyle = PAPER;
  X.fillRect(0, fy + 59, W, 200);
  const big = (a, b, A) =>
    WIDE
      ? (text(a, 88, 440, 150, { op: A, max: 690 }), text(b, 92, 535, 64, { c: RED, op: A, max: 690 }))
      : (text(a, 540, 250, 150, { al: "center", op: A, max: 960 }),
        text(b, 540, 345, 64, { al: "center", c: RED, op: A, max: 960 }));
  {
    const A = ease(progress(t, 0.15, 0.6)) * (1 - ease(progress(t, T_FIRST - 0.55, T_FIRST - 0.15)));
    if (A > 0) {
      big(...G.opening, A);
    }
  }
  for (let i = 0; i < 7; i++) {
    const a = stepAt(i),
      b = i < 6 ? stepAt(i + 1) : T_CLOSE + 1,
      la = i == 6 ? T_HAND + 5.1 : b,
      A = ease(progress(t, a - 0.1, a + 0.25)) * (1 - ease(progress(t, la - 0.25, la - 0.05)));
    if (A <= 0) continue;
    X.save();
    X.globalAlpha = A;
    X.translate((1 - ease(progress(t, a - 0.1, a + 0.3))) * 60, 0);
    if (WIDE) X.translate(10, 60);
    pen(loop(150, 205, 70, 70, 1.08), { w: 8, c: RED, u: progress(t, a, a + 0.4), s: 7 });
    text("" + (i + 1), 150, 247, 124, { al: "center", c: RED, halo: 0 });
    WIDE
      ? (text(G.steps[i][0], 78, 430, 128, { max: 680 }), text(G.steps[i][1], 82, 525, 62, { c: RED, max: 680 }))
      : (text(G.steps[i][0], 250, 232, 128, { max: 760 }), text(G.steps[i][1], 252, 330, 62, { c: RED, max: 760 }));
    X.restore();
  }
  {
    const A = ease(progress(t, T_HAND + 5.2, T_HAND + 5.7));
    big(...G.closing, A);
  }
  // The bar with the seven steps
  {
    const i = range(7).filter((i) => t >= stepAt(i)).length,
      a = i ? stepAt(i - 1) : 0,
      b = i < 7 ? stepAt(i) : T_CLOSE - 0.6,
      p = Math.max(0, i - 1) + (i ? ease(progress(t, b - 0.6, b + 0.1)) : 0),
      q = i == 7 ? 6 + progress(t, T_HAND + 5, T_CLOSE - 0.7) : p;
    pen(
      [
        [90, by],
        [90 + BAR_W, by],
      ],
      { w: 5 },
    );
    if (q > 0)
      pen(
        [
          [90, by],
          [Math.max(96, bx(q + 0.5 > 7 ? 7 : q + 0.5 * (i > 0))), by],
        ],
        { w: 15, c: RED },
      );
    for (let n = 0; n < 7; n++) {
      const on = n == i - 1;
      X.beginPath();
      X.arc(bx(n + 0.5), by, 11, 0, 7);
      X.fillStyle = n < i ? RED : INK;
      X.fill();
      text("" + (n + 1), bx(n + 0.5), by + 62, on ? 56 : 44, { al: "center", c: on ? RED : INK, halo: 0 });
    }
    sprite("train", i ? Math.min(60 + BAR_W, bx(q + 0.5)) : 95, by - 48, 122);
  }
  if (t < 0.35) {
    X.globalAlpha = 1 - t / 0.35;
    X.fillStyle = PAPER;
    X.fillRect(0, 0, W, H);
  }
  if (t > T_CLOSE - 0.6) {
    X.globalAlpha = progress(t, T_CLOSE - 0.6, T_CLOSE - 0.05);
    X.fillStyle = PAPER;
    X.fillRect(0, 0, W, H);
  }
  X.globalAlpha = 1;
};
window.cues = (() => {
  const o = [],
    p = (s, t, d, g = 0) => o.push([s, +t.toFixed(3), d, g]);
  p("pencil", 0.2, 1.4);
  p("map", T_FIRST - 1.4, 1.2, -2);
  for (let i = 0; i < 5; i++) {
    const a = stepAt(i);
    p("pencil", a + 1.05, 0.8, 1);
    p("tap", a + 2.3, 0.48, 3);
    if (i < 4) p("slide", a + 2.85, 0.8);
  }
  p("slide", T_SAVE + 0.02, 0.8);
  p("pencil", T_SAVE + 0.75, 0.7, 1);
  p("tap", T_SAVE + 1.8, 0.48, 3);
  p("map", T_SAVE + 2.35, 1, -3);
  p("paper", T_SAVE + 2.9, 1.4);
  p("folder", T_SAVE + 4.1, 0.8, 2);
  p("type", T_HAND + 0.8, 2.48, 1);
  p("stamp", T_HAND + 3.72, 0.6, -2);
  p("stamp", T_HAND + 4.42, 0.6, -2);
  for (let i = 0; i < 3; i++) p("slide", T_HAND + 5.05 + i * 0.22, 0.7, -2);
  p("bell", T_HAND + 5.7, 1.48, 1);
  p("train", T_HAND + 6, 2, -4);
  if (OUTRO) {
    p("pencil", T_CLOSE + 0.35, 1.1, 1);
    p("pencil", T_CLOSE + 1.4, 1, 1);
    p("stamp", T_CLOSE + 2.3, 0.6, -1);
    p("paper", T_CLOSE + 2.6, 2, -2);
  }
  return o;
})();
window.ready = Promise.all([document.fonts.load("40px Pen"), ...Object.values(IMAGES).map((i) => i.decode())]).then(
  () => {
    SCREENS = PHONE_SCREENS.map(drawScreen); // needs the font
    return 1;
  },
);
