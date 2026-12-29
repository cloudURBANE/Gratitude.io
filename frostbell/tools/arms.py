"""First-person rig: gloved hands posed on a katana, wrist grapple, kunai. arms.py <datadir> <out>"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, '/tmp/claude-0/s/482978494560/scratchpad/src'); import bpy, bmesh, math, numpy as np, fbm; from pack import load; from mathutils import Vector, Matrix, noise; from PIL import Image; from scipy import ndimage as nd
A, OUT = sys.argv[1] + '/', sys.argv[2]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
m, a = load(A + 'base.pack'); P = a['positions'].reshape(-1, 3).astype('f8').copy()
h, t = load(A + 'web/targets/macrodetails_universal-male-young-maxmuscle-averageweight.pack'); o_, c_, s_ = list(h['targets'].values())[0]; P[np.cumsum(t['idx'].astype('i8'))] += np.stack([(t[x+'lo'].astype('i4') | t[x+'hi'].astype('i4') << 8).astype('<u2').view('<i2') for x in 'xyz'], 1).astype('i4').cumsum(0) * s_ * .8
P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1) * .1; J = {k: P[v].mean(0) for k, v in m['joints'].items()}; BM = [b['name'] for b in m['bones']]; PA = {b['name']: b['parent'] for b in m['bones']}; W = np.zeros((len(P), len(BM))); np.add.at(W, (np.repeat(np.arange(len(P)), np.diff(a['wOff'])), a['wBone']), a['wVal'])
def rot(ax, an): ax = ax / np.linalg.norm(ax); return np.array(Matrix.Rotation(an, 3, Vector(ax)))
nrm = lambda v: v / np.linalg.norm(v)
def bmat(n):
    if n not in bpy.data.materials: bpy.data.materials.new(n)
    return bpy.data.materials[n]
def pose(s, curl, dev, thumb):
    """Linear-blend pose of one hand; returns verts, and the grip frame (palm point, hilt axis index-side, forearm dir)."""
    hd = lambda b: J[f'{b}.{s}____head']; tl = lambda b: J[f'{b}.{s}____tail']; T = {b: np.eye(4) for b in BM}; k = [hd(f'finger{i}-1') for i in range(2, 6)]; wr = hd('wrist'); kc = np.mean(k, 0); fd = nrm(kc - wr); kl = nrm(k[0] - k[3]); pn = nrm(np.cross(kl, fd))
    th = nrm(tl('finger1-3') - hd('finger1-1')); fl = np.mean([nrm(tl(f'finger{i}-3') - hd(f'finger{i}-1')) for i in range(2, 6)], 0); pn = pn if pn @ (fl - fd * (fl @ fd)) > 0 else -pn
    def ro(b, ax, an, c): M = np.eye(4); R = rot(ax, an); M[:3, :3] = R; M[:3, 3] = c - R @ c; return M
    for i in range(2, 6):
        cur = np.eye(4)
        for j, q in enumerate(curl):
            b = f'finger{i}-{j+1}'; d = nrm(tl(b) - hd(b)); ax = np.cross(d, pn) ; cur = cur @ ro(b, ax, q * (1 + .05 * (i - 2)), hd(b)); T[f'{b}.{s}'] = cur
    cur = np.eye(4)
    for j, (q, w) in enumerate(thumb): b = f'finger1-{j+1}'; d = nrm(tl(b) - hd(b)); ax = nrm(np.cross(d, pn) * q[0] + fd * q[1] + kl * q[2]); cur = cur @ ro(b, ax, w, hd(b)); T[f'{b}.{s}'] = cur
    M = ro('w', pn, dev, wr)
    for b in BM:
        x = b; dw = False
        if b.endswith('.' + s) and b.startswith(('lowerarm', 'upperarm')): T[b] = M
    H = np.concatenate([P, np.ones((len(P), 1))], 1); V = sum(W[:, i:i+1] * (H @ T[b].T) for i, b in enumerate(BM) if W[:, i].any())[:, :3]
    fa = nrm((M @ np.append(hd('lowerarm01'), 1))[:3] - wr); return V, wr + (kc - wr) * .80 + pn * .034, kl, fa, wr, pn, fd
def arm(name, s, curl, dev, thumb, frame):
    V, pc, kl, fa, wr, pn, fd = pose(s, curl, dev, thumb); w = sum(W[:, i] for i, b in enumerate(BM) if b.endswith('.' + s) and b.startswith(('lowerarm', 'wrist', 'finger', 'metacarpal'))); fv = a['faceVerts'].reshape(-1, 4); keep = (w[fv] > .5).all(1); V = frame(V, pc, kl, fa, wr, pn, fd); wq = frame(wr[None], pc, kl, fa, wr, pn, fd)[0]; fq = nrm(frame((wr + fa)[None], pc, kl, fa, wr, pn, fd)[0] - wq)
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], fv[keep].tolist()); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True, smooth=.6); bm.normal_update()
    wv = Vector(wq); fo = Vector(fq)
    for v in bm.verts:
        d = (v.co - wv).dot(fo); g = min(1, max(0, (d + .005) / .02)); v.co += v.normal * (.0022 + g * (.007 + .006 * noise.fractal(v.co * 24, 1, 2, 4) + .004 * math.sin(d * 150 + 3 * noise.noise(v.co * 14)) * min(1, d * 8)))
    for f in bm.faces: f.smooth = True; f.material_index = 1 if (f.calc_center_median() - wv).dot(fo) > .012 else 0
    # cuff strap, layered forearm plates
    side = fo.cross(Vector(frame((wr + pn)[None], pc, kl, fa, wr, pn, fd)[0]) - wv).normalized(); back = -(Vector(frame((wr + pn)[None], pc, kl, fa, wr, pn, fd)[0]) - wv); back = (back - fo * back.dot(fo)).normalized(); mi = 2
    def lathe(d0, d1, r0, r1, a0, a1, n, thick, mat):
        g = []; ns = 5
        for lay in (0, thick):
            for q in range(ns + 1):
                u = q / ns; bulge = (.003 if mat == 2 else .0008) * math.sin(u * math.pi)
                for i in range(n + 1): an = a0 + (a1 - a0) * i / n; R = r0 + (r1 - r0) * u + lay + bulge; g.append(bm.verts.new(wv + fo * (d0 + (d1 - d0) * u) + (back * math.cos(an) * .92 + side * math.sin(an) * 1.06) * R))
        ix = lambda l, q, i: g[l * (ns+1) * (n+1) + q * (n+1) + i]; F = []
        for l in (0, 1):
            for q in range(ns):
                for i in range(n): f = [ix(l, q, i), ix(l, q, i+1), ix(l, q+1, i+1), ix(l, q+1, i)]; F.append(bm.faces.new(f if l else f[::-1]))
        for i in range(n): F.append(bm.faces.new((ix(0, 0, i), ix(0, 0, i+1), ix(1, 0, i+1), ix(1, 0, i)))); F.append(bm.faces.new((ix(1, ns, i), ix(1, ns, i+1), ix(0, ns, i+1), ix(0, ns, i))))
        for q in range(ns): F.append(bm.faces.new((ix(1, q, 0), ix(1, q+1, 0), ix(0, q+1, 0), ix(0, q, 0)))); F.append(bm.faces.new((ix(0, q, n), ix(0, q+1, n), ix(1, q+1, n), ix(1, q, n))))
        for f in F: f.material_index = mat; f.smooth = True
    lathe(.018, .043, .0345, .038, -3.14, 3.14, 32, .0022, 3)
    for q in range(4): lathe(.052 + q * .043, .104 + q * .043, .0465 + q * .0028, .0445 + q * .0028, -1.25, 1.25, 16, .004, 2)
    for q in (.075, .118, .161): lathe(q, q + .013, .0515 + q * .055, .0515 + q * .055, -1.33, 1.33, 20, .0018, 3); lathe(q, q + .013, .0425 + q * .06, .0425 + q * .06, 1.3, 4.98, 24, .0018, 3)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index > 1]); bm.to_mesh(me); bm.free(); [me.materials.append(bmat(x)) for x in ('glove', 'sleeve', 'plate', 'strap')]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o, wv, fo, side, back
def cubeuv(o, s):
    me = o.data; u = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
    for f in me.polygons:
        n = f.normal; k = max(range(3), key=lambda i: abs(n[i])); i, j = [(1, 2), (0, 2), (0, 1)][k]
        for l in f.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; u.uv[l].vector = (c[i] * s, c[j] * s)
def onhilt(y, roll):
    """Seat the palm on the hilt: knuckle line along +Y, forearm swinging down and back."""
    def fr(V, pc, kl, fa, wr, pn, fd):
        Y = kl; f = nrm(fa - Y * (fa @ Y)); X = np.cross(Y, -f); B = np.stack([X, Y, -f], 0); c, s = math.cos(roll), math.sin(roll); return ((V - pc) @ B.T) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + np.array((0, y, 0))
    return fr
TH = [((.2, .75, .4), .55), ((1, 0, 0), .35), ((1, 0, 0), .5)]; G = (1.12, 1.3, .75)
def sgn(s): return [((q[0], q[1] * (1 if s == 'R' else -1), q[2]), w) for q, w in TH]
R = arm('armR', 'R', G, -.42, sgn('R'), onhilt(-.052, .5)); Lg = arm('armLg', 'L', G, .42, sgn('L'), onhilt(-.205, -.55))
def free(V, pc, kl, fa, wr, pn, fd): Y = -fa; X = nrm(np.cross(Y, -pn)); Z = np.cross(X, Y); return (V - wr) @ np.stack([X, Y, Z], 0).T
Lf = arm('armLf', 'L', (1.25, 1.45, .9), 0, sgn('L'), free)
# ---- wrist grapple: barrel, spool, claw
o, wv, fo, side, back = Lf; X = Matrix((side, -fo, back)).transposed().to_4x4()
def prim(kind, M, mat, **k):
    bm = bmesh.new(); getattr(bmesh.ops, 'create_' + kind)(bm, **k)
    if kind == 'cube': bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.06, segments=2, affect='EDGES')
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); me.transform(M); me.polygons.foreach_set('use_smooth', [kind == 'cone'] * len(me.polygons)); me.materials.append(bmat(mat)); q = bpy.data.objects.new('p', me); sc.collection.objects.link(q); return q
Tr, Ro, Sc = Matrix.Translation, Matrix.Rotation, lambda *s: Matrix.Diagonal((*s, 1)); cyl = lambda x, y, z, r, l, mat, ax='X', an=pi if False else math.pi / 2, n=20, r2=None: prim('cone', X @ Tr((x, y, z)) @ Ro(-math.pi / 2, 4, ax), mat, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=l, cap_ends=True)
g = [prim('cube', X @ Tr((0, -.11, .062)) @ Sc(.046, .15, .026), 'gun', size=1), cyl(0, -.02, .078, .013, .15, 'gun'), cyl(0, .052, .078, .0165, .02, 'steel'), cyl(0, -.09, .078, .0175, .012, 'steel'), cyl(0, -.125, .088, .027, .03, 'gun', 'Y'), cyl(0, -.125, .088, .021, .036, 'cable', 'Y'), cyl(0, .075, .078, .006, .05, 'steel'), cyl(0, .115, .078, .010, .05, 'steel', r2=.001)]
for k in range(3): c, s = math.cos(k * 2.094), math.sin(k * 2.094); g.append(prim('cube', X @ Tr((.013 * c, .082, .078 + .013 * s)) @ Ro(k * 2.094, 4, 'Y') @ Ro(.35, 4, 'Z') @ Sc(.004, .05, .007), 'steel', size=1))
def joined(name, os):
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in os]
    bpy.context.view_layer.objects.active = os[0]; bpy.ops.object.join(); q = bpy.context.object; q.name = name; return q
AL = joined('armL', [o] + g)
# ---- katana
def blade():
    L = .735; n = 60; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); rg = []; sec = ((0, 0), (.0016, .30), (.0036, .66), (.0026, .97), (0, 1.), (-.0026, .97), (-.0036, .66), (-.0016, .30))
    for i in range(n + 1):
        t = i / n; y = t * L; sori = -.017 * (4 * t * (1 - t)) + 0; hw = .0315 * (1 - .25 * t); k = max(0, (t - .945) / .055); top = hw * .5 + sori + .017 * t; bot = top - hw * (1 - k**1.7 * .985); th = (1 - .3 * t) * (1 - k * .6); rg.append([(bm.verts.new((x * th, y, bot + (top - bot) * v)), v) for x, v in sec])
    for i in range(n):
        for j in range(8):
            A_, B_, C_, D_ = rg[i][j], rg[i][(j+1) % 8], rg[i+1][(j+1) % 8], rg[i+1][j]; f = bm.faces.new([q[0] for q in (A_, B_, C_, D_)]); f.smooth = False
            for l, (u, v) in zip(f.loops, ((i / n, A_[1]), (i / n, B_[1]), ((i+1) / n, C_[1]), ((i+1) / n, D_[1]))): l[uv].uv = (u, v)
    bm.faces.new([q[0] for q in rg[0]]); bm.faces.new([q[0] for q in rg[-1][::-1]]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free(); me.materials.append(bmat('blade')); q = bpy.data.objects.new('blade', me); sc.collection.objects.link(q); return q
def oval(y0, y1, rx, rz, mat, n=32, bev=.0):
    bm = bmesh.new(); r_ = [[bm.verts.new((rx * k * math.cos(6.2832 * i / n), y, rz * k * math.sin(6.2832 * i / n))) for i in range(n)] for y, k in ((y0, .96), (y0 + (y1-y0) * .2, 1), (y0 + (y1-y0) * .8, 1), (y1, .96))]
    for a_, b_ in zip(r_, r_[1:]): [bm.faces.new((a_[i], a_[(i+1) % n], b_[(i+1) % n], b_[i])) for i in range(n)]
    bm.faces.new(r_[0]); bm.faces.new(r_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('o'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [n > 4] * len(me.polygons)); me.materials.append(bmat(mat)); q = bpy.data.objects.new('o', me); sc.collection.objects.link(q); cubeuv(q, 14); return q
def ribbon(ph, dr):
    bm = bmesh.new(); T_ = 9; n = T_ * 24; pv = None
    for i in range(n + 1):
        t = i / n; an = dr * t * T_ * 2 * math.pi + ph; y = -.016 - t * .238; k = 1 + .07 * abs(math.sin(an * 1.0 + ph)) ; c = Vector((.0137 * k * math.cos(an), y, .0186 * k * math.sin(an))); nn = Vector((math.cos(an) / .0137, 0, math.sin(an) / .0186)).normalized(); tn = Vector((-.0137 * math.sin(an) * dr, -.238 / (T_ * 6.283), .0186 * math.cos(an) * dr)).normalized(); s = tn.cross(nn).normalized() * .0052; r_ = [bm.verts.new(c + s * x + nn * z) for x, z in ((-1, .0), (-.8, .0024), (0, .0032), (.8, .0024), (1, .0))]
        if pv: [setattr(bm.faces.new((pv[j], pv[j+1], r_[j+1], r_[j])), 'smooth', True) for j in range(4)]
        pv = r_
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); me.materials.append(bmat('wrap')); q = bpy.data.objects.new('r', me); sc.collection.objects.link(q); cubeuv(q, 40); return q
KT = joined('katana', [blade(), oval(-.003, .003, .036, .040, 'tsuba'), oval(.003, .006, .010, .017, 'brass'), oval(.004, .030, .0052, .0175, 'brass', 12), oval(-.256, -.003, .0128, .0176, 'ray'), oval(-.268, -.25, .0148, .0205, 'tsuba'), oval(-.02, -.003, .0146, .0200, 'tsuba'), ribbon(0, 1), ribbon(math.pi, 1), ribbon(0, -1), ribbon(math.pi, -1)])
bm = bmesh.new(); pr = ((-.10, .006, .006), (-.03, .0055, .0055), (-.028, .010, .006), (0, .019, .0055), (.115, .0005, .0006))
r_ = [[bm.verts.new((x * c, y, z * s)) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))] for y, x, z in pr]
for a_, b_ in zip(r_, r_[1:]): [bm.faces.new((a_[i], a_[(i+1) % 4], b_[(i+1) % 4], b_[i])) for i in range(4)]
bm.faces.new(r_[0]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('kunai'); bm.to_mesh(me); bm.free(); me.materials.append(bmat('steel')); KU = bpy.data.objects.new('kunai', me); sc.collection.objects.link(KU); cubeuv(KU, 9)
for q in (R[0], Lg[0], AL): cubeuv(q, 9)
for q, n in ((R[0], 'armR'), (Lg[0], 'armLg'), (AL, 'armL'), (KT, 'katana'), (KU, 'kunai')): fbm.save(f'{OUT}/{n}.fbm', fbm.grab(q))
# ---- blade and cloth textures
rg = np.random.default_rng(3); w_, h_ = 2048, 128; v = np.linspace(1, 0, h_)[:, None]; u = np.linspace(0, 1, w_)[None]; ham = .27 + .05 * np.sin(u * 90 + 2 * np.sin(u * 23)) + .03 * nd.gaussian_filter1d(rg.random((1, w_)) - .5, 6, axis=1) * 9; e = np.clip((ham - v) * 28 + .5, 0, 1); gr = nd.gaussian_filter(rg.random((h_, w_)), (1.1, 26)); gr = (gr - gr.mean()) / gr.std(); sm = nd.gaussian_filter(rg.random((h_, w_)), 9); sm = (sm - sm.mean()) / sm.std(); al = .30 + .26 * e + .014 * gr + .003 * sm; al = np.where(v > .66, al * .82, al); f = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255).astype('u1'))
f(np.stack([al, al * 1.005, al * 1.02], -1)).save(OUT + '/blade_d.jpg', quality=92); f(np.stack([np.ones_like(al), np.clip(.17 + .16 * e + .018 * gr + .006 * np.abs(sm), .07, 1), np.ones_like(al)], -1)).save(OUT + '/blade_r.jpg', quality=90); ht = np.clip(1.15 - v * 1.35 + .02 * sm + .02 * gr, 0, 1)**1.9 * np.clip(u * 14, 0, 1); f(np.stack([ht] * 3, -1)).save(OUT + '/blade_e.jpg', quality=88)
N = 512; y, x = np.mgrid[0:N, 0:N]; k = 2 * np.pi / 16; wv = np.where(((x // 8 + y // 8) % 2) == 0, np.abs(np.sin(x * k / 1)), np.abs(np.sin(y * k / 1))); hh = wv + .25 * nd.gaussian_filter(rg.random((N, N)), 1, mode='wrap'); dx = np.roll(hh, -1, 1) - np.roll(hh, 1, 1); dy = np.roll(hh, -1, 0) - np.roll(hh, 1, 0); n = np.stack([-dx, dy, np.ones_like(hh) * 1.6], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); f(n * .5 + .5).save(OUT + '/weave_n.jpg', quality=88); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/arms.blend')
