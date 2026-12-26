// Dark pages. Paper becomes our surface and black becomes our ink, exactly; every color keeps its hue and only its lightness
// turns over (in OKLab, where equal steps look equal), so a blue link stays blue and a yellow box stays yellow. Because the
// change is one smooth curve, soft edges of letters stay soft and nothing gets a halo. Photographs are then put back as they were.
export type Job = {
  n: number;
  page: ImageBitmap;
  /** Corners of the images on the page, six numbers each, as fractions of it. */ images: ArrayLike<number>;
  /** Images smaller than this, in pixels, are signs and not photographs. */ least: number;
  surface: number[];
  ink: number[];
};

const vertex = `#version 300 es
in vec2 p; out vec2 at; void main() { at = vec2(p.x, 1. - p.y); gl_Position = vec4(p * 2. - 1., 0, 1); }`;
const fragment = `#version 300 es
precision highp float; in vec2 at; out vec4 o; uniform sampler2D page, paper; uniform vec3 surface, ink;
vec3 lin(vec3 c) { return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
vec3 enc(vec3 c) { c = clamp(c, 0., 1.); return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
vec3 lab(vec3 c) { vec3 m = pow(max(mat3(.4122214708, .2119034982, .0883024619, .5363325363, .6806995451, .2817188376, .0514459929, .1073969566, .6299787005) * c, 0.), vec3(1. / 3.));
  return mat3(.2104542553, 1.9779984951, .0259040371, .7936177850, -2.4285922050, .7827717662, -.0040720468, .4505937099, -.8086757660) * m; }
vec3 rgb(vec3 c) { vec3 m = mat3(1, 1, 1, .3963377774, -.1055613458, -.0894841775, .2158037573, -.0638541728, -1.2914855480) * c; m = m * m * m;
  return mat3(4.0767416621, -1.2684380046, -.0041960863, -3.3077115913, 2.6097574011, -.7034186147, .2309699292, -.3413193965, 1.7076147010) * m; }
void main() {
  vec3 c = lab(lin(min(texture(page, at).rgb / max(texture(paper, at).rgb, .2), 1.))); float chroma = length(c.yz), gray = enc(vec3(c.x * c.x * c.x)).x;
  vec3 plain = mix(ink, surface, gray); float L = pow(dot(lin(plain), vec3(.2126, .7152, .0722)), 1. / 3.);
  L = mix(L, max(L, .62), smoothstep(.05, .16, chroma)); // strong colors are words and lines: keep them bright enough to read
  vec2 ab = c.yz * smoothstep(.008, .035, chroma); vec3 mid = vec3(L * L * L), d = rgb(vec3(L, ab)) - mid; // as much color as the screen can show at this lightness
  vec3 room = mix(mid / max(-d, 1e-5), (1. - mid) / max(d, 1e-5), step(0., d)); float k = clamp(min(room.x, min(room.y, room.z)), 0., 1.);
  o = vec4(mix(plain, enc(mid + d * k), smoothstep(.008, .02, chroma)), 1);
}`;

type Gl = {
  canvas: OffscreenCanvas;
  gl: WebGL2RenderingContext;
  page: WebGLTexture;
  paper: WebGLTexture;
  surface: WebGLUniformLocation;
  ink: WebGLUniformLocation;
};
let made: Gl | null = null;
function setup(): Gl | null {
  if (made && !made.gl.isContextLost()) return made;
  const canvas = new OffscreenCanvas(1, 1);
  const gl = canvas.getContext("webgl2", {
    alpha: false,
    antialias: false,
    depth: false,
  }) as WebGL2RenderingContext | null;
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [kind, text] of [
    [gl.VERTEX_SHADER, vertex],
    [gl.FRAGMENT_SHADER, fragment],
  ] as const) {
    const s = gl.createShader(kind)!;
    gl.shaderSource(s, text);
    gl.compileShader(s);
    gl.attachShader(program, s);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const p = gl.getAttribLocation(program, "p");
  gl.enableVertexAttribArray(p);
  gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
  const texture = (unit: number, filter: number) => {
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    for (const [k, v] of [
      [gl.TEXTURE_MIN_FILTER, filter],
      [gl.TEXTURE_MAG_FILTER, filter],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
    ])
      gl.texParameteri(gl.TEXTURE_2D, k, v);
    return t;
  };
  const at = (n: string) => gl.getUniformLocation(program, n)!;
  gl.uniform1i(at("page"), 0);
  gl.uniform1i(at("paper"), 1);
  return (made = {
    canvas,
    gl,
    page: texture(0, gl.NEAREST),
    paper: texture(1, gl.LINEAR),
    surface: at("surface"),
    ink: at("ink"),
  });
}

