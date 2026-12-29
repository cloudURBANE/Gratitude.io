/* Collision against oriented boxes, light probes for moving things, and the bone rig. */
"use strict";
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = a => Math.hypot(a[0], a[1], a[2]), norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)], dist = (a, b) => len(sub(a, b));
/* quaternions [x,y,z,w] */
const Q = {
  id: () => [0, 0, 0, 1], mul: (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]],
  rot: (q, v) => { const x = q[0], y = q[1], z = q[2], w = q[3], a = 2 * (y * v[2] - z * v[1]), b = 2 * (z * v[0] - x * v[2]), c = 2 * (x * v[1] - y * v[0]); return [v[0] + w * a + y * c - z * b, v[1] + w * b + z * a - x * c, v[2] + w * c + x * b - y * a]; },
  inv: q => [-q[0], -q[1], -q[2], q[3]], ax: (a, t) => { const s = Math.sin(t / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(t / 2)]; },
  /* applied z, then y, then x */
  e: (x, y, z) => { const a = Math.sin(x / 2), b = Math.cos(x / 2), c = Math.sin(y / 2), d = Math.cos(y / 2), e = Math.sin(z / 2), f = Math.cos(z / 2); return [a * d * f + b * c * e, b * c * f - a * d * e, b * d * e + a * c * f, b * d * f - a * c * e]; },
  slerp: (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = d < 0 ? -1 : 1; const r = [0, 1, 2, 3].map(i => a[i] * (1 - t) + b[i] * t * s), l = Math.hypot(...r) || 1; return r.map(x => x / l); },
  to: (a, b, m = 9) => { const d = clamp(dot(a, b), -1, 1); let c = cross(a, b), l = len(c); if (l < 1e-6) { if (d > 0) return Q.id(); c = [0, 1, 0]; l = 1; } return Q.ax(mul(c, 1 / l), Math.min(Math.acos(d), m)); },
  basis: (x, y, z) => { const t = x[0] + y[1] + z[2]; let q; if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4]; } else if (x[0] > y[1] && x[0] > z[2]) { const s = Math.sqrt(1 + x[0] - y[1] - z[2]) * 2; q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s]; } else if (y[1] > z[2]) { const s = Math.sqrt(1 + y[1] - x[0] - z[2]) * 2; q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s]; } else { const s = Math.sqrt(1 + z[2] - x[0] - y[1]) * 2; q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s]; } return q; },
  mirror: q => [q[0], -q[1], -q[2], q[3]]
};

