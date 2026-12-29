/* Procedurally animated creatures: the two dragons, rime-walkers and wall-crawling stalkers. */
"use strict";
const AX = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }, ek = (r, dt) => 1 - Math.exp(-r * dt);

class Dragon {
  constructor(g, kind, model, mats) {
    this.g = g; this.kind = kind; this.big = kind === 'dread'; this.sc = this.big ? 1.4 : 1; this.rig = new Rig(model[0].bones); this.ud = { B: this.rig.B, amb: g.gfx.skyA, vis: [1, 1, 1], wd: new Float32Array(24), fx: [0, 0, 0, 0] }; this.meshes = [];
    model.forEach((m, i) => { const o = g.gfx.build(m, mats[i]); for (const k in o) { o[k].ud = this.ud; this.meshes.push(o[k]); } }); g.gfx.cast(this.meshes, this.rig.n);
    this.M = new BABYLON.Matrix(); this.p = [60, 60, -90]; this.v = [0, 0, 20]; this.q = Q.id(); this.fl = 0; this.pose = { flap: 1, fold: 0, cling: 0, jaw: 0, rear: 0 }; this.pc = { ...this.pose }; this.wi = 0; this.t = rnd(9); this.look = null; this.hpMax = this.big ? 4200 : 2000; this.hp = this.hpMax; this.state = 'away'; this.st = 0; this.vis = false; this.bank = 0; this.flash = 0; this.turn = this.big ? .42 : .62; this.spd = this.big ? 23 : 29; this.wayI = 0;
    const R = this.rig.ix; this.sph = [['head', .75], ['neck4', .62], ['neck2', .95], ['chest', 1.75], ['spine', 1.45], ['hips', 1.4], ['tail1', .9], ['tail3', .6], ['uarmL', .6], ['uarmR', .6], ['thighL', .8], ['thighR', .8]].map(([n, r]) => [R[n], r * (this.big ? 1.2 : 1)]);
    if (this.big) this.chainInit(); this.vis = true; this.show(false);
  }
  show(on) { if (this.vis === on) return; this.vis = on; this.meshes.forEach(m => m.setEnabled(on)); if (this.links) { this.links.forEach(l => l.setEnabled(on)); this.collar.setEnabled(on); } }
  toW(m) { return add(this.p, Q.rot(this.q, mul(m, this.sc))); }
  toM(w) { return mul(Q.rot(Q.inv(this.q), sub(w, this.p)), 1 / this.sc); }
  mouth() { const r = this.rig; return this.toW(r.at('head', [0, 1.5, -10.7])); }
  fwd() { return Q.rot(this.q, Q.rot(this.rig.wq[this.rig.ix.head], [0, -.12, -.99])); }
  wound(bone, wp, hot) { const m = this.rig.bind(bone, this.toM(wp)); this.ud.wd.set([m[0], m[1], m[2], (hot ? -1 : 1) * rnd(.32, .5)], this.wi * 4); this.wi = (this.wi + 1) % 6; if (hot) this.ud.fx[2] = 1; }
  /* nearest body sphere to a point */
  touch(p, reach) { if (!this.vis) return null; const m = this.toM(p); let b = null, bd = reach / this.sc; for (const [i, r] of this.sph) { const c = this.rig.mid(i), d = dist(c, m) - r; if (d < bd) { bd = d; b = { i, d: d * this.sc, c: this.toW(c), r: r * this.sc }; } } if (b) b.p = add(b.c, norm(sub(p, b.c)), b.r * .95); return b; }
  rayHit(o, d, max) { if (!this.vis) return null; let b = null; for (const [i, r] of this.sph) { const c = this.toW(this.rig.mid(i)), w = sub(c, o), t = dot(w, d), R = r * this.sc; if (t < 0 || t > max) continue; const e = dot(w, w) - t * t; if (e < R * R && (!b || t - Math.sqrt(R * R - e) < b.t)) b = { t: t - Math.sqrt(R * R - e), i }; } if (b) b.p = add(o, d, b.t); return b; }
  /* steer like something that weighs tonnes: limited turn rate, bank from lateral pull */
  steer(to, spd, dt, k = 1) {
    const d = norm(sub(to, this.p)), s = len(this.v) || 1, f = mul(this.v, 1 / s), q = Q.to(f, d, this.turn * k * dt), n = Q.rot(q, f), ns = lerp(s, spd, ek(.8, dt)), lat = dot(cross(f, n), [0, 1, 0]) / Math.max(dt, 1e-4); this.v = mul(n, ns); this.p = add(this.p, this.v, dt); this.bank = lerp(this.bank, clamp(lat * 1.35, -1.1, 1.1), ek(1.8, dt)); this.face(n, this.bank, dt, 4);
  }
  face(f, bank, dt, k) { const z = mul(f, -1); let x = norm(cross([0, 1, 0], z)); if (!isFinite(x[0]) || len(x) < .5) x = [1, 0, 0]; const y = cross(z, x), q = Q.mul(Q.basis(x, y, z), Q.ax(AX.z, bank)); this.q = Q.slerp(this.q, q, ek(k, dt)); }
  animate(dt) {
    const R = this.rig, P = this.pc, T = this.pose; this.t += dt; for (const k in P) P[k] = lerp(P[k], T[k], ek(k === 'jaw' ? 7 : 2.4, dt)); const F = P.fold, U = 1 - F, w = (this.big ? 3.1 : 4.1) * (.55 + .6 * P.flap); this.fl += dt * w; const a = this.fl, A = P.flap * U, t = this.t, C = P.cling;
    if (this.vis && P.flap > .55 && U > .5 && Math.sin(a) < 0 && Math.sin(a - dt * w) >= 0) this.g.snd('wing', this.p, this.big ? 1.5 : 1);
    const s = (n, x, y, z) => { R.set(n + 'L', Q.e(x, y, z)); R.set(n + 'R', Q.mirror(Q.e(x, y, z))); }, up = Math.sin(a), l1 = Math.sin(a - .75), l2 = Math.sin(a - 1.35), l3 = Math.sin(a - 1.9), rec = Math.max(0, Math.cos(a)) * A, tw = Math.sin(t * 1.3) * .02;
    /* wings: the wrist lags the shoulder, the fingertips lag the wrist, and the wing half-closes on the way up */
    s('arm', -.12 * A * Math.cos(a), -.72 * F - .18 * rec, .13 * U + .62 * A * up + .30 * F + tw); s('fore', 0, 1.02 * F + .38 * rec, .05 * U + .40 * A * l1 - .16 * F);
    s('f0a', .05, -1.50 * F - .52 * rec, .28 * A * l2 - .05 * F); s('f1a', .03, -.95 * F - .30 * rec, .30 * A * l2 - .10 * F); s('f2a', 0, -.52 * F - .16 * rec, .30 * A * l2 - .16 * F); s('f3a', 0, -.20 * F, .24 * A * l2 - .2 * F);
    for (let i = 0; i < 4; i++) s('f' + i + 'b', 0, -.10 * F, -.07 * U + .30 * A * l3 + .02 * Math.sin(t * 7 + i * 1.7) * U);
    /* body */
    const br = Math.sin(t * 1.15) * .02; R.ease('hips', Q.e(.05 * A * l1 + .04, 0, 0), ek(6, dt)); R.ease('spine', Q.e(-.05 * A * l1 + .10 * C + br, 0, 0), ek(6, dt)); R.ease('chest', Q.e(-.05 * A * up + .16 * C + .3 * P.rear, 0, 0), ek(6, dt)); R.off = [0, -.28 * A * up, 0];
    for (let i = 1; i < 7; i++) R.ease('tail' + i, Q.e(-.035 * A * Math.sin(a - i * .55) - .05 * C + .03 * Math.sin(t * .8 + i), .07 * Math.sin(t * .75 - i * .6) - this.bank * .09 + (C ? .10 * Math.sin(t * .5 - i * .5) : 0), 0), ek(4, dt));
    /* legs: tucked in flight, gripping stone when perched */
    const L = (n, f, c) => s(n, lerp(f[0], c[0], C), lerp(f[1], c[1], C), lerp(f[2], c[2], C)); L('thigh', [-.95, .12, -.12], [-.05, -.35, .35]); L('shin', [-.35, 0, 0], [.32, 0, 0]); L('foot', [-1.05, 0, 0], [-1.1, 0, 0]); L('uarm', [-.62, 0, -.1], [.35, .2, .35]); L('larm', [1.15, 0, 0], [.35, 0, 0]); L('hand', [-.9, 0, 0], [-1.0, 0, 0]);
    const nk = ['neck1', 'neck2', 'neck3', 'neck4', 'head']; if (this.look) { R.solve(); aimChain(R, nk, this.toM(this.look), [0, 0, -1], C > .5 ? 2.6 : 1.5, ek(this.lookK || 3.2, dt)); } else nk.forEach((n, i) => R.ease(n, Q.e(.05 * Math.sin(a - i * .5) * A + [.16, .06, -.06, -.12, -.16][i], .03 * Math.sin(t * .9 + i), 0), ek(3, dt)));
    R.ease('jaw', Q.e(-.62 * P.jaw - .02, 0, 0), ek(14, dt)); R.solve(); this.ud.fx[2] *= Math.exp(-dt * .8);
    const [x, y, z, ww] = this.q, S = this.sc; BABYLON.Matrix.FromValuesToRef((1 - 2 * (y * y + z * z)) * S, 2 * (x * y + ww * z) * S, 2 * (x * z - ww * y) * S, 0, 2 * (x * y - ww * z) * S, (1 - 2 * (x * x + z * z)) * S, 2 * (y * z + ww * x) * S, 0, 2 * (x * z + ww * y) * S, 2 * (y * z - ww * x) * S, (1 - 2 * (x * x + y * y)) * S, 0, ...this.p, 1, this.M); this.meshes.forEach(m => m.freezeWorldMatrix(this.M)); if (this.links) this.chainStep(dt);
  }
  /* the broken 1971 collar, still dragging its chains */
  chainInit() {
    const S = this.g.gfx.scene, X = this.g.gfx, mat = this.g.mat.iron, ud = { amb: X.skyA, vis: [1, 1, 1] }, MB = BABYLON.MeshBuilder; this.links = []; this.cp = []; const NC = 2, NL = 15;
    const ring = MB.CreateCylinder('collar', { height: .62, diameter: 2.62, tessellation: 40, cap: 0 }, S), inner = MB.CreateTorus('c1', { diameter: 2.62, thickness: .16, tessellation: 40 }, S), i2 = inner.clone('c2'); inner.position.y = .3; i2.position.y = -.3; const parts = [ring, inner, i2]; for (let i = 0; i < 10; i++) { const b = MB.CreateSphere('b', { diameter: .15, segments: 6 }, S), a = i / 10 * 6.283; b.position.set(Math.cos(a) * 1.32, 0, Math.sin(a) * 1.32); parts.push(b); } for (const a of [0, 3.14]) { const lug = MB.CreateTorus('lug', { diameter: .5, thickness: .13, tessellation: 16 }, S); lug.rotation.set(1.57, a, 0); lug.position.set(Math.cos(a) * 1.5, 0, Math.sin(a) * 1.5); parts.push(lug); } this.collar = BABYLON.Mesh.MergeMeshes(parts, true, true); this.collar.scaling.set(this.sc, this.sc, this.sc);
    const l0 = MB.CreateTorus('link', { diameter: .52, thickness: .13, tessellation: 18 }, S); l0.scaling.z = 1.55; l0.bakeCurrentTransformIntoVertices(); for (let c = 0; c < NC; c++) for (let i = 0; i < NL - c * 5; i++) { const m = l0.clone('l'); this.links.push(m); this.cp.push({ c, i, p: [0, 0, 0], o: [0, 0, 0] }); } l0.dispose(); [...this.links, this.collar].forEach(m => { m.material = mat; m.ud = ud; m.alwaysSelectAsActiveMesh = true; m.rotationQuaternion = new BABYLON.Quaternion(); }); X.cast([...this.links, this.collar], 0);
  }
  chainStep(dt) {
    const R = this.rig, i = R.ix.neck1, c = this.toW(R.at(i, [0, 1.0, -4.05])), q = Q.mul(this.q, Q.mul(R.wq[i], Q.ax(AX.x, -1.08))), up = Q.rot(q, [0, 1, 0]); this.collar.position.set(...c); this.collar.rotationQuaternion.set(...q); const h = Math.min(dt, .033), L = .62 * this.sc;
    this.cp.forEach((k, n) => { const a = k.c ? Math.PI : 0; if (!k.i) { k.o = k.p; k.p = add(c, Q.rot(q, [Math.cos(a) * 1.72 * this.sc, 0, 0])); if (this.cinit !== true) k.o = k.p; } else { const pr = this.cp[n - 1]; if (!this.cinit) { k.p = add(pr.p, [0, -L, 0]); k.o = k.p; } const v = mul(sub(k.p, k.o), .992); k.o = k.p; k.p = add(add(k.p, v), [0, -9.8 * h * h, 0]); if (k.p[1] < .15 && Math.abs(k.p[0]) < 35 && Math.abs(k.p[2]) < 30) k.p[1] = .15; } }); this.cinit = true;
    for (let it = 0; it < 5; it++) for (let n = 1; n < this.cp.length; n++) { const k = this.cp[n]; if (!k.i) continue; const p = this.cp[n - 1], d = sub(k.p, p.p), l = len(d) || 1, e = (l - L) / l; if (p.i) { p.p = add(p.p, d, e * .5); k.p = add(k.p, d, -e * .5); } else k.p = add(k.p, d, -e); }
    this.cp.forEach((k, n) => { const o = k.i ? this.cp[n - 1].p : k.p, z = k.i ? norm(sub(k.p, o)) : up, x = norm(cross(Math.abs(z[1]) > .9 ? [1, 0, 0] : [0, 1, 0], z)), y = cross(z, x), m = this.links[n]; m.position.set(...(k.i ? mix3(k.p, o, .5) : k.p)); m.rotationQuaternion.set(...Q.mul(Q.basis(x, y, z), Q.ax(AX.z, n % 2 * 1.57))); m.scaling.set(this.sc, this.sc, this.sc); });
  }
}