const N = 48;
const small = new OffscreenCanvas(N, N);
const peek = small.getContext("2d", { willReadFrequently: true })!;
peek.imageSmoothingEnabled = false;
/** The commonest color of a stretch of the page, how much of it that is, how much is light (and of its edge), and how many colors there are. */
function look(src: CanvasImageSource, x: number, y: number, w: number, h: number) {
  let edge = 0;
  peek.drawImage(src, x, y, w, h, 0, 0, N, N);
  const d = peek.getImageData(0, 0, N, N).data;
  const bins = new Map<number, number[]>();
  let light = 0;
  for (let i = 0; i < d.length; i += 4) {
    const k = ((d[i] >> 4) << 8) | ((d[i + 1] >> 4) << 4) | (d[i + 2] >> 4);
    const b = bins.get(k) || [0, 0, 0, 0];
    b[0]++;
    for (let c = 0; c < 3; c++) b[c + 1] += d[i + c];
    bins.set(k, b);
    if (d[i] * 3 + d[i + 1] * 6 + d[i + 2] > 2190) {
      light++;
      const at = i >> 2;
      const r = at % N;
      const s = (at / N) | 0;
      if (!r || !s || r === N - 1 || s === N - 1) edge++;
    }
  }
  const [n, ...sum] = [...bins.values()].sort((a, b) => b[0] - a[0])[0];
  const color = sum.map((v) => v / n / 255);
  return {
    color,
    bright: color[0] * 0.3 + color[1] * 0.6 + color[2] * 0.1,
    share: n / N / N,
    light: light / N / N,
    edge: edge / (4 * N - 4),
    colors: bins.size,
  };
}
/** A scanned page has shadows and stains. This is what its paper looks like in each of 8 × 12 places. */
function paperOf(src: CanvasImageSource, w: number, h: number, whole: number[]) {
  const c = new OffscreenCanvas(64, 96);
  const g = c.getContext("2d", { willReadFrequently: true })!;
  const out = new Uint8Array(8 * 12 * 4);
  g.drawImage(src, 0, 0, w, h, 0, 0, 64, 96);
  const d = g.getImageData(0, 0, 64, 96).data;
  const sum = (v: number[]) => v[0] + v[1] + v[2];
  const floor = sum(whole) * 255 * 0.5;
  for (let y = 0; y < 12; y++)
    for (let x = 0; x < 8; x++) {
      const px: number[][] = [];
      for (let j = 0; j < 8; j++)
        for (let i = 0; i < 8; i++) {
          const k = ((y * 8 + j) * 64 + x * 8 + i) * 4;
          px.push([d[k], d[k + 1], d[k + 2]]);
        }
      const best = px.sort((a, b) => sum(a) - sum(b))[54];
      out.set([...(sum(best) > floor ? best : whole.map((v) => v * 255)), 255], (y * 8 + x) * 4);
    }
  return out;
}

function recolor({ page, images, least, surface, ink }: Job): ImageBitmap {
  const W = page.width;
  const H = page.height;
  const all = look(page, 0, 0, W, H);
  const out = () => {
    const c = new OffscreenCanvas(W, H);
    return [c, c.getContext("2d", { alpha: false })!] as const;
  };
  const dim = (g: OffscreenCanvasRenderingContext2D, x: number, y: number, w: number, h: number) => {
    g.fillStyle = `rgb(${surface.map((v) => v * 255).join(" ")} / .1)`;
    g.fillRect(x, y, w, h);
  };
  // A page that is already dark, or one flat strong color from edge to edge, is a cover or a slide: it stays as it is.
  if (all.share > 0.4 && all.bright < 0.72) {
    const [c, g] = out();
    g.drawImage(page, 0, 0);
    if (all.bright > 0.3) dim(g, 0, 0, W, H);
    return c.transferToImageBitmap();
  }
  const photos: number[][] = [];
  let scan = false;
  for (let i = 0; i + 5 < images.length; i += 6) {
    const xs = [images[i], images[i + 2], images[i + 4]].map((v) => v * W);
    const ys = [images[i + 1], images[i + 3], images[i + 5]].map((v) => v * H);
    const x = Math.ceil(Math.max(0, Math.min(...xs)));
    const y = Math.ceil(Math.max(0, Math.min(...ys)));
    const w = Math.floor(Math.min(W, Math.max(...xs))) - x;
    const h = Math.floor(Math.min(H, Math.max(...ys))) - y;
    if (w < least || h < least) continue;
    const l = look(page, x, y, w, h);
    const full = w * h > W * H * 0.8; // A drawing on white has white edges and belongs to the paper. A photograph fills its frame.
    if (l.light < 0.4 || (l.colors > 150 && l.edge < 0.8 && !(full && l.light > 0.5))) photos.push([x, y, w, h]);
    else if (full) scan = true;
  }
  const g = setup();
  const paper = all.bright > 0.8 && all.share > 0.2 ? all.color.map((v) => (v > 0.985 ? 1 : v)) : [1, 1, 1];
  if (!g) {
    const [c, o] = out();
    o.filter = "invert(.93) hue-rotate(180deg)";
    o.drawImage(page, 0, 0);
    o.filter = "none";
    for (const [x, y, w, h] of photos) o.drawImage(page, x, y, w, h, x, y, w, h);
    return c.transferToImageBitmap();
  }
  const { gl, canvas } = g;
  canvas.width = W;
  canvas.height = H;
  gl.viewport(0, 0, W, H);
  gl.activeTexture(gl.TEXTURE1);
  if (scan) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 8, 12, 0, gl.RGBA, gl.UNSIGNED_BYTE, paperOf(page, W, H, paper));
  else
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGBA,
      1,
      1,
      0,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      new Uint8Array([...paper.map((v) => Math.round(v * 255)), 255]),
    );
  gl.activeTexture(gl.TEXTURE0);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, page);
  gl.uniform3fv(g.surface, surface);
  gl.uniform3fv(g.ink, ink);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  if (!photos.length) return canvas.transferToImageBitmap();
  const [c, o] = out();
  o.drawImage(canvas, 0, 0);
  for (const [x, y, w, h] of photos) {
    o.drawImage(page, x, y, w, h, x, y, w, h);
    dim(o, x, y, w, h);
  }
  return c.transferToImageBitmap();
}

onmessage = (e: MessageEvent<Job>) => {
  let page: ImageBitmap | null = null;
  try {
    page = recolor(e.data);
  } catch (x) {
    console.error(x);
  }
  e.data.page.close();
  postMessage({ n: e.data.n, page }, { transfer: page ? [page] : [] });
};
