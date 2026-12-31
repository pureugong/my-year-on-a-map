// The how-to guide, part 2: five phone screens, drawn from scratch in pencil (786 x 1704).
// They show where the buttons are in Google Maps. The words are in film/words.json under guide.phone
const UI = WORDS[MY.language || "en"].guide.phone || WORDS.en.guide.phone,
  SCREEN_W = 786,
  SCREEN_H = 1704,
  WHITE = "#fffdf4",
  SOFT = "#cfc6ad",
  GREY = "#7d7563";

// Where to tap: o = circle around it, r = box around it
const TAPS = [
  { mark: "o", box: [673, 141, 755, 223] },
  { mark: "r", box: [51, 858, 420, 927] },
  { mark: "o", box: [588, 160, 648, 220] },
  { mark: "r", box: [29, 1078, 690, 1142] },
  { mark: "r", box: [20, 1223, 758, 1339] },
];

const say = (s, x, y, size, o = {}) => text(s, x, y, size, { halo: 0, ...o });
const dot = (x, y, r, c = INK) => {
  X.beginPath();
  X.arc(x, y, r, 0, 7);
  X.fillStyle = c;
  X.fill();
};
const fillAll = (c) => {
  X.fillStyle = c;
  X.fillRect(0, 0, SCREEN_W, SCREEN_H);
};
const chevron = (x, y) =>
  pen(
    [
      [x, y - 14],
      [x + 13, y],
      [x, y + 14],
    ],
    { w: 5, j: 0.6 },
  );
const cross = (x, y, r) => {
  pen(
    [
      [x - r, y - r],
      [x + r, y + r],
    ],
    { w: 5, j: 0.6 },
  );
  pen(
    [
      [x + r, y - r],
      [x - r, y + r],
    ],
    { w: 5, j: 0.6 },
  );
};
const statusBar = () => {
  say("9:41", 88, 74, 48);
  for (let i = 0; i < 4; i++)
    pen(
      [
        [572 + i * 13, 72],
        [572 + i * 13, 62 - i * 7],
      ],
      { w: 7, j: 0.4 },
    );
  pen(roundRect(640, 42, 62, 32, 9), { w: 4, close: 1, j: 0.5 });
  X.fillStyle = INK;
  X.fillRect(647, 49, 36, 18);
};
// The owner of this phone is a rabbit
const rabbit = (x, y, r) => {
  X.save();
  X.translate(x, y);
  X.scale(r / 40, r / 40);
  pen(loop(0, 0, 40, 40, 1), { w: 4, close: 1, fill: "#e4d9b8", j: 0.6 });
  for (const side of [-1, 1])
    pen(loop(side * 10, -16, 6, 17, 1), { w: 3.5, close: 1, fill: WHITE, j: 0.4, s: side + 3 });
  pen(loop(0, 10, 20, 17, 1), { w: 3.5, close: 1, fill: WHITE, j: 0.4 });
  dot(-7, 8, 2.6);
  dot(7, 8, 2.6);
  dot(0, 14, 2.4, RED);
  X.restore();
};
// A map of nowhere: a river, a park, a few roads
const madeUpMap = (top, bottom) => {
  X.save();
  X.beginPath();
  X.rect(0, top, SCREEN_W, bottom - top);
  X.clip();
  X.fillStyle = "#f7f1df";
  X.fillRect(0, top, SCREEN_W, bottom - top);
  hatch(-20, top + 90, 330, 420, GREEN, 0.7, 15);
  hatch(500, top + 640, 330, 420, GREEN, 0.7, 15);
  const river = [
    [-20, top + 700],
    [180, top + 620],
    [360, top + 560],
    [520, top + 420],
    [820, top + 330],
  ];
  pen(river, { w: 74, c: "#dfe3dc", j: 2 });
  for (const side of [-38, 38])
    pen(
      river.map(([x, y]) => [x, y + side]),
      { w: 4, s: side },
    );
  for (const [i, road] of [
    [
      [-20, top + 250],
      [420, top + 300],
      [820, top + 180],
    ],
    [
      [330, top - 20],
      [390, top + 500],
      [300, top + 1300],
    ],
    [
      [640, top - 20],
      [600, top + 520],
      [700, top + 1300],
    ],
    [
      [-20, top + 940],
      [420, top + 860],
      [820, top + 920],
    ],
    [
      [100, top + 640],
      [130, top + 1300],
    ],
  ].entries()) {
    pen(road, { w: 22, s: i });
    pen(road, { w: 14, c: WHITE, s: i });
  }
  X.restore();
};

