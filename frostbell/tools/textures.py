"""Builds FROSTBELL's tiling PBR sets from CC0 scans (Poly Haven, ambientCG).
Each set: <name>_d (albedo), <name>_n (normal, OpenGL), <name>_r (R=AO G=roughness B=height)."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ProcessPoolExecutor
A, OUT = sys.argv[1], sys.argv[2]
def L(p, s=2048):
    return np.asarray(Image.open(f'{A}/{p}').convert('RGB').resize((s, s), Image.LANCZOS), np.float32) / 255
def lum(a): return a @ np.array([.3, .59, .11], np.float32)
def noise(n, base, seed, octs=5, p=.5):
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); a = 1; t = 0
    for i in range(octs):
        f = base * 2**i
        if f > n: break
        g = r.random((f, f), np.float32); k = n // f
        o += a * nd.zoom(np.pad(g, 3, mode='wrap'), k, order=3, mode='nearest')[3*k:3*k+n, 3*k:3*k+n] if n % f == 0 else 0
        t += a; a *= p
    return o / t
def normal(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    v = np.stack([-dx, dy, np.ones_like(h)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True)
def blend(n1, n2, k=1.):
    v = np.stack([n1[..., 0] + n2[..., 0] * k, n1[..., 1] + n2[..., 1] * k, n1[..., 2] * n2[..., 2]], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)
def save(name, d, n, ao, r, h, s=2048):
    f = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize((s, s), Image.LANCZOS)
    f(d).save(f'{OUT}/{name}_d.jpg', quality=88); f(n * .5 + .5).save(f'{OUT}/{name}_n.jpg', quality=90, subsampling=0)
    f(np.stack([ao, r, h], -1)).save(f'{OUT}/{name}_r.jpg', quality=84); print(name, flush=True)
def aoof(h, s=14, k=2.2): return np.clip(1 - k * np.clip(nd.gaussian_filter(h, s, mode='wrap') - h, 0, 1), .25, 1)
def cells(name, rows, rmin, rmax, seed, gap, rnd, tone, slope=0., offset=.5, hvar=.35, contrast=1.1, scans=('rock_05_2k_jpg/rock_05', 'sandstone_cracks_2k_jpg/sandstone_cracks', 'mossy_rock_2k_jpg/mossy_rock')):
    """Courses of individually cut stones. Every stone is a different crop of a real rock scan."""
    N = 2048; r = np.random.default_rng(seed); S = []
    for s in scans:
        try: c = L(s + '_diff_2k.jpg'); nm = L(s + '_nor_2k.jpg') * 2 - 1
        except FileNotFoundError: continue
        g = lum(c); S.append((c, g, nm))
    alb = np.zeros((N, N, 3), np.float32); H = np.zeros((N, N), np.float32); NR = np.zeros((N, N, 3), np.float32); NR[..., 2] = 1; R = np.ones((N, N), np.float32) * .95
    warp = (noise(N, 16, seed + 9, 4) - .5) * 9; yb = np.linspace(0, N, rows + 1).astype(int)
    if rmin != rmax:
        j = r.uniform(-.22, .22, rows - 1) * N / rows; yb[1:-1] += j.astype(int)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); alb[:] = np.array([.23, .22, .205]) * (.75 + .5 * noise(N, 64, seed + 3, 4))[..., None]
    for i in range(rows):
        y0, y1 = yb[i], yb[i + 1]; hh = y1 - y0; w = []
        while sum(w) < N: w.append(int(hh * r.uniform(rmin, rmax)))
        w = np.array(w[:-1] if N - sum(w[:-1]) < hh * .5 and len(w) > 2 else w); w = (w * N / w.sum()).astype(int); w[-1] = N - w[:-1].sum()
        x0 = int((offset * (i % 2) + (r.random() if rmin != rmax else 0)) * w[0])
        for ww in w:
            px = np.arange(x0, x0 + ww) % N; sl = np.ix_(np.arange(y0, y1), px)
            Y = np.arange(y0, y1)[:, None] - y0 + warp[sl]; X = np.arange(ww)[None, :] + warp.T[sl]
            q = np.stack(np.broadcast_arrays(np.abs(X - ww / 2) - ww / 2 + gap + rnd, np.abs(Y - hh / 2) - hh / 2 + gap + rnd))
            d = np.linalg.norm(np.maximum(q, 0), axis=0) + np.minimum(q.max(0), 0) - rnd
            m = np.clip(-d / 5, 0, 1); ed = 1 - np.exp(-np.clip(-d, 0, None) / (rnd * .55))
            c, g, nm = S[r.integers(len(S))]; oy, ox = r.integers(0, N, 2)
            iy = (np.arange(hh) + oy) % N; ix = (np.arange(ww) + ox) % N; cc = c[np.ix_(iy, ix)]; gg = g[np.ix_(iy, ix)]; k = gg / (gg.mean() + 1e-4)
            col = (tone[r.integers(len(tone))] * r.uniform(.78, 1.2)) * (np.clip(k, .3, 2.1) ** contrast)[..., None]
            col = col * .86 + .14 * cc * lum(col)[..., None] / (gg[..., None] + .08)
            col *= (.72 + .28 * ed)[..., None]; hgt = ed * .75 + (k - 1) * .1 + r.uniform(-hvar, hvar) * .5 + slope * (Y / hh - .5)
            tx, ty = r.uniform(-.05, .05, 2); hgt = hgt + tx * (X / ww - .5) * 3 + ty * (Y / hh - .5) * 3
            alb[sl] = alb[sl] * (1 - m[..., None]) + col * m[..., None]; H[sl] = hgt * m + (1 - m) * -.6
            v = nm[np.ix_(iy, ix)].copy(); v[..., 0] *= m; v[..., 1] *= m; NR[sl] = v; R[sl] = (.93 - .16 * np.clip(k - .8, 0, 1)) * m + .97 * (1 - m)
            x0 += ww
    H = H + .25 * (noise(N, 128, seed + 5, 4) - .5); st = noise(N, 8, seed + 7, 6); alb *= (.72 + .56 * st)[..., None]
    a = aoof(H, 10, .8); n = blend(normal(nd.gaussian_filter(H, 1.1, mode='wrap'), 5.5), NR, .8)
    save(name, alb * (.55 + .45 * a)[..., None], n, a, R, np.clip(H * .4 + .5, 0, 1))
T = lambda *a: np.array(a, np.float32)
def snow():
    c = L('Snow004_2K-JPG/Snow004_2K_Color.jpg'); n = L('Snow004_2K-JPG/Snow004_2K_Normal.jpg') * 2 - 1; h = lum(L('Snow004_2K-JPG/Snow004_2K_Displacement.jpg')); r = lum(L('Snow004_2K-JPG/Snow004_2K_Roughness.jpg'))
    g = noise(2048, 512, 4, 3, .8); n = blend(n, normal(g, 1.3)); n = blend(n, normal(noise(2048, 32, 8, 4), 7))
    save('snow', (c * .9 + .06) * (.9 + .14 * g)[..., None] * T(.97, .985, 1), n, aoof(h, 20, 1.2), np.clip(r * .6 + .32 - .25 * (g > .72), .25, 1), h)
def wood():
    d = L('brown_planks_04_2k_jpg/brown_planks_04_diff_2k.jpg'); n = L('brown_planks_04_2k_jpg/brown_planks_04_nor_2k.jpg') * 2 - 1; r = lum(L('brown_planks_04_2k_jpg/brown_planks_04_rough_2k.jpg')); a = lum(L('brown_planks_04_2k_jpg/brown_planks_04_ao_2k.jpg'))
    save('wood', d * T(.42, .36, .33), n, a, r, a, 1024)
def copper():
    n = L('Metal035_2K-JPG/Metal035_2K_Normal.jpg') * 2 - 1; r = lum(L('Metal035_2K-JPG/Metal035_2K_Roughness.jpg')); x = noise(2048, 8, 2, 7, .62); v = np.repeat(noise(2048, 256, 5, 2)[:1], 2048, 0); s = np.clip((x * .7 + v * .4 - .42) * 5, 0, 1)[..., None]
    col = T(.10, .075, .055) * (1 - s) + T(.20, .36, .31) * (.7 + .6 * noise(2048, 32, 7, 6))[..., None] * s
    seam = np.zeros((2048, 2048), np.float32); seam[:, ::512] = 1; seam = nd.gaussian_filter(np.roll(seam, 9, 1) + seam, 4, mode='wrap') * 9
    save('copper', col, blend(n, normal(seam + s[..., 0] * .3 + .3 * noise(2048, 128, 3, 4), 2)), np.ones((2048, 2048)), np.clip(.45 + .45 * s[..., 0] + .15 * (r - .5), 0, 1), 1 - s[..., 0], 1024)
def iron():
    n = L('Metal035_2K-JPG/Metal035_2K_Normal.jpg') * 2 - 1; x = noise(2048, 16, 12, 7, .65); s = np.clip((x - .5) * 7, 0, 1)[..., None]
    save('iron', T(.055, .058, .062) * (1 - s) + T(.16, .075, .04) * (.6 + .8 * noise(2048, 64, 17, 5))[..., None] * s, blend(n, normal(s[..., 0] * .5 + noise(2048, 128, 13, 4) * .5, 2)), np.ones((2048, 2048)), .42 + .5 * s[..., 0], 1 - s[..., 0], 1024)
def rock():
    c = L('mossy_rock_2k_jpg/mossy_rock_diff_2k.jpg'); g = lum(c)[..., None]; n = L('mossy_rock_2k_jpg/mossy_rock_nor_2k.jpg') * 2 - 1; r = lum(L('mossy_rock_2k_jpg/mossy_rock_rough_2k.jpg'))
    save('rock', (g * .85 + c * .15) * T(.62, .62, .66), blend(n, normal(noise(2048, 16, 21, 7, .6), 9)), aoof(g[..., 0], 12, 1), r, g[..., 0], 1024)
def sky():
    im = np.asarray(Image.open(f'{A}/backstops/winter_lake_01.jpg').convert('RGB'), np.float32) / 255; lin = im ** 2.2; y = lum(lin)[..., None]
    c = (y * .72 + lin * .28) * T(.62, .80, 1.12); c = c ** 1.5 * .5; np.save(f'{OUT}/sky_lin.npy', c.astype(np.float16)); i = np.unravel_index(nd.gaussian_filter(y[..., 0], 12).argmax(), y.shape[:2]); print('sky', im.shape, 'moon uv', i[1] / im.shape[1], i[0] / im.shape[0])
if __name__ == '__main__':
    grey = (T(.30, .285, .262), T(.255, .245, .23), T(.34, .315, .28), T(.215, .21, .205)); slate = (T(.075, .082, .095), T(.095, .098, .105), T(.06, .066, .078))
    with ProcessPoolExecutor(4) as ex:
        f = [ex.submit(cells, 'ashlar', 9, 1.15, 2.6, 3, 5, 9, grey), ex.submit(cells, 'slate', 14, .8, .8, 5, 2, 3, slate, 1.5, .5, .15, .8), ex.submit(cells, 'cobble', 15, .8, 1.35, 7, 6, 26, tuple(g * .7 for g in grey), 0, .5, .3), ex.submit(cells, 'trim', 3, 2.2, 3.4, 11, 3, 7, tuple(g * 1.12 for g in grey[:3]), 0, .5, .05, .7), *[ex.submit(x) for x in (snow, wood, copper, iron, rock, sky)]]
        [x.result() for x in f]
