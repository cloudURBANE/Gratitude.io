"""Rime-walkers: CC0 MakeHuman anatomy, starved and aged, in 1971 clothes, frozen. infected.py <datadir> <out> <variant>"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, '/tmp/claude-0/s/482978494560/scratchpad/src'); import bpy, bmesh, math, random, numpy as np, fbm; from pack import load; from mathutils import Vector, noise; from PIL import Image
A, OUT, VR = sys.argv[1] + '/', sys.argv[2], sys.argv[3]; F = 'f4'; r = random.Random(VR)
CF = dict(worker=dict(fit='male_worksuit01', shoe='shoes03', skin='skin_old_caucasian_male_bare', tone=(.42, .47, .55), sat=.25), warden=dict(fit='male_elegantsuit01', shoe='shoes02', skin='skin_middleage_caucasian_male_bare', tone=(.62, .64, .72), sat=.35))[VR]
m, a = load(A + 'base.pack'); P = a['positions'].reshape(-1, 3).astype(F).copy()
def tgt(n, w):
    h, t = load(f'{A}web/targets/{n}.pack')
    for k, (o, c, s) in h['targets'].items():
        i = np.cumsum(t['idx'][o:o+c].astype('i8')); d = np.stack([(t[x+'lo'][o:o+c].astype('i4') | t[x+'hi'][o:o+c].astype('i4') << 8).astype('<u2').view('<i2') for x in 'xyz'], 1).astype('i4').cumsum(0).astype(F) * s; P[i] += d * w
tgt('macrodetails_caucasian-male-old', 1.); tgt('macrodetails_universal-male-old-minmuscle-minweight', .72); tgt('macrodetails_universal-male-old-averagemuscle-averageweight', .28)
for s in 'lr': tgt(f'cheek_{s}-cheek-volume-decr', 1.); tgt(f'cheek_{s}-cheek-bones-incr', .8); tgt(f'cheek_{s}-cheek-inner-decr', .8)
tgt('head_head-age-incr', .6)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; S = .1; y0 = P[:, 1].min()
cv = lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1] - y0], 1) * S
W = {}; wo, wb, wv = a['wOff'], a['wBone'], a['wVal']; BM = [b['name'] for b in m['bones']]; PA = {b['name']: b['parent'] for b in m['bones']}; J = {k: P[v].mean(0) for k, v in m['joints'].items()}
MAP = {'root': 'hips', 'spine05': 'hips', 'spine04': 'spine', 'spine03': 'spine', 'spine02': 'chest', 'spine01': 'chest', 'neck01': 'neck', 'neck02': 'neck', 'neck03': 'neck', 'head': 'head', 'jaw': 'jaw'}
for s in 'LR': MAP |= {f'pelvis.{s}': 'hips', f'clavicle.{s}': 'clav' + s, f'shoulder01.{s}': 'uarm' + s, f'upperarm01.{s}': 'uarm' + s, f'lowerarm01.{s}': 'larm' + s, f'wrist.{s}': 'hand' + s, f'upperleg01.{s}': 'thigh' + s, f'lowerleg01.{s}': 'shin' + s, f'foot.{s}': 'foot' + s}; MAP |= {f'finger{i}-1.{s}': ('fing' if i > 1 else 'thumb') + s for i in range(1, 6)}; MAP |= {f'finger{i}-2.{s}': 'tip' + s for i in range(2, 6)}
def red(b):
    while b not in MAP: b = PA[b]
    return MAP[b]
RD = [red(b) for b in BM]; H = lambda b: cv(J[b + '____head'][None])[0]; Tl = lambda b: cv(J[b + '____tail'][None])[0]
SK = [('hips', H('root'), H('spine04'), None), ('spine', H('spine04'), H('spine02'), 'hips'), ('chest', H('spine02'), H('neck01'), 'spine'), ('neck', H('neck01'), H('head'), 'chest'), ('head', H('head'), Tl('head'), 'neck'), ('jaw', H('jaw'), Tl('jaw'), 'head')]
for s in 'LR':
    f1 = np.mean([H(f'finger{i}-1.{s}') for i in range(2, 6)], 0); f2 = np.mean([H(f'finger{i}-2.{s}') for i in range(2, 6)], 0); f3 = np.mean([Tl(f'finger{i}-3.{s}') for i in range(2, 6)], 0)
    SK += [('clav' + s, H('clavicle.' + s), H('upperarm01.' + s), 'chest'), ('uarm' + s, H('upperarm01.' + s), H('lowerarm01.' + s), 'clav' + s), ('larm' + s, H('lowerarm01.' + s), H('wrist.' + s), 'uarm' + s), ('hand' + s, H('wrist.' + s), f1, 'larm' + s), ('fing' + s, f1, f2, 'hand' + s), ('tip' + s, f2, f3, 'fing' + s), ('thumb' + s, H(f'finger1-1.{s}'), Tl(f'finger1-3.{s}'), 'hand' + s), ('thigh' + s, H('upperleg01.' + s), H('lowerleg01.' + s), 'hips'), ('shin' + s, H('lowerleg01.' + s), H('foot.' + s), 'thigh' + s), ('foot' + s, H('foot.' + s), Tl('foot.' + s), 'shin' + s)]
NM = [b[0] for b in SK]; IX = {n: i for i, n in enumerate(NM)}; WM = np.zeros((len(P), len(NM)), F); vv = np.repeat(np.arange(len(P)), np.diff(wo)); np.add.at(WM, (vv, np.array([IX[x] for x in RD])[wb]), wv)
def make(name, co, sizes, fv, fu, uv, w, keep=None):
    off = np.concatenate([[0], np.cumsum(sizes.astype('i8'))]).astype('i8'); fs = [fv[off[i]:off[i+1]].tolist() for i in range(len(sizes))]; us = [fu[off[i]:off[i+1]] for i in range(len(sizes))]
    if keep is not None: q = [all(keep[v] for v in f) for f in fs]; fs = [f for f, k in zip(fs, q) if k]; us = [u for u, k in zip(us, q) if k]
    me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], fs); l = me.uv_layers.new(name='UVMap'); l.uv.foreach_set('vector', uv.reshape(-1, 2)[np.concatenate(us)].astype(F).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(fs)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for i, n in enumerate(NM):
        g = o.vertex_groups.new(name=n)
        for v in np.nonzero(w[:, i] > .02)[0]: g.add([int(v)], float(w[v, i]), 'REPLACE')
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.new(name)); return o
keep = np.ones(len(P), bool)
def proxy(kind, id_):
    h, p = load(f'{A}proxies/{kind}_{id_}.pack'); rf = p['refs'].reshape(-1, 3); w = p['weights'].reshape(-1, 3); of = p['offsets'].reshape(-1, 3); sc_ = np.array([abs(P[x[0], i] - P[x[1], i]) / x[2] for i, x in enumerate(h['scale'])], F) if h.get('scale') else np.ones(3, F)
    c = (P[rf] * w[..., None]).sum(1) + of * sc_; ww = (WM[rf] * w[..., None]).sum(1); ww = np.clip(ww, 0, None); ww /= ww.sum(1, keepdims=True)
    if 'deleteVerts' in p and kind != 'shoes': keep[p['deleteVerts']] = False
    return h, make(kind, cv(c), p['faceSizes'], p['faceVerts'], p['faceUVs'], p['uvs'], ww)
hf, fit = proxy('outfit', CF['fit']); hs, sho = proxy('shoes', CF['shoe']); body = make('skin', cv(P), np.full(m['faceCount'], 4), a['faceVerts'], a['faceUVs'], a['uvs'], WM, keep); he, eye = proxy('eyes', 'low-poly')
print('body', len(body.data.polygons), 'fit', len(fit.data.polygons), 'h', cv(P)[:, 2].max())
for o, k in ((body, .62), (sho, .5)): 
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = k
    for x in bpy.context.view_layer.objects: x.select_set(x == o)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
# ice growing out of the back, scalp and shoulders
hd_ = [v.co.y for v in body.data.vertices if v.co.z > 1.58]; HY = (min(hd_) + max(hd_)) / 2; bm = bmesh.new(); src = [v for o in (fit, body) for v in o.data.vertices if (v.normal.y > .35 and v.co.z > 1.15) or (v.co.z > 1.40 and v.normal.z > .3 and v.normal.y > .05)]; src = [v for v in src if v.co.z < 1.46 or v.co.y > HY + .055]; IW = []
for q in range(64 if VR == 'worker' else 46):
    v = r.choice(src); d = (Vector(v.normal) + Vector((r.uniform(-.4, .4), r.uniform(0, .5), r.uniform(.1, .7)))).normalized(); l = (.025 + .17 * r.random()**2.2) * (1.2 if v.co.z < 1.5 else .55); R = l * .10 + .005; s = d.cross(Vector((.3, .2, 1))).normalized(); u = s.cross(d); b = Vector(v.co) - d * .02; j = [bm.verts.new(b + (s * math.cos(k * 1.2566) + u * math.sin(k * 1.2566)) * R * r.uniform(.7, 1.2)) for k in range(5)]; t = bm.verts.new(b + d * l); n = 'head' if v.co.z > 1.52 else 'chest' if v.co.z > 1.2 else 'spine'; IW += [n] * 6
    for k in range(5): bm.faces.new((j[k], j[(k+1) % 5], t))
me = bpy.data.meshes.new('rime'); bm.to_mesh(me); bm.free(); me.uv_layers.new(name='UVMap'); me.materials.append(bpy.data.materials.new('rime')); ice = bpy.data.objects.new('rime', me); sc.collection.objects.link(ice)
for n in set(IW): ice.vertex_groups.new(name=n).add([i for i, x in enumerate(IW) if x == n], 1, 'REPLACE')
# ---- frozen textures baked onto the original UVs
def frost(o, tag, tex, kind, size=1024):
    mt = o.data.materials[0]; mt.use_nodes = True; t = mt.node_tree; N, L = t.nodes, t.links; N.clear(); g = N.new('ShaderNodeNewGeometry'); im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = CF['sat']; L.new(im.outputs[0], hs.inputs['Color']); mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L.new(hs.outputs[0], mu.inputs[6]); mu.inputs[7].default_value = (*((.40, .50, .58) if kind == 'skin' else CF['tone']), 1)
    def noi(s, d=10, ro=.65): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = s; q.inputs['Detail'].default_value = d; q.inputs['Roughness'].default_value = ro; L.new(g.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
    def M(op, a, b, cl=False): q = N.new('ShaderNodeMath'); q.operation = op; q.use_clamp = cl; [(q.inputs[i].__setattr__('default_value', v) if isinstance(v, (int, float)) else L.new(v, q.inputs[i])) for i, v in enumerate((a, b))]; return q.outputs[0]
    def mix(f, a, c): q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; L.new(f, q.inputs[0]); L.new(a, q.inputs[6]); q.inputs[7].default_value = (*c, 1); return q.outputs[2]
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], nz.inputs[0]); st = M('MULTIPLY', M('SUBTRACT', noi(7), .54), 9., True); c = mix(M('MULTIPLY', st, .75 if kind == 'skin' else .5), mu.outputs[2], (.055, .045, .06) if kind == 'skin' else (.035, .026, .022))
    ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = 17; wq = N.new('ShaderNodeTexNoise'); wq.inputs['Scale'].default_value = 16; wq.inputs['Detail'].default_value = 5; L.new(g.outputs['Position'], wq.inputs['Vector']); wa = N.new('ShaderNodeVectorMath'); wa.operation = 'MULTIPLY_ADD'; L.new(wq.outputs[1], wa.inputs[0]); wa.inputs[1].default_value = (.13, .13, .13); L.new(g.outputs['Position'], wa.inputs[2]); L.new(wa.outputs[0], ve.inputs['Vector'])
    if kind == 'skin': c = mix(M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', .045, ve.outputs[0]), 24., True), M('MULTIPLY', noi(6), .75)), c, (.05, .07, .13))
    fr = M('ADD', M('MULTIPLY', nz.outputs[2], .55), M('MULTIPLY', M('SUBTRACT', noi(9, 14, .72), .5), 3.4)); fr = M('MULTIPLY', M('SUBTRACT', fr, .62 if kind == 'skin' else .42), 2.4, True); fr = M('MULTIPLY', fr, .7 if kind == 'skin' else .85); c = mix(fr, c, (.66, .75, .83)); dd = M('MULTIPLY', fr, .5); em = N.new('ShaderNodeEmission'); L.new(c, em.inputs[0]); ot = N.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], ot.inputs[0]); ti = N.new('ShaderNodeTexImage'); N.active = ti
    for x in bpy.context.view_layer.objects: x.select_set(x == o)
    bpy.context.view_layer.objects.active = o; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4
    def go(ty='EMIT', s=4, **k): i = bpy.data.images.new('b', size, size, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; ti.image = i; sc.cycles.samples = s; bpy.ops.object.bake(type=ty, margin=6, use_clear=True, **k); a_ = np.empty(size * size * 4, F); i.pixels.foreach_get(a_); return a_.reshape(size, size, 4)[::-1, :, :3].copy()
    d = go(); ro = N.new('ShaderNodeMath'); ro.operation = 'SUBTRACT'; ro.inputs[0].default_value = .86; wet = M('MULTIPLY', st, .5 if kind == 'skin' else .2); L.new(wet, ro.inputs[1]); L.new(ro.outputs[0], em.inputs[0]); rr = go(s=2); L.new(fr, em.inputs[0]); f_ = go(s=2)[..., 0]
    bs = N.new('ShaderNodeBsdfPrincipled'); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .006; hgt = M('ADD', M('MULTIPLY', fr, .9), M('ADD', M('MULTIPLY', noi(60, 8, .7), .5), M('MULTIPLY', noi(16), .8))); L.new(hgt, bp.inputs['Height']); L.new(bs.outputs[0], ot.inputs[0]); L.new(bp.outputs[0], bs.inputs['Normal'])
    nt = tex[:-4] + '_normal.jpg'
    if os.path.exists(nt): q = N.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(nt); q.image.colorspace_settings.name = 'Non-Color'; nn = N.new('ShaderNodeNormalMap'); L.new(q.outputs[0], nn.inputs[1]); L.new(nn.outputs[0], bp.inputs['Normal'])
    N.active = ti; n = go('NORMAL', 4, normal_space='TANGENT'); ao = go('AO', 24)[..., 0]; sr = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1)**(1 / 2.4) - .055); f = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype('u1'))
    f(sr(d * (.35 + .65 * ao[..., None]))).save(f'{OUT}/{tag}_d.jpg', quality=88); f(n).save(f'{OUT}/{tag}_n.jpg', quality=88); f(np.stack([ao, rr[..., 0], f_], -1)).save(f'{OUT}/{tag}_r.jpg', quality=84); N.clear(); b = N.new('ShaderNodeBsdfPrincipled'); o_ = N.new('ShaderNodeOutputMaterial'); L.new(b.outputs[0], o_.inputs[0]); x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f'{OUT}/{tag}_d.jpg'); L.new(x.outputs[0], b.inputs[0]); x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f'{OUT}/{tag}_n.jpg'); x.image.colorspace_settings.name = 'Non-Color'; y = N.new('ShaderNodeNormalMap'); L.new(x.outputs[0], y.inputs[1]); L.new(y.outputs[0], b.inputs['Normal']); mt.name = tag; print('baked', tag, flush=True)
TX = A + 'web/textures/'; frost(body, VR + '_skin', TX + CF['skin'] + '.jpg', 'skin'); frost(fit, VR + '_fit', next(q for q in (TX + hf['material']['diffuse'].rsplit('.', 1)[0] + e for e in ('.jpg', '.png')) if os.path.exists(q)), 'cloth'); 
sho.data.materials[0].name = 'leather'; eye.data.materials[0].name = 'deadeye'
for mt, c, ro in (('leather', (.02, .017, .015), .5), ('deadeye', (.55, .66, .7), .08), ('rime', (.55, .72, .82), .15)): x = bpy.data.materials[mt]; x.use_nodes = True; b = x.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = ro
for x in bpy.context.view_layer.objects: x.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); o = bpy.context.object; fbm.save(f'{OUT}/{VR}.fbm', fbm.grab(o, bones=NM), fbm.bonelist(SK)); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{VR}.blend')
