"""Adds aerial haze by depth, tone-encodes the panorama: sqrt(linear/4), 8-bit."""
import sys, OpenEXR, numpy as np; from PIL import Image
S = '/tmp/claude-0/s/482978494560/scratchpad'
C = {(p.name() or '') + '.' + n: ch.pixels for p in OpenEXR.File(S + '/b/pano.exr').parts for n, ch in p.channels.items()}
def pick(key, suf): return next((v for n, v in C.items() if key in n and n.endswith(suf)), None)
c = pick('Combined', ('Combined', 'RGBA')); c = c[..., :3] if c is not None else np.stack([pick('Combined', '.' + q) for q in 'RGB'], -1); c = c.astype(np.float32)
z = pick('Depth', ('Z', 'V', 'Depth')).squeeze().astype(np.float32)
h, w = z.shape; el = (.5 - np.arange(h) / h) * np.pi; hor = c[int(h * .44):int(h * .47)].mean(0); hor = np.stack([np.convolve(np.pad(hor[:, i], w // 8, mode='wrap'), np.ones(w // 8) / (w // 8), 'same')[w // 8:-(w // 8)] for i in range(3)], -1)
sky = z > 8000; fog = 1 - np.exp(-np.clip(z, 0, 8000) / 900); fog[sky] = 0; fc = hor[None] * .85 + np.array([.010, .016, .026]); c = c * (1 - fog[..., None]) + fc * fog[..., None]; g = np.exp(-np.abs(el - .02) * 9)[:, None, None] * sky[..., None] * .75; c = c * (1 - g) + fc * g
np.save(S + '/b/pano.npy', c.astype(np.float16)); e = np.sqrt(np.clip(c / 4, 0, 1)); Image.fromarray((e * 255 + .5).astype(np.uint8)).save(sys.argv[1], quality=91); Image.fromarray((np.clip(c * 3, 0, 1)**(1 / 2.2) * 255).astype(np.uint8)).resize((1600, 800)).save(S + '/pano_view.jpg')
