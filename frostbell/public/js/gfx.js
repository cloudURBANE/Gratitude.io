/* Renderer: loading, materials, lights, shadow map, post chain, particles. Babylon.js supplies the engine and scene. */
"use strict";
const V3 = BABYLON.Vector3, clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t, rnd = (a = 1, b) => b === undefined ? Math.random() * a : a + Math.random() * (b - a);
const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const MOON = (() => { const l = Math.hypot(.52, .69, .50); return [-.52 / l, .69 / l, .50 / l]; })();
const FLOODS = [[17.5, 9.4, 14.5, -4, 0, -6], [-18.5, 9.4, 13.5, 2, 0, -8]];
const LM_MAX = 6;

class Gfx {
  constructor(canvas, q) {
    this.q = q;
    this.engine = new BABYLON.Engine(canvas, false, { preserveDrawingBuffer: false, stencil: false, powerPreference: 'high-performance', audioEngine: false, adaptToDeviceRatio: false }, false);
    if (this.engine.webGLVersion < 2) throw new Error('This game needs WebGL 2.');
    const s = this.scene = new BABYLON.Scene(this.engine);
    s.useRightHandedSystem = true; s.autoClear = false; s.skipPointerMovePicking = true; s.skipPointerDownPicking = s.skipPointerUpPicking = true; s.lightsEnabled = s.particlesEnabled = s.collisionsEnabled = s.physicsEnabled = false;
    const c = this.cam = new BABYLON.FreeCamera('cam', new V3(0, 1.7, 0), s); c.minZ = .04; c.maxZ = 900; c.fov = 1.15; c.rotationQuaternion = new BABYLON.Quaternion(); c.fovMode = BABYLON.Camera.FOVMODE_VERTICAL_FIXED;
    this.time = 0; this.camP = [0, 1.7, 0]; this.pl = new Float32Array(12); this.pc = new Float32Array(9); this.pl.fill(1); this.glaze = new Float32Array(24); this.moonE = [.62 * 1.25, .77 * 1.25, 1.25]; this.flOn = 1; this.expo = 1.72;
    this.flP = new Float32Array(FLOODS.flatMap(f => f.slice(0, 3))); this.flD = new Float32Array(FLOODS.flatMap(f => { const d = [f[3] - f[0], f[4] - f[1] + .3, f[5] - f[2]], l = Math.hypot(...d); return d.map(x => x / l); }));
    const fe = 26000 / (4 * Math.PI); this.flE = [fe, fe * .86, fe * .68]; this.moonM = new BABYLON.Matrix(); this.wind = [0, 0, 0, .3]; this.fog = [.062, .086, .128, 1 / 620];
    this.fx = { cold: 0, hurt: 0, dim: 1, blur: 0 }; this.casters = []; this.tex = {}; this.res = 1; this.frameMs = 16;
    this.scaleBase = 1; this.resize();
    addEventListener('resize', () => this.resize());
  }
  resize() { const d = Math.min(devicePixelRatio || 1, this.q.dpr); this.scaleBase = d; this.engine.setHardwareScalingLevel(1 / (d * this.res)); this.engine.resize(); }
  /* keep the frame rate up by trading resolution, never detail */
  adapt(ms) {
    this.frameMs = lerp(this.frameMs, ms, .05); this._t = (this._t || 0) + ms; if (this._t < 1200 || document.hidden) return; this._t = 0; let r = this.res;
    if (this.frameMs > 21 && r > this.q.minRes) r = Math.max(this.q.minRes, r * (this.frameMs > 34 ? .8 : .9)); else if (this.frameMs < 14.5 && r < 1) r = Math.min(1, r * 1.07);
    if (Math.abs(r - this.res) > .02) { this.res = r; this.resize(); }
  }