function mapScreen() {
  madeUpMap(0, SCREEN_H);
  statusBar();
  pen(roundRect(32, 128, 722, 108, 54), { w: 5, close: 1, fill: WHITE });
  pen(loop(88, 178, 15, 15, 1), { w: 5, close: 1, j: 0.5 });
  pen(
    [
      [99, 189],
      [112, 203],
    ],
    { w: 6, j: 0.4 },
  );
  say(UI.search, 140, 200, 56, { c: GREY });
  rabbit(714, 182, 36);
  let x = 32;
  for (const chip of UI.chips) {
    X.font = "44px Pen";
    const w = X.measureText(chip).width + 60;
    pen(roundRect(x, 262, w, 66, 33), { w: 4, close: 1, fill: WHITE });
    say(chip, x + 30, 310, 44);
    x += w + 18;
  }
  dot(384, 900, 34, WHITE);
  pen(loop(384, 900, 34, 34, 1), { w: 4, close: 1 });
  dot(384, 900, 20, RED);
  pen(roundRect(-20, 1510, 826, 260, 10), { w: 5, close: 1, fill: WHITE });
  UI.tabs.forEach((tab, i) => {
    const cx = 140 + i * 253;
    pen(i == 1 ? roundRect(cx - 16, 1548, 32, 40, 4) : loop(cx, 1568, 18, 18, 1), { w: 5, close: 1, j: 0.7 });
    say(tab, cx, 1642, 44, { al: "center", c: i ? INK : RED });
  });
}

function menuScreen() {
  madeUpMap(0, 200);
  statusBar();
  pen(roundRect(0, 118, 786, 1700, 70), { w: 5, close: 1, fill: "#f3ecd9" });
  say(UI.done, 744, 196, 54, { al: "right", c: RED });
  pen(roundRect(32, 240, 722, 318, 50), { w: 4, close: 1, fill: WHITE });
  rabbit(122, 340, 66);
  say(WORDS.en.guide.account, 218, 360, 76);
  pen(roundRect(64, 438, 658, 88, 44), { w: 4, close: 1, fill: "#efe6cf" });
  say(UI.account, 393, 498, 50, { al: "center" });
  UI.menu.forEach((item, i) => {
    const y = 722 + i * 116;
    pen(roundRect(32, y, 722, 110, 22), { w: 4, close: 1, fill: WHITE, s: i });
    const cy = y + 55;
    if (i == 1) {
      const zigzag = [
        [68, cy + 15],
        [80, cy - 4],
        [94, cy + 7],
        [108, cy - 15],
      ];
      pen(zigzag, { w: 5, j: 0.4 });
      zigzag.forEach((p) => dot(...p, 6));
    } else {
      pen(i % 2 ? roundRect(70, cy - 17, 36, 34, 8) : loop(88, cy, 19, 19, 1), { w: 5, close: 1, j: 0.7, s: i });
      dot(88, cy, 6);
    }
    say(item, 128, y + 72, 56);
  });
}