class World {
  constructor(L, skyA) {
    const G = v => [v[0], v[2], -v[1]]; this.skyA = skyA; this.lamps = [];
    this.box = L.col.map(b => {
      let R = b.M; if (!R) { const [x, y, z] = b.r, cx = Math.cos(x), sx = Math.sin(x), cy = Math.cos(y), sy = Math.sin(y), cz = Math.cos(z), sz = Math.sin(z); R = [[cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz], [cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz], [-sy, sx * cy, cx * cy]]; }
      const ax = [0, 1, 2].map(i => G([R[0][i], R[1][i], R[2][i]])), h = b.s.map(x => x / 2), c = G(b.c), e = [0, 1, 2].map(k => h[0] * Math.abs(ax[0][k]) + h[1] * Math.abs(ax[1][k]) + h[2] * Math.abs(ax[2][k])); return { c, ax, h, k: b.k, lo: sub(c, e), hi: add(c, e), e };
    });
    for (const l of L.lamps) { const p = G(l.p); if (l.k === 'lamp') this.lamps.push({ p: [p[0], p[1] - .45, p[2]], c: [1, .56, .22], e: 90 / (4 * Math.PI) / Math.PI, r: 9, n: null }); if (l.k === 'win') this.lamps.push({ p, c: [1, .5, .18], e: 22 * l.w * l.h / Math.PI / Math.PI, r: 12, n: G(l.n) }); if (l.k === 'vend') { this.vend = p; this.lamps.push({ p: add(p, [.4, 0, 0]), c: [.5, .85, 1], e: 90 / Math.PI / Math.PI, r: 8, n: [1, 0, 0] }); } }
    this.dirs = Array.from({ length: 26 }, (_, i) => { const y = 1 - (i + .5) / 26 * 2, r = Math.sqrt(1 - y * y), a = i * 2.399963; return [r * Math.cos(a), y, r * Math.sin(a)]; });
  }
  /* push a sphere out of the boxes; returns the strongest contact normals */
  push(p, r, out) {
    for (const b of this.box) {
      if (p[0] + r < b.lo[0] || p[0] - r > b.hi[0] || p[1] + r < b.lo[1] || p[1] - r > b.hi[1] || p[2] + r < b.lo[2] || p[2] - r > b.hi[2]) continue;
      const d = sub(p, b.c), l = b.ax.map(a => dot(a, d)), q = l.map((x, i) => clamp(x, -b.h[i], b.h[i])), v = [l[0] - q[0], l[1] - q[1], l[2] - q[2]], m = len(v); let n, dp;
      if (m > 1e-6) { if (m >= r) continue; dp = r - m; n = [0, 1, 2].map(k => (b.ax[0][k] * v[0] + b.ax[1][k] * v[1] + b.ax[2][k] * v[2]) / m); }
      else { let j = 0, bd = 1e9; for (let i = 0; i < 3; i++) { const g = b.h[i] - Math.abs(l[i]); if (g < bd) { bd = g; j = i; } } n = mul(b.ax[j], Math.sign(l[j]) || 1); dp = bd + r; }
      p[0] += n[0] * dp; p[1] += n[1] * dp; p[2] += n[2] * dp; if (out) out.push([n, b, dp]);
    }
  }
  near(p, max) { /* closest surface point */
    let best = null, bd = max; for (const b of this.box) { if (p[0] + bd < b.lo[0] || p[0] - bd > b.hi[0] || p[1] + bd < b.lo[1] || p[1] - bd > b.hi[1] || p[2] + bd < b.lo[2] || p[2] - bd > b.hi[2]) continue; const d = sub(p, b.c), l = b.ax.map(a => dot(a, d)), q = l.map((x, i) => clamp(x, -b.h[i], b.h[i])); const v = [l[0] - q[0], l[1] - q[1], l[2] - q[2]], m = len(v); if (m < bd) { bd = m; let n, s; if (m > 1e-5) { n = [0, 1, 2].map(k => (b.ax[0][k] * v[0] + b.ax[1][k] * v[1] + b.ax[2][k] * v[2]) / m); s = add(p, n, -m); } else { let j = 0, g = 1e9; for (let i = 0; i < 3; i++) { const z = b.h[i] - Math.abs(l[i]); if (z < g) { g = z; j = i; } } n = mul(b.ax[j], Math.sign(l[j]) || 1); s = add(p, n, g); } best = { p: s, n, b, d: m }; } } return best;
  }
  ray(o, d, max, any) {
    let t = max, hit = null; const iv = [1 / (d[0] || 1e-9), 1 / (d[1] || 1e-9), 1 / (d[2] || 1e-9)];
    for (const b of this.box) {
      let a = 0, z = t; for (let k = 0; k < 3; k++) { let t1 = (b.lo[k] - o[k]) * iv[k], t2 = (b.hi[k] - o[k]) * iv[k]; if (t1 > t2) { const s = t1; t1 = t2; t2 = s; } if (t1 > a) a = t1; if (t2 < z) z = t2; if (a > z) break; } if (a > z) continue;
      const w = sub(o, b.c); let n0 = -1e9, n1 = 1e9, j = 0, sg = 1, ok = true; for (let i = 0; i < 3; i++) { const e = dot(b.ax[i], w), f = dot(b.ax[i], d); if (Math.abs(f) < 1e-9) { if (Math.abs(e) > b.h[i]) { ok = false; break; } continue; } let t1 = (-e - b.h[i]) / f, t2 = (-e + b.h[i]) / f, s = -1; if (t1 > t2) { const q = t1; t1 = t2; t2 = q; s = 1; } if (t1 > n0) { n0 = t1; j = i; sg = s; } if (t2 < n1) n1 = t2; if (n0 > n1) { ok = false; break; } }
      if (ok && n0 > 1e-4 && n0 < t) { t = n0; hit = { t, b, n: mul(b.ax[j], sg) }; if (any) return hit; }
    } if (hit) hit.p = add(o, d, hit.t); return hit;
  }
  clear(a, b) { const d = sub(b, a), l = len(d); return l < .05 || !this.ray(a, mul(d, 1 / l), l - .05, true); }
  /* ambient cube + visibility of the three key lights at a point */
  probe(p, o) {
    const A = new Float32Array(18), W = new Float32Array(6), put = (d, c, w) => { for (let k = 0; k < 3; k++) { const f = k * 2 + (d[k] > 0 ? 0 : 1), x = d[k] * d[k] * w; A[f * 3] += c[0] * x; A[f * 3 + 1] += c[1] * x; A[f * 3 + 2] += c[2] * x; W[f] += x; } }, S = this.skyA;
    for (const d of this.dirs) { const h = this.ray(p, d, 40, false); let c; if (h) { const g = h.b.k === 'snow' ? .5 : .17; c = [0, 1, 2].map(k => S[6 + k] * g * (h.n[1] > .5 ? 1 : .45)); } else { const s = d.map(x => x * x), f = [d[0] > 0 ? 0 : 1, d[1] > 0 ? 2 : 3, d[2] > 0 ? 4 : 5]; c = [0, 1, 2].map(k => s[0] * S[f[0] * 3 + k] + s[1] * S[f[1] * 3 + k] + s[2] * S[f[2] * 3 + k]); } put(d, c, 1); }
    for (let i = 0; i < 6; i++) for (let k = 0; k < 3; k++) A[i * 3 + k] /= Math.max(W[i], .01);
    for (const l of this.lamps) { const v = sub(l.p, p), r = len(v); if (r > l.r) continue; const d = mul(v, 1 / r), g = l.n ? Math.max(0, -dot(d, l.n)) : 1; if (g <= 0 || !this.clear(p, add(l.p, l.n || d, l.n ? .3 : -.25))) continue; const e = l.e * g / (r * r + .3); for (let k = 0; k < 3; k++) { const f = k * 2 + (d[k] > 0 ? 0 : 1); for (let j = 0; j < 3; j++) A[f * 3 + j] += l.c[j] * e * Math.abs(d[k]); } }
    const v = [this.ray(p, MOON, 90, true) ? 0 : 1]; for (let i = 0; i < 2; i++) v.push(this.clear(p, FLOODS[i].slice(0, 3)) ? 1 : 0); o.amb = A; o.vis = v; return o;
  }
}
/* eases a light probe on a moving thing so it never pops when crossing a shadow */
class Lit { constructor(w) { this.w = w; this.amb = new Float32Array(18); this.vis = [0, 0, 0]; this.t = 0; this.first = true; } step(p, dt) { this.t -= dt; if (this.t <= 0) { this.t = .16 + Math.random() * .08; this.go = this.w.probe(p, {}); } const k = this.first ? 1 : 1 - Math.exp(-dt * 9); this.first = false; for (let i = 0; i < 18; i++) this.amb[i] += (this.go.amb[i] - this.amb[i]) * k; for (let i = 0; i < 3; i++) this.vis[i] += (this.go.vis[i] - this.vis[i]) * k; } }

