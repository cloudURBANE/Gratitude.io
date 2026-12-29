"""Prefiltered sky cube (GGX, half float) + ambient SH from the panorama. env.py <pano.npy> <out>"""
import sys, json, numpy as np; from PIL import Image
c = np.load(sys.argv[1]).astype('f4'); h, w, _ = c.shape; k = h // 512; c = c[:h//k*k, :w//k*k].reshape(h//k, k, w//k, k, 3).mean((1, 3)); h, w, _ = c.shape
OUT = sys.argv[2]; NF = 64
def dirs(n):  # GL cube faces, Y up
    s = (np.arange(n) + .5) / n * 2 - 1; u, v = np.meshgrid(s, s); o = np.ones_like(u); f = [(o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o)]; d = np.stack([np.stack(q, -1) for q in f]); return d / np.linalg.norm(d, axis=-1, keepdims=True)
def samp(img, d):  # game space (x, up, z) -> blender (x, -z, up); u = az/2pi with d=(cos, -sin)
    hh, ww, _ = img.shape; az = np.arctan2(d[..., 2], d[..., 0]) % (2 * np.pi); el = np.arcsin(np.clip(d[..., 1], -1, 1)); x = az / (2 * np.pi) * ww - .5; y = (.5 - el / np.pi) * hh - .5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]; g = lambda a, b: img[np.clip(b, 0, hh - 1), a % ww]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy
sm = c.reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3)); hh, ww, _ = sm.shape; el = (.5 - (np.arange(hh) + .5) / hh) * np.pi; az = (np.arange(ww) + .5) / ww * 2 * np.pi; E, A = np.meshgrid(el, az, indexing='ij'); D = np.stack([np.cos(E) * np.cos(A), np.sin(E), np.cos(E) * np.sin(A)], -1).reshape(-1, 3); W = (np.cos(E) * (np.pi / hh) * (2 * np.pi / ww)).ravel(); R = sm.reshape(-1, 3)
buf = b''; n = NF; lv = 0; sizes = []
while n >= 4:
    d = dirs(n); ro = lv / 4.
    if lv == 0: o = np.mean([samp(c, dirs(n * 4).reshape(6, n, 4, n, 4, 3)[:, :, i, :, j]) for i in range(4) for j in range(4)], 0)
    else:
        a = max(ro * ro, .02); q = d.reshape(-1, 3); o = np.empty((len(q), 3), 'f4')
        for i in range(0, len(q), 512):
            m = q[i:i+512] @ D.T; hc = np.sqrt(np.clip((1 + m) / 2, 0, 1)); dd = a * a / np.maximum((hc**2 * (a * a - 1) + 1)**2, 1e-8) * np.maximum(m, 0) * W; o[i:i+512] = dd @ R / dd.sum(1, keepdims=True)
        o = o.reshape(6, n, n, 3)
    buf += np.concatenate([o, np.ones((*o.shape[:3], 1))], -1).astype('<f2').tobytes(); sizes.append(n); n //= 2; lv += 1
open(OUT + '/env.bin', 'wb').write(buf)
ax = np.concatenate([np.eye(3), -np.eye(3)])[[0, 3, 1, 4, 2, 5]]; m = np.maximum(ax @ D.T, 0) * W; amb = (m @ R / np.pi).round(5).tolist()
json.dump(dict(sizes=sizes, amb=amb), open(OUT + '/env.json', 'w')); print(sizes, amb, len(buf))
