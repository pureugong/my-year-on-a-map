const WIDE = new URLSearchParams(location.search).has("wide"),
  W = WIDE ? 1920 : 1080,
  H = WIDE ? 1080 : 1920,
  cv = document.getElementById("c"),
  X = cv.getContext("2d"),
  INK = "#26241f",
  RED = "#b63d2a",
  PAPER = "#f1ebda",
  MAP_Y = WIDE ? 430 : 930,
  MAP_X = WIDE ? 1290 : 540,
  SCALE = WIDE ? 0.88 : 1,
  WAVE_BOX = WIDE ? [660, 1890, 30, 900] : [30, 1050, 470, 1480],
  BAR_Y = WIDE ? 985 : 1752,
  BAR_W = WIDE ? 1740 : 900,
  KM_Y = WIDE ? 800 : 1610,
  TITLE_W = WIDE ? 640 : 915;
cv.width = W;
cv.height = H;
const newCanvas = () => Object.assign(document.createElement("canvas"), { width: W, height: H }),
  canvasA = newCanvas(),
  canvasB = newCanvas(),
  a = canvasA.getContext("2d", { willReadFrequently: false }),
  b = canvasB.getContext("2d"),
  pencilCanvas = newCanvas(),
  gl = pencilCanvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });
// The pencil: canvas A (red = colour, green = grey shading, blue = solid ink) and canvas B (region ids for outlines)
// go through one WebGL2 shader (pencil.js) that redraws them as wobbly pencil lines and hatching.
const shader = (t, s) => {
    const o = gl.createShader(t);
    gl.shaderSource(o, s);
    gl.compileShader(o);
    if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o));
    return o;
  },
  program = gl.createProgram();
gl.attachShader(
  program,
  shader(gl.VERTEX_SHADER, "#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}"),
);
gl.attachShader(program, shader(gl.FRAGMENT_SHADER, POST));
gl.linkProgram(program);
if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
gl.useProgram(program);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const corner = gl.getAttribLocation(program, "p");
gl.enableVertexAttribArray(corner);
gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
const U = (n) => gl.getUniformLocation(program, n),
  hex = (h) => [16, 8, 0].map((s) => ((h >> s) & 255) / 255),
  textures = [0, 1].map((i) => {
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, t);
    for (const k of ["MIN", "MAG"]) gl.texParameteri(gl.TEXTURE_2D, gl["TEXTURE_" + k + "_FILTER"], gl.NEAREST);
    for (const k of ["S", "T"]) gl.texParameteri(gl.TEXTURE_2D, gl["TEXTURE_WRAP_" + k], gl.CLAMP_TO_EDGE);
    return t;
  });
gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
gl.uniform1i(U("tA"), 0);
gl.uniform1i(U("tB"), 1);
gl.uniform2f(U("uRes"), W, H);
gl.uniform1f(U("uPx"), 2);
gl.uniform1f(U("uW"), 1);
for (const [k, c] of [
  ["uPA", 0xf1ebda],
  ["uIN", 0x26241f],
  ["uRE", 0xb63d2a],
  ["uP0", 0xf1ebda],
  ["uI0", 0x26241f],
  ["uR0", 0xb63d2a],
])
  gl.uniform3fv(U(k), hex(c));
for (const k of ["uC", "uC0"]) gl.uniform3fv(U(k), [0x5f7d34, 0xd9a441, 0x8d6743, 0x8d9a63].flatMap(hex));
