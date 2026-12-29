"""Collects baked assets into public/, makes the light variants and the size manifest. pack.py <scratch>"""
import sys, os, json, glob, shutil, numpy as np; from PIL import Image; from scipy import ndimage as nd
S = sys.argv[1]; P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public'); T = P + '/tex/'; Image.MAX_IMAGE_PIXELS = None; MX = 6.
f = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
def light(i, n, w, q): i.resize((w, w * i.height // i.width), Image.LANCZOS).save(T + n + '_m.jpg', quality=q)
want = set(sys.argv[2:])
if 'lm' in want:
    N = 4096 if os.path.exists(S + '/b/amb_4096.npy') else 512; a = np.zeros((N, N, 3), 'f4')
    for s in ('gi', 'amb'):
        b = np.load(f'{S}/b/{s}_{N}.npy').astype('f4'); m = b[..., 3:] if b.shape[-1] == 4 else np.ones_like(b[..., :1]); b = b[..., :3]; med = nd.median_filter(b.mean(-1), 3)[..., None]; b *= np.minimum(1, (med * 1.6 + 2e-3) / np.maximum(b.mean(-1, keepdims=True), 1e-6)); L = np.log(b + .004)
        if N > 512:  # edge-preserving clean-up of path-tracing grain, in log space
            for sg, r in ((1.2, .5), (1.6, .3)):
                acc = np.zeros_like(L); W = np.zeros((*L.shape[:2], 1), 'f4'); g = L.mean(-1, keepdims=True)
                for dy in range(-2, 3):
                    for dx in range(-2, 3): q = np.roll(L, (dy, dx), (0, 1)); w = np.exp(-(dx * dx + dy * dy) / (2 * sg * sg) - (q.mean(-1, keepdims=True) - g)**2 / (2 * r * r)); acc += q * w; W += w
                L = acc / W
        a += np.exp(L) - .004
    a = np.maximum(a, 0); print('lm', N, 'pct', np.percentile(a, [50, 90, 99, 99.9])); i = f(np.sqrt(a / MX)); i.save(T + 'lm.jpg', quality=93, subsampling=0); light(i, 'lm', 2048 if N > 2048 else N, 92)
if 'mask' in want:
    N = 4096; a = np.load(f'{S}/b/mask_{N}.npy').astype('f4')[..., :3]; a = np.stack([nd.gaussian_filter(nd.median_filter(a[..., k], 3), .7) for k in range(3)], -1); i = f(a); i.save(T + 'mask.jpg', quality=84, subsampling=0); light(i, 'mask', 2048, 88)
if 'tex' in want:
    for p in sorted(glob.glob(S + '/tex/*.jpg')): n = os.path.basename(p)[:-4]; i = Image.open(p); (i.save(T + n + '.jpg', quality=80 if n == 'snow_n' else 88, subsampling=0 if n.endswith('_n') else 2)); light(i, n, i.width // 2, 86)
if 'dragon' in want:
    for p in sorted(glob.glob(S + '/dg2/*.jpg')): n = os.path.basename(p)[:-4]; i = Image.open(p); shutil.copy(p, T); light(i, n, i.width // 2, 88)
    for p in glob.glob(S + '/dg2/*.fbm'): shutil.copy(p, P + '/m/')
F = {q[len(P) + 1:]: os.path.getsize(q) for d in ('tex', 'm') for q in sorted(glob.glob(f'{P}/{d}/*')) if not q.endswith('.jpg1')}
open(P + '/js/files.js', 'w').write('/* byte sizes for the loading bar; written by tools/pack.py */\nconst FILES = ' + json.dumps(F, indent=0) + ';\n'); print(len(F), 'files', round(sum(F.values()) / 1e6, 1), 'MB')
