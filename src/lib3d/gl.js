// Dots and lines on the graphics card. All dots are one draw call, all lines another; moving, zooming, turning and the year only change a few
// numbers (uniforms), never the data. The projection is the same as project() in stars.js. Returns null where WebGL is missing.
const PLACE = `
uniform vec3 uC; uniform vec4 uTurn; uniform vec4 uView; uniform vec2 uShift; uniform float uFlat, uAsp, uYear, uDim;
float k; vec4 place(vec3 p) {
  vec3 q = p - uC; vec2 s; k = 1.;
  if (uFlat > .5) s = vec2(q.x * uAsp, q.y);
  else { float a = q.x * uTurn.x + q.z * uTurn.y, b = -q.x * uTurn.y + q.z * uTurn.x; k = 3.2 / max(.6, 3.2 - (q.y * uTurn.w + b * uTurn.z)); s = vec2(a, q.y * uTurn.z - b * uTurn.w) * k; }
  vec2 px = uView.xy * .5 + uShift + vec2(s.x, -s.y) * uView.z; return vec4(px.x / uView.x * 2. - 1., 1. - px.y / uView.y * 2., 0., 1.);
}
float out_(float year) { return mix(uDim, 1., clamp(uYear - year + 1., 0., 1.)); }`;
const DOT = [`attribute vec3 p; attribute vec4 c; attribute vec2 m; attribute vec3 q; uniform float uGrow, uDpr, uGlow, uMix, uFade; varying vec4 v; varying float r, ring; ${PLACE}
void main() { gl_Position = place(mix(p, q, uMix)); float big = abs(m.x), o = out_(m.y), s = big * mix(.75, 1., o) * k * uGrow; r = (uGlow > .5 ? s * 2.4 + 2. : s) * uDpr; gl_PointSize = 2. * r + 1.; v = vec4(c.rgb, c.a * o * (big > 3.5 ? 1. : uFade)); ring = m.x < 0. ? 1. : 0.; }`,
`varying vec4 v; varying float r, ring; uniform float uGlow, uDpr; uniform vec3 uPaper; void main() { float d = length(gl_PointCoord - .5) * (2. * r + 1.);
  if (ring > .5) {      // a hollow dot: a line in its colour, paper inside; it does not glow
    if (uGlow > .5) discard; float w = max(1., min(1.3, r / uDpr * .55)) * uDpr, all = v.a * clamp(r + .5 - d, 0., 1.); if (all <= 0.) discard; gl_FragColor = vec4(mix(uPaper, v.rgb, clamp(d - r + w + .5, 0., 1.)) * all, all); return; }
  if (uGlow > .5) { float t = max(0., 1. - d / r); float a = v.a * t * t * .42; gl_FragColor = vec4(v.rgb * a, 0.); return; }
  float a = v.a * clamp(r + .5 - d, 0., 1.); if (a <= 0.) discard; gl_FragColor = vec4(v.rgb * a, a); }`];
// A line's alpha follows its strength; uCut hides the weak ones when seen from afar.
const LINE = [`attribute vec3 p; attribute vec4 c; attribute vec2 m; attribute vec3 q; uniform float uCut, uGain, uMix; varying vec4 v; ${PLACE}
void main() { gl_Position = place(mix(p, q, uMix)); float o = clamp((out_(m.y) - uDim) / (1. - uDim), 0., 1.); v = vec4(c.rgb, c.a * o * uGain * smoothstep(uCut, min(1.2, uCut + .45), m.x)); }`,
`varying vec4 v; void main() { if (v.a < .004) discard; gl_FragColor = vec4(v.rgb * v.a, v.a); }`];

export function createGL(canvas) {
  const g = canvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true }); if (!g) return null;
  const make = ([vs, fs]) => {
    const pr = g.createProgram(); for (const [t, src] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const s = g.createShader(t); g.shaderSource(s, `precision highp float;${src}`); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(s)); g.attachShader(pr, s); }
    ['p', 'c', 'm', 'q'].forEach((n, i) => g.bindAttribLocation(pr, i, n)); g.linkProgram(pr); const u = {}, n = g.getProgramParameter(pr, g.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const x = g.getActiveUniform(pr, i).name; u[x] = g.getUniformLocation(pr, x); }
    return { pr, u, p: g.createBuffer(), c: g.createBuffer(), m: g.createBuffer(), q: g.createBuffer(), n: 0 };
  };
  let dot, line; try { dot = make(DOT); line = make(LINE); } catch (e) { console.warn('No WebGL drawing:', e.message); return null; }
  g.enable(g.BLEND); g.disable(g.DEPTH_TEST);
  const fill = (o, { p, c, m, q, n }) => { for (const [k, v] of [['p', p], ['c', c], ['m', m], ['q', q || p]]) { g.bindBuffer(g.ARRAY_BUFFER, o[k]); g.bufferData(g.ARRAY_BUFFER, v, g.DYNAMIC_DRAW); } o.n = n; };
  function use(o, s) {
    g.useProgram(o.pr); [['p', 3, g.FLOAT, false], ['c', 4, g.UNSIGNED_BYTE, true], ['m', 2, g.FLOAT, false], ['q', 3, g.FLOAT, false]].forEach(([k, n, t, norm], i) => { g.bindBuffer(g.ARRAY_BUFFER, o[k]); g.enableVertexAttribArray(i); g.vertexAttribPointer(i, n, t, norm, 0, 0); });
    const u = o.u; g.uniform3f(u.uC, ...s.C); g.uniform4f(u.uTurn, Math.cos(s.yaw), Math.sin(s.yaw), Math.cos(s.pitch), Math.sin(s.pitch)); g.uniform4f(u.uView, s.W, s.H, s.R, 0); g.uniform2f(u.uShift, s.ox, s.oy);
    g.uniform1f(u.uFlat, s.flat ? 1 : 0); g.uniform1f(u.uAsp, s.asp); g.uniform1f(u.uYear, s.year); g.uniform1f(u.uDim, .13); g.uniform1f(u.uMix, s.mix || 0);
  }
  return {
    // p: xyz per vertex; c: rgba bytes; m: size (dots, negative: hollow) or strength (lines), and year of release; q: where it goes when the view is mixed
    dots: v => fill(dot, v), lines: v => fill(line, v),
    lost: () => g.isContextLost(),
    size(w, h) { canvas.width = w; canvas.height = h; g.viewport(0, 0, w, h); },
    render(s) {
      g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
      if (line.n) { use(line, s); g.uniform1f(line.u.uCut, s.cut); g.uniform1f(line.u.uGain, s.gain); g.drawArrays(g.LINES, 0, line.n); }
      if (!dot.n) return; use(dot, s); g.uniform1f(dot.u.uGrow, s.grow); g.uniform1f(dot.u.uDpr, s.dpr); g.uniform3f(dot.u.uPaper, ...(s.paper || [1, 1, 1])); g.uniform1f(dot.u.uFade, s.fade ?? 1);
      if (s.glow) { g.blendFunc(g.ONE, g.ONE); g.uniform1f(dot.u.uGlow, 1); g.drawArrays(g.POINTS, 0, dot.n); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); }
      g.uniform1f(dot.u.uGlow, 0); g.drawArrays(g.POINTS, 0, dot.n);
    },
  };
}