  /* ---- loading ---- */
  async load(list, onp) {
    let done = 0, total = 0; const out = {}; list.forEach(f => total += FILES[f] || 0); const queue = list.slice();
    const one = async f => {
      let r; for (let k = 0; ; k++) { try { r = await fetch(f); if (r.ok) break; throw new Error(r.status + ' ' + f); } catch (e) { if (k > 2) throw e; await new Promise(z => setTimeout(z, 500 * (k + 1))); } }
      let b; if (r.body && r.body.getReader) { const rd = r.body.getReader(), ch = []; for (; ;) { const { done: d, value: v } = await rd.read(); if (d) break; ch.push(v); done += v.length; onp(done, total); } b = new Blob(ch); } else { b = await r.blob(); done += b.size; onp(done, total); }
      out[f] = /\.jpg$/.test(f) ? URL.createObjectURL(new Blob([b], { type: 'image/jpeg' })) : /\.json$/.test(f) ? JSON.parse(await b.text()) : await b.arrayBuffer();
    };
    await Promise.all(Array.from({ length: 6 }, async () => { while (queue.length) await one(queue.shift()); })); return out;
  }
  texture(url, srgb, o = {}) {
    return new Promise((ok, no) => { const t = new BABYLON.Texture(url, this.scene, { noMipmap: !!o.nomip, invertY: true, samplingMode: o.nomip ? 2 : 3, useSRGBBuffer: !!srgb, onLoad: () => { URL.revokeObjectURL(url); ok(t); }, onError: (m, e) => no(new Error('texture ' + m)) }); t.anisotropicFilteringLevel = o.nomip ? 1 : this.q.aniso; if (o.clamp) t.wrapU = t.wrapV = 0; });
  }
  noiseTex() {
    const n = 256, d = new Uint8Array(n * n * 4), g = new Float32Array(n * n); let a = .5;
    for (let f = 4; f <= 64; f *= 2, a *= .55) { const v = Float32Array.from({ length: f * f }, () => Math.random()); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = x / n * f, w = y / n * f, i = u | 0, j = w | 0, s = smooth(0, 1, u - i), t = smooth(0, 1, w - j), q = (p, r) => v[(r % f) * f + p % f]; g[y * n + x] += a * lerp(lerp(q(i, j), q(i + 1, j), s), lerp(q(i, j + 1), q(i + 1, j + 1), s), t); } }
    let lo = 9, hi = -9; g.forEach(v => { lo = Math.min(lo, v); hi = Math.max(hi, v); }); for (let i = 0; i < n * n; i++) d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = (g[i] - lo) / (hi - lo) * 255, d[i * 4 + 3] = 255;
    return BABYLON.RawTexture.CreateRGBATexture(d, n, n, this.scene, true, false, 3);
  }
  envCube(buf, sizes) {
    const F = BABYLON.Constants.TEXTUREFORMAT_RGBA, H = BABYLON.Constants.TEXTURETYPE_HALF_FLOAT, t = new BABYLON.RawCubeTexture(this.scene, null, sizes[0], F, H, true, false, 3), gl = this.engine._gl; let o = 0;
    sizes.forEach((n, l) => { const f = []; for (let i = 0; i < 6; i++) { f.push(new Uint16Array(buf, o, n * n * 4)); o += n * n * 8; } if (!l) this.engine.updateRawCubeTexture(t._texture, f, F, H, false); else { this.engine._bindTextureDirectly(gl.TEXTURE_CUBE_MAP, t._texture, true); this.engine._unpackFlipY(false); f.forEach((d, i) => gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X + i, l, gl.RGBA16F, n, n, 0, gl.RGBA, gl.HALF_FLOAT, d)); this.engine._bindTextureDirectly(gl.TEXTURE_CUBE_MAP, null); } }); return t;
  }
  /* FBM: quantised mesh container written by tools/fbm.py */
  fbm(buf) {
    const hl = new Uint32Array(buf, 4, 1)[0], h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl))), T = { '<u2': Uint16Array, '<i2': Int16Array, '<u4': Uint32Array, '|i1': Int8Array, '|u1': Uint8Array }, m = { h, n: h.n, bones: h.bones }; const A = {};
    for (const [k, t, o, c] of h.buf) A[k] = new T[t](buf, 8 + hl + o, c);
    const n = h.n, P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2); for (let i = 0; i < n * 3; i++) { const a = i % 3; P[i] = h.lo[a] + (h.hi[a] - h.lo[a]) * A.pos[i] / 65535; N[i] = A.nor[i] / 127; } for (let i = 0; i < n * 2; i++) U[i] = A.uv[i] / 32767 * h.us;
    Object.assign(m, { P, N, U, idx: A.idx, j: A.j, w: A.w }); if (A.uv2) { m.U2 = new Float32Array(n * 2); for (let i = 0; i < n * 2; i++) m.U2[i] = A.uv2[i] / 65535; } if (A.col) { m.S = new Float32Array(n); for (let i = 0; i < n; i++) m.S[i] = A.col[i] / 255; } return m;
  }
  /* one Babylon mesh per material, all sharing vertex buffers */
  build(m, mats, only) {
    const E = this.engine, VB = BABYLON.VertexBuffer; if (!m.vb) { m.vb = [new VB(E, m.P, 'position', false, false, 3), new VB(E, m.N, 'normal', false, false, 3), new VB(E, m.U, 'uv', false, false, 2)]; if (m.U2) m.vb.push(new VB(E, m.U2, 'uv2', false, false, 2)); if (m.S) m.vb.push(new VB(E, m.S, 'snow', false, false, 1)); if (m.j) { const B = BABYLON.VertexBuffer; m.vb.push(new B(E, Float32Array.from(m.j), 'matricesIndices', false, false, 4), new B(E, Float32Array.from(m.w, x => x / 255), 'matricesWeights', false, false, 4)); } m.geo = {}; }
    const out = {}; for (const [k, s, c] of m.h.sub) { if (only && !only.includes(k)) continue; if (!mats[k]) { console.warn('no material', k); continue; }
      let g = m.geo[k]; const me = new BABYLON.Mesh(k, this.scene); if (!g) { g = m.geo[k] = new BABYLON.Geometry(k + Math.random(), this.scene); m.vb.forEach(b => g.setVerticesBuffer(b, m.n)); g.setIndices(m.idx.slice(s, s + c), m.n); }
      g.applyToMesh(me); me.material = mats[k]; me.isPickable = false; me.alwaysSelectAsActiveMesh = true; me.doNotSyncBoundingInfo = true; me.freezeWorldMatrix(); out[k] = me; }
    return out;
  }

  /* ---- materials ---- */
  shader(name, sh, o) {
    const m = new BABYLON.ShaderMaterial(name, this.scene, { vertex: sh, fragment: o.frag || sh }, { attributes: o.attr, uniforms: o.uni, samplers: o.sam || [], defines: o.def || [], needAlphaBlending: !!o.blend });
    m.backFaceCulling = o.cull !== false; m.sideOrientation = BABYLON.Constants.MATERIAL_CounterClockWiseSideOrientation; if (o.blend) { m.alphaMode = o.blend; m.disableDepthWrite = !o.zw; } for (const k in o.tex || {}) m.setTexture(k, o.tex[k]); m.onBindObservable.add(me => { const e = m.getEffect(); if (e) o.bind(e, me); }); m.checkReadyOnEveryCall = false; return m;
  }
  common(e) {
    e.setFloat3('cam', ...this.camP); e.setFloat('time', this.time); e.setFloat3('moonD', ...MOON); e.setFloat3('moonE', ...this.moonE); e.setMatrix('moonM', this.moonM); e.setFloatArray3('flP', this.flP); e.setFloatArray3('flD', this.flD); e.setFloat3('flE', ...this.flE); e.setFloat('flOn', this.flOn); e.setFloatArray4('pl', this.pl); e.setFloatArray3('pc', this.pc); e.setFloatArray3('skyA', this.skyA); e.setFloat4('fogc', ...this.fog);
  }
  /* o: d,n,r textures; tint, metal, rough, ao, bump, emis; arch, skin(bones), wing, vm, blade, snowmix */
  uber(name, o) {
    const def = ['#define SHSIZE ' + this.q.shadow + '.', '#define LMK ' + LM_MAX + '.'], at = ['position', 'normal', 'uv'], tex = { env: this.env }; if (this.q.hq) def.push('#define HQ'); const D = x => def.push('#define ' + x);
    if (o.d) { D('TEXD'); tex.tD = o.d; } if (o.n) { D('TEXN'); tex.tN = o.n; } if (o.r) { D('TEXR'); tex.tR = o.r; } if (o.arch) { D('ARCH'); at.push('uv2', 'snow'); tex.tL = this.tex.lm; tex.tM = this.tex.mask; if (o.snow) { D('SNOWMIX'); tex.sD = o.snow.d; tex.sN = o.snow.n; tex.sR = o.snow.r; } } if (o.skin) { D('SKIN'); D('BONES ' + o.skin); at.push('matricesIndices', 'matricesWeights'); } if (o.wing) D('THIN'); if (o.vm) D('VM'); if (o.blade) { D('BLADE'); tex.tE = o.blade; } if (o.clear) D('CLEAR'); if (o.glass) D('GLASS');
    const cB = [...(o.tint || [1, 1, 1]), o.metal || 0], cR = [o.rough ?? 1, o.ao ?? 1, o.bump ?? 1], em = [...(o.emis || [0, 0, 0]), o.alpha ?? 1], zero = new Float32Array(24);
    return this.shader(name, 'uber', { attr: at, def, tex, cull: !(o.wing || o.two), blend: o.clear ? BABYLON.Constants.ALPHA_COMBINE : 0, zw: true, sam: [...Object.keys(tex), 'shM'],
      uni: ['world', 'viewProjection', 'cam', 'time', 'moonD', 'moonE', 'moonM', 'flP', 'flD', 'flE', 'flOn', 'pl', 'pc', 'skyA', 'fogc', 'cB', 'cR', 'emis', 'gz', 'amb', 'vis', 'wd', 'fxp', 'heat', 'B'],
      bind: (e, me) => { this.common(e); e.setDepthStencilTexture('shM', this.shadow); e.setFloat4('cB', ...cB); e.setFloat3('cR', ...cR); e.setFloat4('emis', ...em); if (o.arch) e.setFloatArray4('gz', this.glaze); else { const u = me.ud || this.dud; e.setFloatArray3('amb', u.amb); e.setFloat3('vis', ...u.vis); if (o.skin) { e.setFloatArray4('B', u.B); e.setFloatArray4('wd', u.wd || zero); e.setFloat4('fxp', ...(u.fx || [0, 0, 0, 0])); } if (o.blade) e.setFloat('heat', this.heat || 0); } } });
  }
  setupShadow() {
    const n = this.q.shadow, R = this.shadow = new BABYLON.RenderTargetTexture('shadow', n, this.scene, { generateMipMaps: false, type: 0, samplingMode: 1, generateDepthBuffer: false }); R.createDepthStencilTexture(BABYLON.Constants.LEQUAL, true, false, 1, BABYLON.Constants.TEXTUREFORMAT_DEPTH32_FLOAT); R.renderList = []; R.renderParticles = false; R.ignoreCameraViewport = true; R.activeCamera = this.cam; R.noPrePassRenderer = true; R.onClearObservable.add(e => e.clear(new BABYLON.Color4(1, 1, 1, 1), true, true)); this.scene.customRenderTargets.push(R); this.dm = {};
    this.depthMat = bones => this.dm[bones] = this.dm[bones] || this.shader('depth' + bones, 'depth', { attr: bones ? ['position', 'matricesIndices', 'matricesWeights'] : ['position'], def: bones ? ['#define SKIN', '#define BONES ' + bones] : [], uni: ['world', 'lvp', 'B'], cull: false, bind: (e, me) => { e.setMatrix('lvp', this.moonM); if (bones) e.setFloatArray4('B', me.ud.B); } });
  }
  cast(meshes, bones) { for (const m of meshes) { this.shadow.renderList.push(m); this.shadow.setMaterialForRendering(m, this.depthMat(bones)); } }
  uncast(meshes) { this.shadow.renderList = this.shadow.renderList.filter(m => !meshes.includes(m)); }
  aimShadow(c) {
    const s = 34, tx = 2 * s / this.q.shadow, r = new V3(-MOON[2], 0, MOON[0]).normalize(), f = new V3(...MOON), u = V3.Cross(f, r); const p = new V3(...c), a = Math.round(V3.Dot(p, r) / tx) * tx, b = Math.round(V3.Dot(p, u) / tx) * tx, d = V3.Dot(p, f), z = 95; /* texel-snapped ortho box */
    BABYLON.Matrix.FromValuesToRef(r.x / s, u.x / s, -f.x / z, 0, r.y / s, u.y / s, -f.y / z, 0, r.z / s, u.z / s, -f.z / z, 0, -a / s, -b / s, d / z, 1, this.moonM);
  }
  setupPost() {
    const S = this.scene, C = this.cam, E = this.engine, H = BABYLON.Constants.TEXTURETYPE_HALF_FLOAT, mk = (n, r, uni, sam, type) => { const p = new BABYLON.PostProcess(n, n === 'fin' ? 'final' : 'down', uni, sam, r, C, 2, E, false, null, type); p.clearColor = new BABYLON.Color4(0, 0, 0, 1); return p; }; const d = [];
    for (let i = 0; i < 6; i++) { const p = mk('d' + i, 1 / (1 << i), ['px', 'first'], [], H); p.adaptScaleToCurrentViewport = false; if (!i) p.samples = this.q.msaa; p.onApply = e => { e.setFloat2('px', 1 / p.width, 1 / p.height); e.setFloat('first', i ? 0 : 1); }; d.push(p); if (i === 4) { /* fall through: last level feeds the final pass */ } }
    const f = this.fin = mk('fin', 1 / 64, ['px', 'expo', 'time', 'cold', 'hurt', 'dim', 'blur', 'asp'], ['s0', 'b1', 'b2', 'b3', 'b4', 'b5'], H); f.onApply = e => { e.setTextureFromPostProcess('s0', d[0]); for (let i = 1; i < 6; i++) e.setTextureFromPostProcess('b' + i, d[i]); e.setFloat2('px', 1 / d[0].width, 1 / d[0].height); e.setFloat('expo', this.expo); e.setFloat('time', this.time % 100); e.setFloat('asp', d[0].width / d[0].height); for (const k in this.fx) e.setFloat(k, this.fx[k]); };
    if (this.q.fxaa) { this.aa = new BABYLON.FxaaPostProcess('fxaa', 1, C, 2, E, false, 0); }
  }

  /* ---- scenery that is not the building ---- */
  setupAir() {
    const S = this.scene, C = BABYLON.Constants, sph = BABYLON.MeshBuilder.CreateSphere('sky', { diameter: 2, segments: 24 }, S); sph.alwaysSelectAsActiveMesh = true; sph.freezeWorldMatrix(); sph.renderingGroupId = 0; sph.material = this.shader('sky', 'sky', { attr: ['position'], uni: ['viewProjection', 'cam', 'haze'], sam: ['tS'], tex: { tS: this.tex.sky }, cull: false, bind: e => { e.setFloat3('cam', ...this.camP); e.setFloat('haze', .16); } }); sph.material.disableDepthWrite = true; this.sky = sph; this.noise = this.noiseTex();
    const n = this.q.flakes, P = new Float32Array(n * 12), R = new Float32Array(n * 16), I = new Uint32Array(n * 6), c = [-1, -1, 1, -1, 1, 1, -1, 1]; for (let i = 0; i < n; i++) { const r = [Math.random(), Math.random(), Math.random(), Math.random()]; for (let k = 0; k < 4; k++) { P[i * 12 + k * 3] = c[k * 2]; P[i * 12 + k * 3 + 1] = c[k * 2 + 1]; R.set(r, i * 16 + k * 4); } I.set([0, 1, 2, 0, 2, 3].map(x => x + i * 4), i * 6); }
    const fm = new BABYLON.Mesh('snow', S); const VB = BABYLON.VertexBuffer; fm.setVerticesBuffer(new VB(this.engine, P, 'position', false, false, 3)); fm.setVerticesBuffer(new VB(this.engine, R, 'rnd', false, false, 4)); fm.setIndices(I, n * 4); fm.alwaysSelectAsActiveMesh = true; fm.freezeWorldMatrix();
    fm.material = this.shader('flake', 'flake', { attr: ['position', 'rnd'], uni: ['viewProjection', 'view', 'cam', 'time', 'wind', 'moonD', 'moonE', 'flP', 'flD', 'flE', 'flOn', 'pl', 'pc', 'skyA', 'fogc'], blend: C.ALPHA_PREMULTIPLIED, cull: false, bind: e => { this.common(e); e.setFloat4('wind', ...this.wind); } }); this.snow = fm;
    for (let i = 0; i < 2; i++) { const L = 16, r = 9.5, m = BABYLON.MeshBuilder.CreateCylinder('beam', { height: L, diameterTop: .7, diameterBottom: r * 2, tessellation: 48, cap: 0 }, S), a = new V3(this.flP[i * 3], this.flP[i * 3 + 1], this.flP[i * 3 + 2]), d = new V3(this.flD[i * 3], this.flD[i * 3 + 1], this.flD[i * 3 + 2]), q = new BABYLON.Quaternion(); BABYLON.Quaternion.FromUnitVectorsToRef(new V3(0, -1, 0), d, q); m.rotationQuaternion = q; m.position = a.add(d.scale(L / 2)); m.computeWorldMatrix(true); m.freezeWorldMatrix(); m.alwaysSelectAsActiveMesh = true;
      const src = [a.x, a.y, a.z]; m.material = this.shader('beam' + i, 'beam', { attr: ['position', 'normal', 'uv'], uni: ['world', 'viewProjection', 'cam', 'time', 'flOn', 'src'], sam: ['tP'], tex: { tP: this.noise }, blend: C.ALPHA_ONEONE, cull: false, bind: e => { e.setFloat3('cam', ...this.camP); e.setFloat('time', this.time); e.setFloat('flOn', this.flOn); e.setFloat3('src', ...src); } }); }
    const rm = this.ringM = BABYLON.MeshBuilder.CreateGround('ring', { width: 90, height: 90 }, S); rm.position.y = .35; rm.computeWorldMatrix(true); rm.freezeWorldMatrix(); this.ring = [0, 0, 0, 0]; rm.material = this.shader('ring', 'ring', { attr: ['position', 'normal', 'uv'], uni: ['world', 'viewProjection', 'ring'], sam: ['tP'], tex: { tP: this.noise }, blend: C.ALPHA_PREMULTIPLIED, cull: false, bind: e => e.setFloat4('ring', ...this.ring) }); rm.setEnabled(false);
    this.puffs = new Puffs(this, this.q.puffs);
  }
  light(i, p, c, r) { this.pl.set([p[0], p[1], p[2], r], i * 4); this.pc.set(c, i * 3); }
}