class Infected {
  constructor(g, model, mats, kind) { this.g = g; this.kind = kind; this.rig = new Rig(model.bones); this.lit = new Lit(g.world); this.ud = { B: this.rig.B, amb: this.lit.amb, vis: this.lit.vis, wd: new Float32Array(24), fx: [0, 0, 0, 0] }; const o = g.gfx.build(model, mats); this.meshes = Object.values(o); this.meshes.forEach(m => m.ud = this.ud); g.gfx.cast(this.meshes, this.rig.n); this.M = new BABYLON.Matrix(); this.free(); }
  free() { this.on = false; this.meshes.forEach(m => m.setEnabled(false)); }
  spawn(p, stalk, hp) { Object.assign(this, { on: true, p: p.slice(), v: [0, 0, 0], yaw: rnd(6.28), stalk, hp, hpM: hp, st: stalk ? 'cling' : 'rise', t: 0, ph: rnd(6), atk: 0, stag: 0, dead: 0, n: [0, 1, 0], f: [0, 0, 1], spd: stalk ? rnd(3.4, 4.2) : rnd(1.15, 1.9), run: 0, seed: Math.random(), cool: 0, wi: 0, fall: rnd() < .5 ? -1 : 1, q: Q.id(), sc: rnd(.96, 1.06), moan: rnd(2, 9), stuck: 0 }); this.rig.off = [0, 0, 0]; this.ud.wd.fill(0); this.ud.fx = [0, 0, 0, 0]; this.lit.first = true; this.meshes.forEach(m => m.setEnabled(true)); }
  head() { return this.toW(this.rig.at('head', [0, 1.68, .04])); }
  toW(m) { return add(this.p, Q.rot(this.q, mul(m, this.sc))); }
  toM(w) { return mul(Q.rot(Q.inv(this.q), sub(w, this.p)), 1 / this.sc); }
  chest() { return this.toW(this.rig.mid(this.rig.ix.chest)); }
  hurt(d, at, hot, dir) {
    if (this.dead) return false; this.hp -= d; let b = 0, bd = 9; const m = this.toM(at); for (let i = 0; i < this.rig.n; i++) { const e = dist(this.rig.mid(i), m); if (e < bd) { bd = e; b = i; } } const s = this.rig.bind(b, m); this.ud.wd.set([...s, (hot ? -1 : 1) * rnd(.13, .2)], this.wi * 4); this.wi = (this.wi + 1) % 6; if (hot) this.ud.fx[2] = 1; this.stag = hot ? .55 : .35; this.v = add(this.v, dir, hot ? 3 : 2); if (this.st === 'cling' || this.st === 'crawl') { this.st = 'air'; this.v = add(mul(this.n, 3), dir, 1); }
    if (this.hp <= 0) { this.dead = 1e-3; this.shat = hot; if (hot) { this.g.shatter(this); this.free(); } return true; } return false;
  }
  update(dt) {
    const g = this.g, W = g.world, pl = g.pl; this.t += dt; this.stag = Math.max(0, this.stag - dt); this.cool -= dt; this.ud.fx[2] *= Math.exp(-dt * 1.4); const R = this.rig, k = ek(9, dt);
    if (this.dead) { this.dead += dt; this.v = [this.v[0] * .92, this.v[1] - 14 * dt, this.v[2] * .92]; this.p = add(this.p, this.v, dt); this.p[1] = Math.max(this.p[1], this.floor(this.p)); this.poseDead(ek(7, dt)); if (this.dead > 7) this.ud.fx[0] = (this.dead - 7) / 1.6; if (this.dead > 8.6) return this.free(); return this.fin(dt); }
    /* heat draws them: a burning kunai beats a hidden ninja */
    let tg = pl.p, lure = g.lure(this.p, 16); if (lure) tg = lure; const to = sub(tg, this.p), d = Math.hypot(to[0], to[2]), alive = !pl.dead;
    if (this.stalk) return this.stalkStep(dt, tg, lure); this.moan -= dt; if (this.moan < 0) { this.moan = rnd(5, 14); if (dist(this.p, pl.p) < 24) g.snd('moan', this.head(), .8 + this.seed * .5); }
    const want = Math.atan2(to[0], to[2]); let da = want - this.yaw; da = Math.atan2(Math.sin(da), Math.cos(da)); if (this.st === 'rise') { if (this.t > 1.5) this.st = 'go'; } else if (!this.stag) this.yaw += clamp(da, -2.6 * dt, 2.6 * dt);
    let sp = 0; if (this.st === 'go' && !this.stag && !this.atk && alive) { const run = g.round > 3 && this.seed < Math.min(.6, .1 * g.round - .2); this.run = lerp(this.run, run ? 1 : 0, ek(2, dt)); sp = d > 1.15 ? lerp(this.spd, 4.3, this.run) : 0; if (g.onIce(this.p)) sp *= .75; const dir = [Math.sin(this.yaw + this.stuck), 0, Math.cos(this.yaw + this.stuck)]; this.v[0] = lerp(this.v[0], dir[0] * sp, k); this.v[2] = lerp(this.v[2], dir[2] * sp, k); if (d < 1.55 && Math.abs(pl.p[1] - this.p[1]) < 1.4 && this.cool < 0 && !lure) { this.atk = 1e-3; g.snd('snarl', this.head(), 1); } } else { this.v[0] *= 1 - k * .5; this.v[2] *= 1 - k * .5; }
    if (this.atk) { this.atk += dt; if (this.atk > .42 && !this.hitDone) { this.hitDone = true; if (d < 1.95 && Math.abs(pl.p[1] - this.p[1]) < 1.6) g.damage(13 + g.round, this.p); } if (this.atk > .95) { this.atk = 0; this.hitDone = false; this.cool = .55; } }
    this.v[1] -= 18 * dt; for (const o of g.inf) if (o !== this && o.on && !o.dead && !o.stalk) { const s = sub(this.p, o.p), l = Math.hypot(s[0], s[2]); if (l < .75 && l > .01) { this.p[0] += s[0] / l * (.75 - l) * .3; this.p[2] += s[2] / l * (.75 - l) * .3; } }
    const px = this.p[0], pz = this.p[2]; this.p = add(this.p, this.v, dt); const c = [this.p[0], this.p[1] + .42, this.p[2]], h = []; W.push(c, .4, h); this.p = [c[0], c[1] - .42, c[2]]; for (const [n] of h) if (n[1] > .5) this.v[1] = 0; if (this.p[1] < -20) return this.free();
    const mv = Math.hypot(this.p[0] - px, this.p[2] - pz) / Math.max(dt, .001); if (sp > .5 && mv < sp * .35) { if (!this.stuck) this.stuck = rnd() < .5 ? 1.2 : -1.2; this.sT = 1; } else if ((this.sT = (this.sT || 0) - dt) < 0) this.stuck = 0;
    this.ph += dt * lerp(3.1, 8.2, this.run) * clamp(mv / Math.max(this.spd, .1), 0, 1.4) * (1 - .25 * this.run); this.poseWalk(clamp(mv / 1.4, 0, 1), k); this.q = Q.ax(AX.y, this.yaw); this.fin(dt);
  }
  floor(p) { const h = this.g.world.ray([p[0], p[1] + 1, p[2]], [0, -1, 0], 40); return h ? p[1] + 1 - h.t : -30; }
  /* a dead weight dragged by its own hips: stiff knee, dropped shoulder, lolling head */
  poseWalk(m, k) {
    const R = this.rig, a = this.ph, s = Math.sin(a), c = Math.cos(a), z = this.seed, limp = .55 + .45 * z, r = this.run, up = this.st === 'rise' ? 1 - smooth(.2, 1.5, this.t) : 0, at = this.atk ? Math.sin(clamp(this.atk / .95) * Math.PI) : 0, wind = this.atk ? smooth(0, .3, this.atk) * (1 - smooth(.3, .48, this.atk)) : 0, hit = this.stag * 1.4, e = (n, x, y, w) => R.ease(n, Q.e(x, y, w), k), am = lerp(.42, .85, r) * m, L = (f, sd) => { const S = sd > 0 ? s : -s, C = sd > 0 ? c : -c, q = sd > 0 ? 1 : limp; e('thigh' + f, -S * am * q - .10 - .5 * r * Math.max(0, C) * m - 1.35 * up, 0, sd * .04); e('shin' + f, (.14 + Math.max(0, C) * lerp(.75, 1.5, r) * m * q) + 2.2 * up, 0, 0); e('foot' + f, -.12 - Math.max(0, -S) * .25 * m - .7 * up, 0, 0); };
    L('L', 1); L('R', -1); e('hips', .10 + .16 * r + .35 * up, .14 * s * m, .07 * s * m + (z - .5) * .1); e('spine', .16 + .1 * r + .45 * up - hit * .5, -.16 * s * m, -.06 * s * m); e('chest', .14 + .35 * at - .3 * wind + .3 * up - hit * .4, -.12 * s * m + (z - .5) * .3, (z - .5) * .2); e('neck', .12 - .1 * r - hit * .5, 0, (z - .5) * .5); e('head', -.18 - .25 * r - .2 * up + .1 * Math.sin(this.t * 2.3), .1 * Math.sin(this.t * 1.1), (z - .5) * .45 + .05 * Math.sin(this.t * 9) * hit); e('jaw', .12 + .10 * Math.sin(this.t * 1.7 + z * 9) + .45 * at + .3 * hit, 0, 0);
    const re = .55 + .5 * z, A = (f, sd, o) => { e('uarm' + f, -(re * .8 + .3 * r) + sd * s * .22 * m - 1.0 * wind * o - .6 * at * o, 0, -sd * (.52 - .15 * wind)); e('larm' + f, -.35 - .55 * z * o - .5 * wind + .5 * at, sd * -.2, 0); e('hand' + f, .5 - .7 * at, 0, sd * .1); e('fing' + f, .35 - .3 * at, 0, 0); e('tip' + f, .5, 0, 0); }; A('L', 1, 1); A('R', -1, z > .5 ? 1 : .45); R.off = [0, -.035 * Math.abs(s) * m - .045 - .55 * up - .03 * r, 0];
  }
  poseDead(k) { const R = this.rig, e = (n, x, y, z) => R.ease(n, Q.e(x, y, z), k), f = this.fall; e('hips', f * 1.5, 0, .1); e('spine', -.1 * f, .1, 0); e('chest', -.05, .2, .1); e('neck', .2, .5, .1); e('head', .1, .4, .2); e('thighL', .1, 0, .25); e('thighR', -.35, 0, -.2); e('shinL', .2, 0, 0); e('shinR', .7, 0, 0); e('uarmL', -.4, 0, .6); e('uarmR', .3, 0, -.4); e('larmL', -.2, 0, 0); e('larmR', -.5, 0, 0); R.off = [0, lerp(R.off[1], -.84, k), 0]; }
  stalkStep(dt, tg) {
    const g = this.g, W = g.world, pl = g.pl, c = add(this.p, this.n, .0), dP = dist(this.p, pl.eye), k = ek(12, dt); let mv = 0; this.moan -= dt; if (this.moan < 0) { this.moan = rnd(3, 8); if (dP < 26) g.snd('click', this.p, 1); }
    if (this.st === 'air') { this.v[1] -= 15 * dt; this.p = add(this.p, this.v, dt); const h = []; W.push(this.p, .3, h); if (!this.hitDone && dP < 1.5 && !pl.dead) { this.hitDone = true; g.damage(17 + g.round, this.p); g.snapWire('claws'); } if (h.length && this.t > .15) { this.st = 'crawl'; this.t = 0; this.cool = rnd(1.4, 2.4); this.hitDone = false; this.n = h[0][0]; } if (this.p[1] < -20) return this.free(); this.f = norm([this.v[0], this.v[1] * .4, this.v[2]]); }
    else {
      const s = W.near(this.p, 1.6); if (!s) { this.st = 'air'; this.t = 0; this.v = mul(this.n, 1); } else {
        this.n = norm(mix3(this.n, s.n, ek(14, dt))); const hidden = this.st === 'cling'; if (hidden && (dP < 13 || this.t > 7)) { this.st = 'crawl'; this.t = 0; g.snd('snarl', this.p, 1.3); }
        if (!hidden && !this.stag && !pl.dead) { let d = sub(tg, this.p); d = add(d, this.n, -dot(d, this.n)); if (len(d) < .4) d = add(d, [0, 1, 0], .5); d = norm(d); this.f = norm(mix3(this.f, d, ek(6, dt))); mv = this.spd * (dP < 5 ? .5 : 1) * (.7 + .5 * Math.max(0, Math.sin(this.t * 3 + this.seed * 9))); this.p = add(this.p, this.f, mv * dt);
          if (this.cool < 0 && dP < 7.5 && dP > 1 && W.clear(add(this.p, this.n, .35), pl.eye)) { const a = sub(add(pl.eye, pl.v, .3), this.p), tt = clamp(len(a) / 11, .25, .8); this.v = [a[0] / tt, a[1] / tt + 7.5 * tt, a[2] / tt]; this.st = 'air'; this.t = 0; this.hitDone = false; g.snd('snarl', this.p, 1.5); } }
        const w = W.near(this.p, 1.6) || s; this.p = add(w.p, w.n, .26);
        if (pl.wire && pl.wire.on) { const a = pl.eye, b = pl.wire.p, ab = sub(b, a), u = clamp(dot(sub(this.p, a), ab) / dot(ab, ab)); if (dist(add(a, ab, u), this.p) < 1.5 && u > .1) g.snapWire('claws'); }
      }
    }
    const Z = mul(this.n, -1); let Y = add(this.f, this.n, -dot(this.f, this.n)); if (len(Y) < .05) Y = Math.abs(this.n[1]) > .9 ? [0, 0, 1] : [0, 1, 0]; Y = norm(Y); this.f = Y; const X = cross(Y, Z), q = Q.basis(X, Y, Z); this.q = Q.slerp(this.q, q, ek(10, dt)); this.ph += dt * mv * 3.4; this.poseCrawl(mv > .3 ? 1 : 0, k); this.fin(dt);
  }
  poseCrawl(m, k) {
    const R = this.rig, a = this.ph, s = Math.sin(a), c = Math.cos(a), air = this.st === 'air', e = (n, x, y, z) => R.ease(n, Q.e(x, y, z), k), tw = Math.random() < .03 ? rnd(-.5, .5) : 0; e('hips', .1, 0, .16 * s * m); e('spine', -.15, 0, -.18 * s * m); e('chest', -.2, 0, -.2 * s * m); e('neck', -.6, 0, tw); e('head', -.75, .15 * Math.sin(this.t * 2), tw + .3 * Math.sin(this.t * .7 + this.seed * 9)); e('jaw', .35 + .25 * Math.sin(this.t * 11) * (air ? 1 : .3), 0, 0);
    const A = (f, d) => { const S = d * s, C = d * c; e('uarm' + f, -.55 - .3 * Math.max(0, C) * m, 0, d * (1.15 + .55 * S * m + (air ? .5 : 0))); e('larm' + f, -.75 - .35 * S * m, d * -.4, 0); e('hand' + f, -.7, 0, 0); e('fing' + f, .2, 0, 0); e('tip' + f, .9, 0, 0); e('thigh' + f, -.75 - .25 * Math.max(0, -C) * m, 0, d * (.95 - .5 * S * m)); e('shin' + f, 1.55 + .4 * S * m, 0, 0); e('foot' + f, .4, 0, 0); }; A('L', 1); A('R', -1); R.off = [0, -1.05, 0];
  }
  fin(dt) { this.rig.solve(); const [x, y, z, w] = this.q, S = this.sc; BABYLON.Matrix.FromValuesToRef((1 - 2 * (y * y + z * z)) * S, 2 * (x * y + w * z) * S, 2 * (x * z - w * y) * S, 0, 2 * (x * y - w * z) * S, (1 - 2 * (x * x + z * z)) * S, 2 * (y * z + w * x) * S, 0, 2 * (x * z + w * y) * S, 2 * (y * z - w * x) * S, (1 - 2 * (x * x + y * y)) * S, 0, ...this.p, 1, this.M); this.meshes.forEach(m => m.freezeWorldMatrix(this.M)); this.lit.step(this.chest(), dt); }
}