function timelineScreen() {
  madeUpMap(0, 1000);
  const stops = [
    [150, 760],
    [330, 560],
    [600, 640],
    [470, 860],
  ];
  pen([...stops, stops[0]], { w: 11, c: RED });
  stops.forEach((p) => {
    dot(...p, 16, WHITE);
    pen(loop(...p, 16, 16, 1), { w: 5, close: 1, j: 0.5 });
  });
  X.fillStyle = WHITE;
  X.fillRect(0, 0, SCREEN_W, 380);
  statusBar();
  say(UI.timeline, 40, 212, 84);
  for (const dx of [-15, 0, 15]) dot(618 + dx, 190, 5.5);
  pen(loop(714, 190, 32, 32, 1), { w: 4, close: 1, fill: "#efe6cf", j: 0.7 });
  cross(714, 190, 12);
  let tabX = 40;
  UI.timelineTabs.forEach((tab, i) => {
    say(tab, tabX, 326, 48, { c: i ? GREY : RED });
    X.font = "48px Pen";
    tabX += X.measureText(tab).width + 48;
  });
  pen(
    [
      [36, 346],
      [116, 346],
    ],
    { w: 7, c: RED },
  );
  pen(
    [
      [0, 380],
      [786, 380],
    ],
    { w: 3, c: SOFT },
  );
  pen(roundRect(-10, 980, 806, 900, 40), { w: 5, close: 1, fill: WHITE });
  say(UI.day, 40, 1078, 66);
  UI.visits.forEach(([place, when], i) => {
    const y = 1180 + i * 140;
    if (i < UI.visits.length - 1)
      pen(
        [
          [72, y + 10],
          [72, y + 130],
        ],
        { w: 6, c: RED },
      );
    dot(72, y - 10, 17, i ? YELLOW : RED);
    pen(loop(72, y - 10, 17, 17, 1), { w: 4, close: 1, j: 0.5 });
    say(place, 126, y, 56);
    say(when, 126, y + 46, 42, { c: GREY });
  });
}

function sheetScreen() {
  timelineScreen();
  X.fillStyle = "rgba(38,36,31,.42)";
  X.fillRect(0, 0, SCREEN_W, SCREEN_H);
  pen(roundRect(0, 930, 786, 900, 44), { w: 5, close: 1, fill: WHITE });
  UI.sheet.forEach((item, i) => {
    say(item, 44, 1029 + i * 98, 58);
    if (i)
      pen(
        [
          [40, 965 + i * 98],
          [746, 965 + i * 98],
        ],
        { w: 2.5, c: SOFT, s: i },
      );
  });
}

function privacyScreen() {
  fillAll(WHITE);
  statusBar();
  say(UI.privacy, 40, 212, 80);
  pen(loop(714, 190, 32, 32, 1), { w: 4, close: 1, fill: "#efe6cf", j: 0.7 });
  cross(714, 190, 12);
  const rows = [400, 510, 690, 1000, 1262, 1430, 1572];
  UI.settings.forEach(([name, about], i) => {
    say(name, 34, rows[i], 56);
    if (about) say(about, 34, rows[i] + 50, 44, { c: i == 1 || i == 3 ? RED : GREY });
    if (i) chevron(738, rows[i] + 14);
  });
  pen(
    [
      [0, 843],
      [786, 843],
    ],
    { w: 3, c: SOFT },
  );
  say(UI.timeline, 34, 906, 48, { c: GREY });
  // the export button, and the delete button right under it
  pen(roundRect(20, 1354, 746, 142, 16), { w: 3, c: SOFT, close: 1 });
}

const PHONE_SCREENS = [mapScreen, menuScreen, timelineScreen, sheetScreen, privacyScreen];
// Draw a screen three times, each a little different, so it wobbles like the rest of the film
function drawScreen(draw) {
  const onFilm = X,
    wobble = BOIL,
    pictures = [0, 1, 2].map((i) => {
      const c = Object.assign(document.createElement("canvas"), { width: SCREEN_W * 1.5, height: SCREEN_H * 1.5 });
      X = c.getContext("2d");
      X.scale(1.5, 1.5);
      BOIL = i;
      draw();
      return c;
    });
  X = onFilm;
  BOIL = wobble;
  return pictures;
}
