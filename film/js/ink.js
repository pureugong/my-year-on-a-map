const FAINT = "#7d7563"; // towns that were not visited
const SPRITES = {};
for (const n of [
  "paperplane",
  "paperboat",
  "train",
  "metro",
  "bus",
  "taxi",
  "bike",
  "scooter",
  "plane",
  "ferry",
  "balloon",
  "shoes",
])
  SPRITES[n] = [0, 1, 2].map((i) => Object.assign(new Image(), { src: `sprites/${n}${i}.png` }));
let BOIL = 0;
const sprite = (n, x, y, w, { flip = 0, rot = 0, op = 1 } = {}) => {
  if (op <= 0 || w <= 1) return;
  const im = SPRITES[n][BOIL % 3],
    h = (w * im.height) / im.width;
  X.save();
  X.globalAlpha = op;
  X.translate(x, y);
  X.rotate(rot);
  if (flip) X.scale(-1, 1);
  X.drawImage(im, -w / 2, -h / 2, w, h);
  X.restore();
};
window.boxes = [];
const text = (s, x, y, z, c = INK, al = "left", op = 1, halo = 12) => {
  if (op <= 0) return;
  X.save();
  X.globalAlpha = op;
  X.font = `${z}px Pen`;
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
const rgb = (r, g, b_) => `rgb(${(r * 255) | 0},${(g * 255) | 0},${Math.round(b_ * 255)})`;
// The pencil that does the drawing
const drawPencil = (x, y) => {
  X.save();
  X.translate(x, y);
  X.rotate(0.62 + Math.sin(x * 0.07) * 0.05);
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
      "#d9a441",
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
  X.fillStyle = INK;
  X.fill();
  X.beginPath();
  X.moveTo(-5, -48);
  X.lineTo(-5, -186);
  X.stroke();
  X.restore();
};
