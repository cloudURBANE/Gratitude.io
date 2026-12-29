"""FBM: compact mesh format for the game. JSON header + quantised buffers, Y-up right-handed."""
import json, struct, numpy as np
def grab(o, uv2=None, color=None, bones=None, mats=None, half=False):
    me = o.data; me.calc_loop_triangles(); nl = len(me.loops); V = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); vi = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', vi); N = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    U = np.empty(nl * 2, 'f4'); me.uv_layers['UVMap' if 'UVMap' in me.uv_layers else 0].uv.foreach_get('vector', U); U = U.reshape(-1, 2); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', T); mi = np.empty(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', mi)
    cols = [vi[:, None].astype('i8'), np.round(N * 100).astype('i8'), np.round(U * 4096).astype('i8')]
    if uv2: U2 = np.empty(nl * 2, 'f4'); me.uv_layers[uv2].uv.foreach_get('vector', U2); U2 = U2.reshape(-1, 2); cols.append(np.round(U2 * 65535).astype('i8'))
    K = np.concatenate(cols, 1); key = K.astype('i4').tobytes(); K = np.frombuffer(key, np.dtype((np.void, 4 * K.shape[1]))); _, first, inv = np.unique(K, return_index=True, return_inverse=True); T = inv.ravel()[T].reshape(-1, 3)
    names = [m.name.split('.')[0] for m in me.materials] or ['m']; out = []; order = []; s = 0
    for k in sorted(set(names)):
        q = T[np.isin(mi, [i for i, n in enumerate(names) if n == k])]
        if len(q): out.append([k, s, len(q) * 3]); order.append(q); s += len(q) * 3
    I = np.concatenate(order).ravel(); u, I = np.unique(I, return_inverse=True); first = first[u]
    # order vertices by first use for the cache
    d = dict(pos=V[vi[first]] @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], 'f4'), nor=N[first] @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], 'f4'), uv=U[first], idx=I.ravel(), sub=out, vi=vi[first])
    if uv2: d['uv2'] = U2[first]
    if color: a = me.color_attributes[color]; c = np.empty(len(a.data) * 4, 'f4'); a.data.foreach_get('color', c); d['col'] = c.reshape(-1, 4)[vi[first], 0]
    if bones:
        ix = {b: i for i, b in enumerate(bones)}; g = {x.index: ix[x.name] for x in o.vertex_groups if x.name in ix}; J = np.zeros((len(V), 4), 'u1'); W = np.zeros((len(V), 4), 'f4')
        for v in me.vertices:
            for k, (b, w) in enumerate(sorted(((g[e.group], e.weight) for e in v.groups if e.group in g), key=lambda x: -x[1])[:4]): J[v.index, k] = b; W[v.index, k] = w
        W /= np.maximum(W.sum(1, keepdims=True), 1e-6); W[W.sum(1) < .5] = (1, 0, 0, 0); d['j'] = J[vi[first]]; d['w'] = W[vi[first]]
    return d
def save(path, d, bones=None):
    p = d['pos']; lo, hi = p.min(0), p.max(0); H = dict(n=len(p), lo=lo.tolist(), hi=hi.tolist(), sub=d['sub'], bones=bones, buf=[]); B = b''
    def put(k, a):
        nonlocal B; b = a.tobytes(); b += b'\0' * (-len(b) % 4); H['buf'].append([k, a.dtype.str, len(B), a.size]); B += b
    put('pos', np.round((p - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype('<u2')); put('nor', np.round(d['nor'] * 127).astype('i1')); us = float(np.abs(d['uv']).max()) or 1; H['us'] = us; put('uv', np.round(d['uv'] / us * 32767).astype('<i2'))
    if 'uv2' in d: put('uv2', np.round(d['uv2'] * 65535).astype('<u2'))
    if 'col' in d: put('col', np.round(np.clip(d['col'], 0, 1) * 255).astype('u1'))
    if 'j' in d: w = np.round(d['w'] * 255).astype('i4'); w[:, 0] += 255 - w.sum(1); put('j', d['j']); put('w', w.astype('u1'))
    put('idx', d['idx'].astype('<u4' if len(p) > 65535 else '<u2')); h = json.dumps(H, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(path, 'wb').write(b'FBM1' + struct.pack('<I', len(h)) + h + B); print(path.split('/')[-1], len(p), 'verts', len(d['idx']) // 3, 'tris', (len(B) + len(h)) // 1024, 'KB')
def bonelist(B): return [dict(n=n, p=p, h=[round(float(a[0]), 5), round(float(a[2]), 5), round(-float(a[1]), 5)], t=[round(float(b[0]), 5), round(float(b[2]), 5), round(-float(b[1]), 5)]) for n, a, b, p in B]
