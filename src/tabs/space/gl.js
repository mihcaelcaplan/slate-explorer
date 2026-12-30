// One program draws dots and streaks. Every show carries up to 2 x 12 numbers: where it lies in a 12-dimensional part of state A (P) and of state B (Q).
// The picture is a matrix times those numbers, so turning through the axes, gliding into another frame and morphing between layers all
// only change the matrix. The graphics card keeps the shows; nothing about them is sent again while things move.
// Two moments, 0 and 1, are given per call: a dot stands at moment uW between them, a streak runs from one to the other.
const rows = (v, m, e) => `vec3 ${v} = vec3(${[0, 1, 2].map(r => ['p0', 'p1', 'p2', 'q0', 'q1', 'q2'].map((a, k) => `dot(${m}[${6 * r + k}], ${a})`).join(' + ')).join(', ')}) - uC[${e}];`;
const VS = `precision highp float;
attribute vec4 p0, p1, p2, q0, q1, q2, c, m, d;      // m: size, end of streak (0 or 1), phase, streak strength; d: true distance in A and in B, how much it is there in A and in B
uniform vec4 M[18], N[18]; uniform vec3 uC[2]; uniform vec2 uT, uS; uniform vec4 uView; uniform vec2 uShift; uniform float uTrue, uGrow, uDpr, uLine, uW, uFlow, uTime, uFog, uFlat;
varying vec4 v; varying float r;
void main() {
  ${rows('a', 'M', 0)}
  ${rows('b', 'N', 1)}
  a.z *= 1. - uFlat; b.z *= 1. - uFlat;
  a *= mix(1., uS.x * mix(d.x, d.y, uT.x) / max(1e-4, length(a)), uTrue); b *= mix(1., uS.y * mix(d.x, d.y, uT.y) / max(1e-4, length(b)), uTrue);
  float w = uLine > .5 ? m.y : uW, there = mix(d.z, d.w, mix(uT.x, uT.y, w)), fade = 1.;      // there: also how near the show truly is, see focus.js
  if (uFlow > .5 && uLine < .5) { float t = fract(uTime + m.z); w = t * t * (3. - 2. * t); fade = smoothstep(0., .12, t) * (1. - smoothstep(.88, 1., t)); there = min(d.z, d.w); }
  vec3 s = mix(a, b, w); float z = min(s.z, 2.6), k = 3.2 / (3.2 - z), fog = mix(1., mix(clamp(.8 + .4 * s.z, .5, 1.), 1., there * there), uFog) * (1. - smoothstep(1.5, 2.3, s.z));
  vec2 px = uView.xy * .5 + uShift + vec2(s.x, -s.y) * k * uView.z; gl_Position = vec4(px.x / uView.x * 2. - 1., 1. - px.y / uView.y * 2., 0., 1.);
  r = m.x * mix(.8, 1., there) * k * uGrow * uDpr; gl_PointSize = 2. * r + 1.; v = vec4(c.rgb, c.a * fog * fade * there);
  if (uLine > .5) v.a *= m.w * (uFlow > .5 ? .25 + .75 * m.y : m.y);
}`;
const FS = `precision highp float; varying vec4 v; varying float r; uniform float uLine;
void main() { float a = v.a; if (uLine < .5) a *= clamp(r + .5 - length(gl_PointCoord - .5) * (2. * r + 1.), 0., 1.); if (a < .004) discard; gl_FragColor = vec4(v.rgb * a, a); }`;

