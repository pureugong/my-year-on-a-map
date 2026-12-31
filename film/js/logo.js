// The optional logo, small, once the vehicles have left: a pencil draws it and the name appears next to it.
// `s` is seconds since it began. The large version is in guide.js
function smallLogo(logo, s) {
  if (s <= 0) return;
  const size = WIDE ? 104 : 124,
    z = size / logo.size,
    cx = WIDE ? 480 : 540,
    y = WIDE ? 800 : 1612,
    font = WIDE ? 62 : 72;
  X.font = `${font}px Pen`;
  const nameSize = fitted(logo.name, font, 600);
  X.font = `${nameSize}px Pen`;
  const left = cx - (size + 22 + X.measureText(logo.name).width) / 2,
    at = (p) => [left + p[0] * z, y + (p[1] - logo.size / 2) * z],
    line = d3.line().curve(d3.curveCatmullRom);
  X.save();
  X.strokeStyle = X.fillStyle = INK;
  X.lineWidth = logo.w * z;
  X.lineCap = X.lineJoin = "round";
  logo.logo.forEach((points, i) => {
    const u = ease(progress(s, i * 0.07, i * 0.07 + 0.25));
    if (u <= 0) return;
    X.globalAlpha = 0.8 * u;
    if (points.length < 2) {
      X.beginPath();
      X.arc(...at(points[0]), logo.w * z * 0.62, 0, 7);
      X.fill();
    } else X.stroke(new Path2D(line(points.map(at))));
  });
  X.restore();
  text(logo.name, left + size + 22, y + nameSize * 0.32, nameSize, INK, "left", 0.8 * ease(progress(s, 0.5, 0.9)));
}