class Rig {
  constructor(B) { this.n = B.length; this.ix = {}; B.forEach((b, i) => this.ix[b.n] = i); this.p = B.map(b => b.p == null ? -1 : this.ix[b.p]); this.h = B.map(b => b.h); this.t = B.map(b => b.t); this.q = B.map(() => Q.id()); this.wq = B.map(() => Q.id()); this.wp = B.map(b => b.h.slice()); this.off = [0, 0, 0]; this.B = new Float32Array(this.n * 12); }
  set(n, q) { this.q[this.ix[n]] = q; }
  ease(n, q, k) { const i = this.ix[n]; this.q[i] = Q.slerp(this.q[i], q, k); }
  world(i) { const p = this.p[i]; if (p < 0) { this.wq[i] = this.q[i]; this.wp[i] = add(this.h[i], this.off); } else { this.wq[i] = Q.mul(this.wq[p], this.q[i]); this.wp[i] = add(this.wp[p], Q.rot(this.wq[p], sub(this.h[i], this.h[p]))); } }
  solve() { const B = this.B; for (let i = 0; i < this.n; i++) { this.world(i); const [x, y, z, w] = this.wq[i], t = sub(this.wp[i], Q.rot(this.wq[i], this.h[i])), o = i * 12; B[o] = 1 - 2 * (y * y + z * z); B[o + 1] = 2 * (x * y - w * z); B[o + 2] = 2 * (x * z + w * y); B[o + 3] = t[0]; B[o + 4] = 2 * (x * y + w * z); B[o + 5] = 1 - 2 * (x * x + z * z); B[o + 6] = 2 * (y * z - w * x); B[o + 7] = t[1]; B[o + 8] = 2 * (x * z - w * y); B[o + 9] = 2 * (y * z + w * x); B[o + 10] = 1 - 2 * (x * x + y * y); B[o + 11] = t[2]; } }
  at(n, v) { const i = typeof n === 'number' ? n : this.ix[n]; return v ? add(this.wp[i], Q.rot(this.wq[i], sub(v, this.h[i]))) : this.wp[i]; }
  mid(i) { return this.at(i, mix3(this.h[i], this.t[i], .5)); }
  bind(i, m) { return add(this.h[i], Q.rot(Q.inv(this.wq[i]), sub(m, this.wp[i]))); } /* posed model point -> bind space */
}
/* rotates the chain so its forward axis turns towards a model-space point; solves parents first */
function aimChain(rig, names, target, fwd, max, k) { names.forEach((n, j) => { const i = rig.ix[n], p = rig.p[i]; rig.world(p); const o = add(rig.wp[p], Q.rot(rig.wq[p], sub(rig.h[i], rig.h[p]))), d = Q.rot(Q.inv(rig.wq[p]), norm(sub(target, o))); rig.q[i] = Q.slerp(rig.q[i], Q.to(fwd, d, max * (j + 1.5) / names.length), k); rig.world(i); }); }