const NAMES = ['p0', 'p1', 'p2', 'q0', 'q1', 'q2', 'm', 'd', 'c'], WIDE = 33, STRIDE = WIDE * 4;      // 32 floats and a colour
export function createGL(canvas) {
  const g = canvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true }); if (!g) return null;
  const pr = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, VS], [g.FRAGMENT_SHADER, FS]]) { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(x)); g.attachShader(pr, x); }
  NAMES.forEach((n, i) => g.bindAttribLocation(pr, i, n)); g.linkProgram(pr); if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(pr)); g.useProgram(pr); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
  const u = {}; for (let i = 0; i < g.getProgramParameter(pr, g.ACTIVE_UNIFORMS); i++) { const x = g.getActiveUniform(pr, i).name; u[x.replace('[0]', '')] = g.getUniformLocation(pr, x); }
  const buf = g.createBuffer(), one = g.createBuffer(); let n = 0;      // buf: every show twice, for streaks; one: once, for dots (WebGL allows no stride over 255 bytes)
  const point = () => NAMES.forEach((_, i) => { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, 4, i === 8 ? g.UNSIGNED_BYTE : g.FLOAT, i === 8, STRIDE, 16 * i); });
  return {
    // order: rows, drawn last to first in importance. s: { P, Q: 12 numbers per show or null, size, phase, streak, color(i) -> [r, g, b, a], dist: [A, B], has: [A, B] }
    load(order, s) {
      n = order.length; const f = new Float32Array(2 * n * WIDE), b = new Uint8Array(f.buffer);
      order.forEach((i, j) => { const col = s.color(i); for (let e = 0; e < 2; e++) { const o = (2 * j + e) * WIDE; for (let k = 0; k < 12; k++) { f[o + k] = s.P[12 * i + k]; if (s.Q) f[o + 12 + k] = s.Q[12 * i + k]; }
        f[o + 24] = s.size[i]; f[o + 25] = e; f[o + 26] = s.phase ? s.phase[i] : 0; f[o + 27] = s.streak ? s.streak[i] : 1; for (let k = 0; k < 2; k++) { f[o + 28 + k] = s.dist[k] ? s.dist[k][i] : 1; f[o + 30 + k] = (s.has[k] ? s.has[k][i] : 1) * (s.dim ? s.dim[k][i] : 1); } b.set(col, 4 * (o + 32)); } });
      g.bindBuffer(g.ARRAY_BUFFER, buf); g.bufferData(g.ARRAY_BUFFER, f, g.STATIC_DRAW);
      const d = new Float32Array(n * WIDE); for (let j = 0; j < n; j++) d.set(f.subarray(2 * j * WIDE, (2 * j + 1) * WIDE), j * WIDE); g.bindBuffer(g.ARRAY_BUFFER, one); g.bufferData(g.ARRAY_BUFFER, d, g.STATIC_DRAW);
    },
    size(w, h) { canvas.width = w; canvas.height = h; g.viewport(0, 0, w, h); },
    // a, b: { M: 18 vec4, c, t, S } for the two moments, the turn of the hand and the scale S already in M and c; streaks: draw the lines between them
    render({ a, b, W, H, R, ox, oy, near, grow, dpr, w, flow, time, streaks, fog, flat }) {
      g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); if (!n) return;
      g.uniform4fv(u.M, a.M); g.uniform4fv(u.N, b.M); g.uniform3fv(u.uC, [...a.c, ...b.c]); g.uniform2f(u.uT, a.t, b.t); g.uniform2f(u.uS, a.S, b.S);
      g.uniform4f(u.uView, W, H, R, 0); g.uniform2f(u.uShift, ox, oy); g.uniform1f(u.uTrue, near); g.uniform1f(u.uGrow, grow); g.uniform1f(u.uDpr, dpr); g.uniform1f(u.uW, w); g.uniform1f(u.uFlow, flow ? 1 : 0); g.uniform1f(u.uTime, time); g.uniform1f(u.uFog, fog); g.uniform1f(u.uFlat, flat ? 1 : 0);
      if (streaks) { g.bindBuffer(g.ARRAY_BUFFER, buf); point(); g.uniform1f(u.uLine, 1); g.drawArrays(g.LINES, 0, 2 * n); }
      g.bindBuffer(g.ARRAY_BUFFER, one); point(); g.uniform1f(u.uLine, 0); g.drawArrays(g.POINTS, 0, n);
    },
    end() { g.getExtension('WEBGL_lose_context')?.loseContext(); },
  };
}
