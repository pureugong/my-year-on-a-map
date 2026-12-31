// The how-to guide, part 1: a pencil that draws lines, boxes and words on a plain canvas
const WIDE = new URLSearchParams(location.search).has("wide"),
  W = WIDE ? 1920 : 1080,
  H = WIDE ? 1080 : 1920,
  cv = document.getElementById("c"),
  INK = "#26241f",
  RED = "#b63d2a",
  PAPER = "#f1ebda",
  GREEN = "#8d9a63",
  YELLOW = "#d9a441";
const clamp = (v, p = 0, q = 1) => Math.max(p, Math.min(q, v)),
  progress = (t, p, q) => clamp((t - p) / (q - p)),
  ease = (t) => {
    t = clamp(t);
    return t * t * t * (t * (6 * t - 15) + 10);
  },
  lerp = (p, q, u) => p + (q - p) * u,
  back = (u) => {
    u = clamp(u);
    return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2;
  };
cv.width = W;
cv.height = H;
let X = cv.getContext("2d");
let BOIL = 0;
const rnd = (i, s = 0) => {
  const v = Math.sin(i * 12.9898 + s * 78.233 + (BOIL % 3) * 3.7) * 43758.5453;
  return v - Math.floor(v) - 0.5;
};
// A hand-drawn line: many small steps, each a little off
function pen(P, { w = 5, c = INK, u = 1, close = 0, fill = 0, j = 1.7, s = 1 } = {}) {
  const Q = close ? [...P, P[0]] : P,
    R = [];
  for (let i = 1; i < Q.length; i++) {
    const [a, b] = [Q[i - 1], Q[i]],
      n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 26));
    for (let m = i == 1 ? 0 : 1; m <= n; m++)
      R.push([
        lerp(a[0], b[0], m / n) + rnd(R.length, s) * j * 2,
        lerp(a[1], b[1], m / n) + rnd(R.length, s + 5) * j * 2,
      ]);
  }
  X.lineCap = X.lineJoin = "round";
  if (fill) {
    X.beginPath();
    R.forEach((p, i) => (i ? X.lineTo(...p) : X.moveTo(...p)));
    X.closePath();
    X.fillStyle = fill;
    X.fill();
  }
  const n = Math.max(2, Math.round(R.length * clamp(u)));
  if (!c || u <= 0) return R[0];
  X.beginPath();
  R.slice(0, n).forEach((p, i) => (i ? X.lineTo(...p) : X.moveTo(...p)));
  X.strokeStyle = c;
  X.lineWidth = w;
  X.stroke();
  return R[n - 1];
}
const roundRect = (x, y, w, h, r) => {
    const P = [];
    for (const [cx, cy, a] of [
      [x + w - r, y + r, -90],
      [x + w - r, y + h - r, 0],
      [x + r, y + h - r, 90],
      [x + r, y + r, 180],
    ])
      for (let i = 0; i <= 6; i++) {
        const g = ((a + i * 15) * Math.PI) / 180;
        P.push([cx + Math.cos(g) * r, cy + Math.sin(g) * r]);
      }
    return P;
  },
  loop = (cx, cy, rx, ry, turn = 1.12) =>
    range(46).map((i) => {
      const g = -2.2 + (i / 45) * 6.283 * turn,
        q = 1 + (i / 45) * 0.05;
      return [cx + Math.cos(g) * rx * q, cy + Math.sin(g) * ry * q];
    }),
  range = (n) => [...Array(n).keys()];
const hatch = (x, y, w, h, c, op, gap = 17) => {
  X.save();
  X.globalAlpha *= op;
  X.beginPath();
  X.rect(x, y, w, h);
  X.clip();
  X.strokeStyle = c;
  X.lineWidth = 4;
  X.lineCap = "round";
  for (let i = -h; i < w; i += gap) {
    X.beginPath();
    X.moveTo(x + i + rnd(i, 2) * 5, y + h);
    X.lineTo(x + i + h * 0.62 + rnd(i, 3) * 8, y + rnd(i, 4) * 14);
    X.stroke();
  }
  X.restore();
};
window.boxes = [];
const text = (s, x, y, z, { c = INK, al = "left", op = 1, halo = 12, max = 0 } = {}) => {
  if (op <= 0) return;
  X.save();
  X.globalAlpha *= op;
  X.font = `${z}px Pen`;
  if (max) {
    z = z * Math.min(1, max / X.measureText(s).width);
    X.font = `${z}px Pen`;
  }
  if (op > 0.6) {
    const w = X.measureText(s).width,
      l = al == "center" ? x - w / 2 : al == "right" ? x - w : x;
    boxes.push([s, l, y - z * 0.62, l + w, y + z * 0.12]);
  }
  X.textAlign = al;
  X.lineJoin = "round";
  if (halo) {
    X.strokeStyle = PAPER;
    X.lineWidth = halo;
    X.strokeText(s, x, y);
  }
  X.fillStyle = c;
  X.fillText(s, x, y);
  X.restore();
};
const sprite = (n, x, y, w, rot = 0, op = 1) => {
  const im = IMAGES[n + (BOIL % 3)],
    h = (w * im.height) / im.width;
  X.save();
  X.globalAlpha *= op;
  X.translate(x, y);
  X.rotate(rot);
  X.drawImage(im, -w / 2, -h / 2, w, h);
  X.restore();
};
const pencil = (x, y, z = 1) => {
  X.save();
  X.translate(x, y);
  X.scale(z, z);
  X.rotate(0.62);
  X.lineWidth = 5;
  X.lineJoin = "round";
  X.strokeStyle = INK;
  for (const [p, c] of [
    [
      [
        [0, 0],
        [-17, -44],
        [17, -44],
      ],
      "#e9d3a6",
    ],
    [
      [
        [-17, -44],
        [17, -44],
        [17, -190],
        [-17, -190],
      ],
      YELLOW,
    ],
    [
      [
        [-17, -190],
        [17, -190],
        [17, -222],
        [-17, -222],
      ],
      RED,
    ],
  ]) {
    X.beginPath();
    p.forEach((q, i) => (i ? X.lineTo(...q) : X.moveTo(...q)));
    X.closePath();
    X.fillStyle = c;
    X.fill();
    X.stroke();
  }
  X.beginPath();
  X.moveTo(0, 0);
  X.lineTo(-6, -15);
  X.lineTo(6, -15);
  X.closePath();
  X.fillStyle = RED;
  X.fill();
  X.restore();
};