/* CPU-stepped soft particles in a single draw call. alpha<0 means additive; size<0 means a clean round spark. */
class Puffs {
  constructor(g, n) {
    this.g = g; this.n = n; this.i = 0; this.a = []; for (let i = 0; i < n; i++) this.a.push({ l: 0 }); const VB = BABYLON.VertexBuffer, E = g.engine, I = new Uint32Array(n * 6); for (let i = 0; i < n; i++) I.set([0, 1, 2, 0, 2, 3].map(x => x + i * 4), i * 6);
    this.P = new Float32Array(n * 12); this.C = new Float32Array(n * 16); this.R = new Float32Array(n * 16); this.b = [new VB(E, this.P, 'position', true, false, 3), new VB(E, this.C, 'pcol', true, false, 4), new VB(E, this.R, 'ppar', true, false, 4)]; const m = this.m = new BABYLON.Mesh('puffs', g.scene); this.b.forEach(b => m.setVerticesBuffer(b)); m.setIndices(I, n * 4); m.alwaysSelectAsActiveMesh = true; m.freezeWorldMatrix(); m.alphaIndex = 1000;
    m.material = g.shader('puff', 'puff', { attr: ['position', 'pcol', 'ppar'], uni: ['viewProjection', 'view'], sam: ['tP'], tex: { tP: g.noise }, blend: BABYLON.Constants.ALPHA_PREMULTIPLIED, cull: false, bind: () => { } });
  }
  add(p, v, o) { const q = this.a[this.i]; this.i = (this.i + 1) % this.n; q.x = p[0]; q.y = p[1]; q.z = p[2]; q.vx = v[0]; q.vy = v[1]; q.vz = v[2]; q.l = q.L = o.life; q.s = o.s; q.g = o.grow || 0; q.c = o.c; q.o = o.a ?? 1; q.dr = o.drag || 0; q.gr = o.grav || 0; q.r = Math.random() * 6.28; q.w = rnd(-.6, .6); q.k = o.spark ? -1 : 1; q.fl = o.floor; }
  step(dt) {
    let k = 0; const { P, C, R } = this, live = []; for (const q of this.a) if (q.l > 0) { q.l -= dt; if (q.l <= 0) continue; const d = Math.exp(-q.dr * dt); q.vx *= d; q.vy = q.vy * d - q.gr * dt; q.vz *= d; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (q.y < .04 && q.fl) { q.y = .04; q.vy *= -.3; q.vx *= .5; q.vz *= .5; } q.s += q.g * dt; q.r += q.w * dt; const c = this.g.camP; q.d = (q.x - c[0]) ** 2 + (q.y - c[1]) ** 2 + (q.z - c[2]) ** 2; live.push(q); }
    live.sort((a, b) => b.d - a.d); for (const q of live) { const t = q.l / q.L, near = q.k > 0 ? smooth(.3, 2.2, Math.sqrt(q.d)) : 1, a = Math.min(1, (1 - t) * 9) * Math.min(1, t * 1.7) * near; for (let j = 0; j < 4; j++) { const o = k * 4 + j; P[o * 3] = q.x; P[o * 3 + 1] = q.y; P[o * 3 + 2] = q.z; C[o * 4] = q.c[0]; C[o * 4 + 1] = q.c[1]; C[o * 4 + 2] = q.c[2]; C[o * 4 + 3] = q.o * a; R[o * 4] = j === 1 || j === 2 ? 1 : -1; R[o * 4 + 1] = j > 1 ? 1 : -1; R[o * 4 + 2] = q.s * q.k; R[o * 4 + 3] = q.r; } k++; }
    if (k) { this.b[0].update(P); this.b[1].update(C); this.b[2].update(R); } this.m.setEnabled(k > 0); if (k) this.m.subMeshes[0].indexCount = k * 6;
  }
}
