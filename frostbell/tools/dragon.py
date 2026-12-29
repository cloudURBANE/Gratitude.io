"""Sculpts, skins and bakes a dragon. +Y forward, +Z up. Usage: dragon.py sky|dread outdir [texsize]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix, noise
from skimage.measure import marching_cubes
V_, OUT, TS = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2048
DR = V_ == 'dread'; r = random.Random(71 if DR else 7); F = np.float32; B = 1.22 if DR else 1.
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---------------------------------------------------------------- signed distance sculpt (half space, mirrored)
P = []
def rc(a, b, ra, rb, k=.25, sq=(1, 1, 1), op=1): P.append((np.array(a, F), np.array(b, F), ra, rb, k, np.array(sq, F), op))
def chain(pts, k=.25, sq=(1, 1, 1)):
    for (a, ra), (b, rb) in zip(pts, pts[1:]): rc(a, b, ra, rb, k, sq)
chain([((0, 3.0, .15), 1.32*B), ((0, 1.2, -.12), 1.34*B), ((0, -1.4, -.02), 1.02*B), ((0, -3.8, .12), .92*B)], .5, (1.12, 1, 1))
chain([((0, -3.8, .12), .9*B), ((0, -6, .1), .62*B), ((0, -8.6, 0), .42*B), ((0, -11.4, -.05), .25*B), ((0, -14.2, -.1), .06)], .3)
chain([((0, 3., .5), 1.12*B), ((0, 4.6, 1.15), .78*B), ((0, 6.2, 1.62), .58*B), ((0, 7.6, 1.82), .5*B), ((0, 8.5, 1.86), .46)], .4, (1.12, 1, .95))
for s in ((.42, 5., 1.0, .42, 6.4, 1.45, .28), (.34, 6.2, 1.42, .3, 7.8, 1.66, .24)): rc(s[:3], s[3:6], s[6]*B, s[6]*.7*B, .22)     # neck straps
rc((.0, 3.7, -.75), (0, .6, -1.42), .42*B, .3, .3); rc((.75, 3.1, -.35), (.5, .4, -.9), .62*B, .35, .3)                                 # keel, pectorals
rc((.85, 2.7, .95), (.5, .3, .9), .5*B, .28, .3); rc((.6, -.3, .55), (.6, -3.5, .55), .42*B, .4, .35)                                   # shoulder blade, back
for i in range(7): y = 1.6 - i * .42; rc((1.18*B, y, .15), (.8, y - .3, -.95), .1, .07, .13)                                             # ribs under hide
# legs
def leg(p, rad, paw, ts, m):
    chain(list(zip(p, rad)), .22); 
    for a, b, q in m: rc(a, b, q, q * .55, .22)
    for t in ts:
        a = np.array(paw); d = np.array((math.sin(t) * .5, math.cos(t) * .62, -.12)); k = a + d * .75 + np.array((0, 0, .16)); e = a + d * 1.35 + np.array((0, 0, -.1)); rc(a, k, .15*B, .125*B, .08); rc(k, e, .13*B, .095*B, .05); TOES.append((e, d))
TOES = []
leg([(.82, -3.5, -.2), (1.32, -2.35, -1.75), (1.38, -4.05, -3.05), (1.38, -3.55, -4.02)], [.78*B, .44*B, .235*B, .2*B], (1.38, -3.5, -4.08), (-.55, -.12, .3, .75), [((1., -3.3, -.4), (1.45, -2.7, -1.5), .55*B), ((1.36, -2.7, -1.9), (1.4, -3.7, -2.7), .33*B)])
leg([(1.02, 2.75, -.4), (1.42, 1.75, -1.85), (1.42, 2.75, -3.25), (1.42, 2.95, -4.0)], [.62*B, .38*B, .23*B, .2*B], (1.42, 3.0, -4.08), (-.5, -.1, .3, .75), [((1.15, 2.6, -.6), (1.45, 2.1, -1.6), .46*B), ((1.42, 1.95, -2.0), (1.42, 2.6, -2.9), .3*B)])
rc((1.0, 2.7, .75), (2.2, 2.2, 1.05), .52*B, .36*B, .3)                                                                                  # wing root
# head: long skull, heavy brow, hooked upper beak
rc((0, 8.45, 1.95), (0, 9.15, 2.02), .50, .44, .22, (1, 1, .92)); rc((0, 9.1, 1.98), (0, 10.55, 1.72), .37, .2, .14, (1.02, 1, .82)); rc((0, 9.4, 2.12), (0, 10.5, 1.92), .2, .13, .1)
rc((.17, 10.3, 1.74), (.13, 10.72, 1.66), .17, .14, .1); rc((0, 10.72, 1.68), (0, 10.86, 1.5), .13, .05, .07)
rc((.3, 9.0, 2.24), (.35, 9.5, 2.13), .15, .1, .08); rc((.36, 9.5, 2.13), (.22, 9.95, 2.0), .1, .05, .07); rc((.4, 8.55, 1.75), (.3, 9.4, 1.72), .26, .13, .12)   # brow, cheek
rc((.3, 9.5, 1.68), (.2, 10.6, 1.58), .085, .07, .06); rc((.45, 8.45, 2.05), (.5, 8.2, 2.1), .16, .1, .1)
rc((.2, 8.7, 2.3), (.24, 9.3, 2.27), .14, .1, .07); rc((.34, 9.12, 2.2), (.43, 9.52, 2.1), .11, .07, .04); rc((.13, 9.75, 2.06), (.11, 10.45, 1.95), .07, .055, .05); rc((.33, 9.75, 1.86), (.2, 10.5, 1.78), .06, .04, .05); rc((.47, 8.75, 1.62), (.36, 9.2, 1.62), .15, .08, .08); rc((.4, 9.62, 1.84), (.33, 9.2, 1.78), .06, .07, .05)
rc((.36, 9.36, 1.99), (.42, 9.42, 1.99), .115, .1, .05, (1, 1, 1), -1); rc((.16, 10.62, 1.8), (.24, 10.7, 1.8), .045, .03, .03, (1, 1, 1), -1)            # eye socket, nostril
def field(prims, lo, hi, h, warp=True):
    ax = [np.arange(lo[i], hi[i] + h, h, dtype=F) for i in range(3)]; D = np.full([len(a) for a in ax], 1., F)
    for a, b, ra, rb, k, sq, op in prims:
        m = max(ra, rb) * max(1 / sq.min(), 1) + k + 3 * h; l, u = np.minimum(a, b) - m, np.maximum(a, b) + m; ix = [slice(max(0, int((l[i] - lo[i]) / h)), max(0, int((u[i] - lo[i]) / h) + 2)) for i in range(3)]; g = np.meshgrid(*[ax[i][ix[i]] for i in range(3)], indexing='ij', sparse=True)
        if min(x.size for x in g) == 0: continue
        def ev(sx):
            ba = (b - a) / sq; ba = ba * np.array((sx, 1, 1), F); q = [(g[i] - a[i] * (sx if i == 0 else 1)) / sq[i] for i in range(3)]; t = np.clip(sum(q[i] * ba[i] for i in range(3)) / max(1e-6, float(ba @ ba)), 0, 1); return np.sqrt(sum((q[i] - t * ba[i])**2 for i in range(3))) - (ra + (rb - ra) * t)
        d = ev(1.) if (a[0] == 0 and b[0] == 0) else np.minimum(ev(1.), ev(-1.)); s = D[tuple(ix)]
        if op > 0: e = np.clip(.5 + .5 * (s - d) / k, 0, 1); D[tuple(ix)] = s * (1 - e) + d * e - k * e * (1 - e)
        else: e = np.clip(.5 - .5 * (s + d) / k, 0, 1); D[tuple(ix)] = s * (1 - e) - d * e + k * e * (1 - e)
    return D, ax
def mesh(prims, lo, hi, h, tris, name):
    D, ax = field(prims, lo, hi, h); v, f, _, _ = marching_cubes(D, 0, spacing=(h,) * 3); v += np.array(lo, F); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True); bm.to_mesh(me); bm.free()
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, tris / len(me.polygons)); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = m2
    for x in m2.vertices:
        if x.co.x < .012: x.co.x = 0
    m2.polygons.foreach_set('use_smooth', [True] * len(m2.polygons)); m2['part'] = name; return o
body = [p for p in P]; H1 = .034; OB = []
OB.append(mesh(body, (-.1, -14.6, -4.6), (2.6, 8.3, 2.9), .045, 17000, 'body')); hd = mesh(body, (-.05, 8.15, 1.0), (.9, 11.1, 2.8), .017, 9000, 'head'); OB.append(hd)
J = []; P = J; rc((.36, 8.75, 1.55), (.22, 9.8, 1.30), .14, .105, .1); rc((.22, 9.8, 1.30), (.05, 10.62, 1.33), .11, .09, .09); rc((0, 9.3, 1.32), (0, 10.5, 1.28), .17, .1, .12, (1.3, 1, .6)); rc((0, 10.62, 1.26), (0, 10.5, 1.1), .06, .02, .05); rc((.36, 8.8, 1.6), (.3, 9.1, 1.42), .2, .13, .1)
OB.append(mesh(J, (-.05, 8.4, .9), (.8, 11., 2.), .017, 3600, 'jaw'))
# ---------------------------------------------------------------- keratin: horns, dorsal crest, claws, teeth
def horn(pts, rad, sq=1., n=8, seg=7, ridg=.0, m='horn', side=None):
    bm = bmesh.new(); pv = None; pts = [Vector(p) for p in pts]; L = len(pts) - 1
    def at(t): x = t * L; i = min(int(x), L - 1); u = x - i; a = pts[max(i-1, 0)]; b, c = pts[i], pts[i+1]; d = pts[min(i+2, L)]; return .5 * ((2*b) + (c-a)*u + (2*a-5*b+4*c-d)*u*u + (3*b-a-3*c+d)*u**3)
    for q in range(seg + 1):
        t = q / seg; c = at(t); T = (at(min(1, t + .02)) - at(max(0, t - .02))).normalized(); s = Vector(side) if side else T.cross(Vector((0, 0, 1))) ; s = (s - T * s.dot(T)).normalized() if s.length > 1e-4 else Vector((1, 0, 0)); u = s.cross(T); R = rad * (1 - t)**.8 * (1 + ridg * (q % 2)) + .004
        ring = [bm.verts.new(c + s * math.cos(6.2832 * i / n) * R * sq + u * math.sin(6.2832 * i / n) * R) for i in range(n)]
        if pv: [bm.faces.new((pv[i], pv[(i+1) % n], ring[(i+1) % n], ring[i])) for i in range(n)]
        pv = ring
    bm.faces.new(pv); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(m); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(m, me); sc.collection.objects.link(o); return o
HN, TH, TJ, CL, CR = [], [], [], [], []
HN.append(horn([(.3, 8.75, 2.3), (.5, 8.1, 2.62), (.62, 7.3, 2.72), (.6, 6.5, 2.98)], .165, 1, 10, 16, .1)); HN.append(horn([(.44, 8.6, 2.12), (.72, 8.1, 2.25), (.88, 7.6, 2.2)], .1, 1, 8, 9, .1)); HN.append(horn([(.5, 8.5, 1.85), (.78, 8.1, 1.82), (.95, 7.7, 1.68)], .085, 1, 8, 8, .1)); HN.append(horn([(.44, 8.6, 1.55), (.66, 8.25, 1.4), (.78, 7.95, 1.2)], .07))
for i in range(5): HN.append(horn([(.33 - .02 * i, 9.05 + i * .13, 2.36 - i * .035), (.38 - .02 * i, 8.95 + i * .13, 2.5 - i * .04), (.4 - .02 * i, 8.8 + i * .13, 2.56 - i * .045)], .05 - i * .005, 1, 6, 4))
for i in range(4): HN.append(horn([(0, 9.3 + i * .27, 2.27 - i * .055), (0, 9.2 + i * .27, 2.37 - i * .06), (0, 9.08 + i * .27, 2.4 - i * .06)], .05, .5, 6, 4))
sp = [((0, 8.4, 2.35), .5), ((0, 7.2, 2.28), .6), ((0, 5.8, 2.1), .72), ((0, 4.4, 1.85), .95), ((0, 2.8, 1.5), 1.05), ((0, .8, 1.25), .95), ((0, -1.6, 1.02), .82), ((0, -4, 1.0), .7), ((0, -7, .55), .55), ((0, -10, .22), .4), ((0, -13.4, 0.02), .3)]; N_ = 46
for i in range(N_):
    x = i / (N_ - 1) * (len(sp) - 1); k = min(int(x), len(sp) - 2); u = x - k; p = Vector(sp[k][0]).lerp(Vector(sp[k+1][0]), u); h = (sp[k][1] + (sp[k+1][1] - sp[k][1]) * u) * r.uniform(.65, 1.15) * (1.25 if DR else 1.); p.z += (B - 1) * .9 * (1 if -5 < p.y < 5 else .3)
    CR.append(horn([p + Vector((0, .1, -.22)), p + Vector((0, -.12, h * .45)), p + Vector((0, -.12 - h * .75, h * .95))], .13 + h * .13, .32, 8, 6, .07, 'horn', (1, 0, 0)))
    if i % 2 == 0 and -9 < p.y < 7.5: w = (.42 + .3 * max(0, 1 - abs(p.y - 1) / 5)) * B; CR.append(horn([p + Vector((w, .1, -.3)), p + Vector((w * 1.3, -.1, .05)), p + Vector((w * 1.5, -.15 - h * .5, h * .25))], .1 + h * .06, .5, 6, 5, .05))
for e, d in TOES: d = Vector(d).normalized(); e = Vector(e); CL.append(horn([e - d * .06, e + d * .2 + Vector((0, 0, .04)), e + d * .42 + Vector((0, 0, -.16))], .085 * B, .8, 7, 6))
for i in range(17):
    y = 9.35 + i * .083; t = i / 16; x = .315 - .19 * t - (.05 if i > 14 else 0); z = 1.62 - .06 * t; l = (.1 + .13 * abs(math.sin(i * 1.9)) + (.1 if i in (13, 14, 4) else 0)); TH.append(horn([(x, y, z + .05), (x + .02, y, z - l * .5), (x - .01, y - .05, z - l)], .032 + l * .06, .75, 6, 4))
    if i < 15: x2 = .25 - .16 * t; z2 = 1.38; l *= .85; TJ.append(horn([(x2, y - .03, z2 - .03), (x2 + .025, y - .03, z2 + l * .5), (x2, y - .08, z2 + l)], .03 + l * .055, .75, 6, 4))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=.098); me = bpy.data.meshes.new('eye'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); EY = bpy.data.objects.new('eye', me); sc.collection.objects.link(EY); EY.location = (.315, 9.37, 1.99)
TG = horn([(0, 8.9, 1.36), (0, 9.6, 1.42), (0, 10.1, 1.46), (0, 10.45, 1.42)], .13, 1.6, 8, 8, 0, 'tongue', (1, 0, 0))
# ---------------------------------------------------------------- wing
WR = Vector((7.7, 3.7, 1.35)); EL = Vector((4.0, .9, 1.15)); SH = Vector((1.5, 2.5, .95)); K = 1.14 if DR else 1.
fing = [[WR, WR + Vector((5.4, .55, .1)), Vector((18.9, 1.5, .9))], [WR, WR + Vector((4.4, -3.3, .1)), Vector((14.9, -4.7, .75))], [WR, WR + Vector((2.2, -4.7, .05)), Vector((10.6, -6.6, .6))], [WR, WR + Vector((-.4, -4.4, 0)), Vector((6.5, -6.3, .5))]]
hip = Vector((.85, -4.2, .3))
def bez(p, t): return p[0].lerp(p[1], t * 2) if t < .5 else p[1].lerp(p[2], t * 2 - 1)
def curve(p, t): a, b, c = p; q = b * 2 - (a + c) * .5; return a * (1-t)**2 + q * 2*t*(1-t) + c * t*t
def tube(f, rad, n, seg, m): 
    bm = bmesh.new(); pv = None
    for q in range(seg + 1):
        t = q / seg; c = f(t); T = (f(min(1, t + .01)) - f(max(0, t - .01))).normalized(); s = T.cross(Vector((0, 0, 1))).normalized(); u = s.cross(T); R = rad(t); g = [bm.verts.new(c + s * math.cos(6.2832 * i / n) * R * .85 + u * math.sin(6.2832 * i / n) * R) for i in range(n)]
        if pv: [bm.faces.new((pv[i], pv[(i+1) % n], g[(i+1) % n], g[i])) for i in range(n)]
        pv = g
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(m); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(m, me); sc.collection.objects.link(o); return o
bump = lambda t, c, w: math.exp(-((t - c) / w)**2)
WB = [tube(lambda t: SH.lerp(EL, t), lambda t: B * (.46 - .17 * t + .1 * bump(t, .35, .22) + .06 * bump(t, 1, .08)), 14, 14, 'arm'), tube(lambda t: EL.lerp(WR, t) + Vector((0, .0, .1 * math.sin(t * 3.14))), lambda t: B * (.30 - .12 * t + .09 * bump(t, .22, .18) + .07 * bump(t, 1, .07) + .05 * bump(t, 0, .06)), 14, 18, 'arm')]
for i, p in enumerate(fing): WB.append(tube(lambda t, p=p: curve(p, t), lambda t, i=i: B * ((.155 - .015 * i) * (1 - t)**.75 + .018 + .035 * bump(t, .5, .035) + .05 * bump(t, .0, .05)), 8, 26, 'arm'))
CL.append(horn([WR + Vector((-.05, .1, 0)), WR + Vector((.15, .75, .15)), WR + Vector((.5, 1.25, -.15))], .13, .8, 8, 8)); CL += [horn([curve(p, .985), curve(p, 1) + (curve(p, 1) - curve(p, .95)) * .5, curve(p, 1) + (curve(p, 1) - curve(p, .95)) * .9 + Vector((0, -.12, 0))], .05, .8, 6, 4) for p in fing]
def panel(A, C, sc_, sag, nu=16, nv=26, tear=.0, seed=0):
    """Membrane stretched between two edge curves with a scalloped, tattered free edge."""
    bm = bmesh.new(); g = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; a, c = A(v), C(v); s = math.sin(u * math.pi); vv = v * (1 - sc_ * s * v**2 - tear * max(0, noise.noise((u * 9 + seed, 2.3, 1))) * v**8 * 2.2); a, c = A(vv), C(vv); p = a.lerp(c, u); p.z -= sag * s * (.35 + v) ; p.z += .05 * noise.noise((p.x * 1.3, p.y * 1.3, 2)) * s; g.append(bm.verts.new(p))
    for j in range(nv):
        for i in range(nu): bm.faces.new((g[j*(nu+1)+i], g[j*(nu+1)+i+1], g[(j+1)*(nu+1)+i+1], g[(j+1)*(nu+1)+i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new('mem'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new('mem', me); sc.collection.objects.link(o); return o
f = [lambda t, p=p: curve(p, t) for p in fing]; side = lambda t: SH.lerp(Vector((1.0, 1.0, .75)), min(1, t * 3)).lerp(hip, max(0, t - .1) / .9); el = lambda t: EL.lerp(WR, 1 - t) if False else EL + (Vector((4.1, -5.2, .45)) - EL) * t
MB = [panel(f[0], f[1], .24, .5, tear=.35, seed=1), panel(f[1], f[2], .22, .45, tear=.3, seed=2), panel(f[2], f[3], .2, .4, tear=.35, seed=3)]
arm = lambda t: WR.lerp(EL, t); MB.append(panel(lambda t: WR.lerp(f[3](t), 1) if False else f[3](t), lambda t: EL.lerp(Vector((3.6, -5.0, .45)), t), .12, .4, tear=.3, seed=4)); MB.append(panel(lambda t: EL.lerp(Vector((3.6, -5.0, .45)), t), side, .12, .3, tear=.2, seed=5)); MB.append(panel(lambda t: SH.lerp(Vector((3.9, 3.2, 1.1)), t).lerp(EL, 0) if False else SH.lerp(WR, t), lambda t: SH.lerp(EL, min(1, t * 1.75)) if t < .571 else EL.lerp(WR, (t - .571) / .429), .0, .06, 8, 22))
# ---------------------------------------------------------------- skeleton + weights
BN = {}
def bone(n, a, b, p, w=.4): BN[n] = (Vector(a), Vector(b), p, w)
bone('hips', (0, -3.8, .1), (0, -1.6, .05), None, 1.); bone('spine', (0, -1.6, .05), (0, .8, 0), 'hips', 1.); bone('chest', (0, .8, 0), (0, 3.2, .4), 'spine', 1.)
q = [(0, 3.2, .4), (0, 4.6, 1.15), (0, 6.0, 1.58), (0, 7.3, 1.79), (0, 8.45, 1.88)]
for i in range(4): bone(f'neck{i+1}', q[i], q[i+1], f'neck{i}' if i else 'chest', .6)
bone('head', q[4], (0, 10.6, 1.75), 'neck4'); bone('jaw', (0, 8.75, 1.6), (0, 10.6, 1.3), 'head')
q = [(0, -3.8, .1), (0, -5.6, .1), (0, -7.4, .05), (0, -9.2, 0), (0, -11, -.05), (0, -12.7, -.08), (0, -14.2, -.1)]
for i in range(6): bone(f'tail{i+1}', q[i], q[i+1], f'tail{i}' if i else 'hips', .45)
for s, x in (('L', 1), ('R', -1)):
    m = lambda v: (v[0] * x, v[1], v[2]); bone('arm' + s, m(SH), m(EL), 'chest'); bone('fore' + s, m(EL), m(WR), 'arm' + s)
    for i, p in enumerate(fing): bone(f'f{i}a{s}', m(p[0]), m(curve(p, .5)), 'fore' + s); bone(f'f{i}b{s}', m(curve(p, .5)), m(p[2]), f'f{i}a{s}')
    bone('thigh' + s, m((.82, -3.5, -.2)), m((1.32, -2.35, -1.75)), 'hips'); bone('shin' + s, m((1.32, -2.35, -1.75)), m((1.38, -4.05, -3.05)), 'thigh' + s); bone('foot' + s, m((1.38, -4.05, -3.05)), m((1.38, -3., -4.1)), 'shin' + s)
    bone('uarm' + s, m((1.02, 2.75, -.4)), m((1.42, 1.75, -1.85)), 'chest'); bone('larm' + s, m((1.42, 1.75, -1.85)), m((1.42, 2.75, -3.25)), 'uarm' + s); bone('hand' + s, m((1.42, 2.75, -3.25)), m((1.42, 3.6, -4.1)), 'larm' + s)
AX = ['hips', 'spine', 'chest'] + [f'neck{i}' for i in (1, 2, 3, 4)] + [f'tail{i}' for i in range(1, 7)]; LG = ['thigh', 'shin', 'foot', 'uarm', 'larm', 'hand']; WG = ['arm', 'fore'] + [f'f{i}{c}' for i in range(4) for c in 'ab']
def weights(v, names, soft):
    D = []
    for n in names: a, b, _, w = BN[n]; a, b = np.array(a), np.array(b); d = b - a; t = np.clip(((v - a) @ d) / (d @ d), 0, 1); D.append(np.linalg.norm(v - a - t[:, None] * d, axis=1) - (0 if soft else 0))
    D = np.array(D).T; W = np.exp(-(D - D.min(1, keepdims=True)) / (soft if soft else .12)); i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w[w < .02] = 0; return i, w / w.sum(1, keepdims=True)
def skin(o, names, soft):
    v = np.array([o.matrix_world @ x.co for x in o.data.vertices]); i, w = weights(v, names, soft); gs = [o.vertex_groups.new(name=n) for n in names]
    for a in range(len(v)):
        for k in range(i.shape[1]):
            if w[a, k] > 0: gs[i[a, k]].add([a], float(w[a, k]), 'REPLACE')
bpy.context.view_layer.update(); skin(OB[0], AX + [x + 'L' for x in LG] + ['armL'], .30); skin(OB[1], ['head', 'neck4'], .001)
g = OB[1]
for v in g.data.vertices:
    t = max(0, min(1, (v.co.y - 8.15) / .5)); g.vertex_groups['head'].add([v.index], t, 'REPLACE'); g.vertex_groups['neck4'].add([v.index], 1 - t, 'REPLACE')
for v in OB[0].data.vertices:
    if v.co.y > 7.9:
        for gr in OB[0].vertex_groups: gr.remove([v.index])
        OB[0].vertex_groups['neck4'].add([v.index], 1, 'REPLACE')
for o in [OB[2], TG] + TJ: skin(o, ['jaw'], 1)
for o in HN + TH + [EY]: skin(o, ['head'], 1)
for o in CR: skin(o, AX + ['head'], .25)
for o in CL: skin(o, [x + 'L' for x in LG] + [x + 'L' for x in WG], .1)
for o in WB[:2]: skin(o, ['armL', 'foreL', 'chest'], .18)
for i, o in enumerate(WB[2:]): skin(o, [f'f{i}aL', f'f{i}bL', 'foreL'], .25)
PN = [['f0', 'f1'], ['f1', 'f2'], ['f2', 'f3']]
for i, o in enumerate(MB):
    if i < 3: skin(o, [a + c + 'L' for a in PN[i] for c in 'ab'] , .55)
    elif i == 3: skin(o, ['f3aL', 'f3bL', 'armL', 'foreL'], .6)
    elif i == 4: skin(o, ['armL', 'hips', 'spine', 'chest'], .7)
    else: skin(o, ['armL', 'foreL', 'chest'], .3)
# ---------------------------------------------------------------- UVs, join halves, mirror
def sel(os):
    for x in bpy.context.view_layer.objects: x.select_set(False)
    for x in os: x.select_set(True)
    bpy.context.view_layer.objects.active = os[0]
def join(os, name): sel(os); bpy.ops.object.transform_apply(location=True, rotation=False, scale=False); bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name; return o
def part(o, k):
    a = o.data.attributes.new('kind', 'FLOAT', 'POINT'); a.data.foreach_set('value', [k] * len(o.data.vertices))
for o in OB: part(o, 0)
for o in HN + CR + CL: part(o, 1)
for o in TH + TJ: part(o, 2)
part(TG, 3); part(EY, 4)
for o in WB: part(o, 0)
for o in MB: part(o, 5)
BO = join(OB[:1] + CR + CL[:8], 'hide'); HE = join(OB[1:] + HN + TH + TJ + [TG, EY], 'head'); WI = join(WB + MB + CL[8:], 'wing'); ALL = (BO, HE, WI)
for o in ALL:
    sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, shape_method='AABB', margin_method='FRACTION', margin=.0016); bpy.ops.object.mode_set(mode='OBJECT')
# head gets more texels: scale is uniform, so detail comes from the shader's finer scales there
# ---------------------------------------------------------------- hide shader, baked
def hide(o):
    m = bpy.data.materials.new(o.name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; g = N.new('ShaderNodeNewGeometry'); tc = N.new('ShaderNodeTexCoord'); P0 = tc.outputs['Object']; ak = N.new('ShaderNodeAttribute'); ak.attribute_name = 'kind'; kd = ak.outputs['Fac']; xy = N.new('ShaderNodeSeparateXYZ'); L.new(P0, xy.inputs[0]); nz = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], nz.inputs[0])
    def M(op, a, c=0., e=0., cl=False):
        q = N.new('ShaderNodeMath'); q.operation = op; q.use_clamp = cl
        for i, v in enumerate((a, c, e)): (q.inputs[i].__setattr__('default_value', v) if isinstance(v, (int, float)) else L.new(v, q.inputs[i]))
        return q.outputs[0]
    def mix(f, a, c):
        q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; (q.inputs[0].__setattr__('default_value', f) if isinstance(f, (int, float)) else L.new(f, q.inputs[0]))
        for i, v in ((6, a), (7, c)): (q.inputs[i].__setattr__('default_value', (*v, 1)) if isinstance(v, tuple) else L.new(v, q.inputs[i]))
        return q.outputs[2]
    def scv(s): q = N.new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY'; L.new(P0, q.inputs[0]); q.inputs[1].default_value = s; return q.outputs[0]
    def noi(s, d=8, ro=.6): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = s; q.inputs['Detail'].default_value = d; q.inputs['Roughness'].default_value = ro; L.new(P0, q.inputs['Vector']); return q.outputs[0]
    def vor(s, feat='F1', rnd=.75):
        q = N.new('ShaderNodeTexVoronoi'); q.feature = feat; q.inputs['Scale'].default_value = 1; q.inputs['Randomness'].default_value = rnd; L.new(scv(s), q.inputs['Vector']); return q
    stp = lambda v, a, c: M('MULTIPLY', M('SUBTRACT', v, a), 1 / (c - a), cl=True); isk = lambda k: M('COMPARE', kd, float(k), .1)
    hdm = stp(xy.outputs[1], 7.4, 8.8); big, sml = vor((5.2, 4.0, 5.2)), vor((15, 12, 15)); be, se = vor((5.2, 4.0, 5.2), 'DISTANCE_TO_EDGE'), vor((15, 12, 15), 'DISTANCE_TO_EDGE'); tin = vor((26, 22, 26), 'DISTANCE_TO_EDGE')
    dome = lambda e, w: M('POWER', stp(e.outputs[0], 0, w), .5); h1 = M('ADD', M('MULTIPLY', dome(be, .34), 1.), M('MULTIPLY', dome(tin, .3), .22)); h2 = M('ADD', M('MULTIPLY', dome(se, .34), .5), M('MULTIPLY', noi(14), .3)); mixf = lambda f, a, c: M('ADD', M('MULTIPLY', a, M('SUBTRACT', 1., f)), M('MULTIPLY', c, f)); hs = mixf(hdm, h1, h2)
    bel = M('MULTIPLY', stp(nz.outputs[2], -.45, -.8), M('LESS_THAN', M('ABSOLUTE', xy.outputs[0]), .8 * B)); wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'; wv.wave_profile = 'SAW'; wv.inputs['Scale'].default_value = .85; wv.inputs['Distortion'].default_value = .4; L.new(P0, wv.inputs['Vector']); hs = mixf(bel, hs, M('MULTIPLY', wv.outputs[1], 1.4))
    big_n = noi(.55, 10); gra = noi(30, 6, .7); wr = M('MULTIPLY', noi(3.2, 10, .62), .9)
    # membrane: vessels branching off the fingers, stretched skin wrinkles
    vq = N.new('ShaderNodeTexVoronoi'); vq.feature = 'DISTANCE_TO_EDGE'; vq.inputs['Scale'].default_value = .95; wp = N.new('ShaderNodeVectorMath'); wp.operation = 'MULTIPLY_ADD'; nq = N.new('ShaderNodeTexNoise'); nq.inputs['Scale'].default_value = 1.3; nq.inputs['Detail'].default_value = 6; L.new(P0, nq.inputs['Vector']); L.new(nq.outputs[1], wp.inputs[0]); wp.inputs[1].default_value = (1.1, 1.1, 0); L.new(P0, wp.inputs[2]); L.new(wp.outputs[0], vq.inputs['Vector']); vei = M('SUBTRACT', 1., stp(vq.outputs[0], .0, .035)); v2 = N.new('ShaderNodeTexVoronoi'); v2.feature = 'DISTANCE_TO_EDGE'; v2.inputs['Scale'].default_value = 3.4; L.new(wp.outputs[0], v2.inputs['Vector']); vei = M('ADD', vei, M('MULTIPLY', M('SUBTRACT', 1., stp(v2.outputs[0], 0, .05)), .45), cl=True)
    hm = M('ADD', M('MULTIPLY', vei, .5), M('ADD', M('MULTIPLY', noi(4, 12, .7), .9), M('MULTIPLY', dome(tin, .3), .12)))
    st = N.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 1; st.inputs['Detail'].default_value = 8; L.new(scv((22, 5, 22)), st.inputs['Vector']); hh = M('MULTIPLY', st.outputs[0], .7)
    H = mixf(isk(0), mixf(isk(5), hh, hm), hs); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .034 if o.name == 'head' else .05; L.new(H, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    dk, md, lt = ((.018, .021, .026), (.055, .06, .068), (.16, .165, .17)) if DR else ((.028, .032, .038), (.085, .092, .10), (.22, .225, .225)); cr = big.outputs[1]; cs = N.new('ShaderNodeSeparateColor'); L.new(cr, cs.inputs[0]); cv = M('ADD', M('MULTIPLY', cs.outputs[0], .5), M('MULTIPLY', big_n, .8))
    skn = mix(stp(cv, .35, 1.), dk, md); skn = mix(M('MULTIPLY', bel, .8), skn, lt); skn = mix(M('MULTIPLY', stp(M('SUBTRACT', 1., hs), .35, .95), .8), skn, (.012, .011, .012)); scar = M('SUBTRACT', 1., stp(M('ABSOLUTE', M('SUBTRACT', noi(.8, 3), .5)), .0, .012)); skn = mix(M('MULTIPLY', scar, .6), skn, (.21, .13, .115))
    mem = mix(stp(noi(.5, 10), .3, .7), (.062, .040, .036), (.17, .098, .078)); mem = mix(M('MULTIPLY', vei, .75), mem, (.06, .018, .018)); mem = mix(M('MULTIPLY', gra, .35), mem, (.05, .04, .04)); hn = mix(st.outputs[0], (.035, .032, .032), (.36, .34, .30)); bone_ = mix(noi(9), (.30, .25, .17), (.62, .56, .43))
    col = mix(isk(1), skn, hn); col = mix(isk(2), col, bone_); col = mix(isk(3), col, (.16, .035, .035)); col = mix(isk(5), col, mem)
    # rime: collects on whatever faces the sky and in broken patches
    fr = M('ADD', M('MULTIPLY', nz.outputs[2], .85), M('MULTIPLY', M('SUBTRACT', noi(1.6, 12, .68), .5), 2.3)); fr = M('MULTIPLY', M('ADD', fr, M('MULTIPLY', M('SUBTRACT', gra, .5), .9)), 1.); fr = M('MULTIPLY', stp(fr, .55, 1.1), mixf(isk(5), .8, .28)); fr = M('MULTIPLY', fr, M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', kd, 3.)), 2.6)); fr = M('MULTIPLY', fr, M('SUBTRACT', 1., M('MAXIMUM', isk(3), M('MAXIMUM', isk(4), M('MULTIPLY', isk(2), .8))))); col = mix(fr, col, (.62, .70, .77))
    # eye: pale reflective silver, slit pupil
    ex = N.new('ShaderNodeVectorMath'); ex.operation = 'SUBTRACT'; L.new(P0, ex.inputs[0]); ex.inputs[1].default_value = (.413, 9.385, 1.99); es = N.new('ShaderNodeSeparateXYZ'); L.new(ex.outputs[0], es.inputs[0]); rr = N.new('ShaderNodeVectorMath'); rr.operation = 'LENGTH'; L.new(ex.outputs[0], rr.inputs[0]); iris = mix(stp(rr.outputs['Value'], .035, .062), mix(noi(60, 4), (.40, .47, .48), (.82, .88, .86)), (.05, .05, .055)); sl = M('ADD', M('MULTIPLY', M('ABSOLUTE', es.outputs[1]), 5.), M('ABSOLUTE', es.outputs[2])); iris = mix(M('LESS_THAN', sl, .05), iris, (.002, .002, .002)); col = mix(isk(4), col, iris)
    ro = mixf(isk(0), .55, M('ADD', .34, M('MULTIPLY', stp(M('SUBTRACT', 1., hs), .2, .9), .4))); ro = mixf(isk(5), ro, .52); ro = mixf(fr, ro, .8); ro = mixf(isk(4), ro, .04); ro = mixf(M('MAXIMUM', isk(2), isk(3)), ro, .22)
    o.data.materials.clear(); o.data.materials.append(m); return m, dict(d=col, r=ro, n=None, h=H)
def bake(o, tag, size):
    m, C = hide(o); t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); em = N.new('ShaderNodeEmission'); ti = N.new('ShaderNodeTexImage'); sel([o]); res = {}; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
    def go(k, ty, samp, **kw):
        im = bpy.data.images.new(tag + k, size, size, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; ti.image = im; N.active = ti; sc.cycles.samples = samp; bpy.ops.object.bake(type=ty, margin=8, use_clear=True, **kw); a = np.empty(size * size * 4, F); im.pixels.foreach_get(a); return a.reshape(size, size, 4)[::-1, :, :3].copy()
    L.new(em.outputs[0], out.inputs[0]); L.new(C['d'], em.inputs[0]); d = go('d', 'EMIT', 4); L.new(C['r'], em.inputs[0]); ro = go('r', 'EMIT', 3); L.new(b.outputs[0], out.inputs[0]); n = go('n', 'NORMAL', 6, normal_space='TANGENT'); ao = go('a', 'AO', 24)
    from PIL import Image; f = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); srgb = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1)**(1 / 2.4) - .055)
    f(srgb(d * (.55 + .45 * ao))).save(f'{OUT}/{V_}_{tag}_d.jpg', quality=90); f(n).save(f'{OUT}/{V_}_{tag}_n.jpg', quality=91, subsampling=0); f(np.stack([ao[..., 0], ro[..., 0], ao[..., 0] * 0], -1)).save(f'{OUT}/{V_}_{tag}_r.jpg', quality=86)
    t.nodes.clear(); o2 = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); L.new(b.outputs[0], o2.inputs[0])
    for k, inp in (('d', 'Base Color'), ('r', None), ('n', None)):
        x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f'{OUT}/{V_}_{tag}_{k}.jpg'); x.image.colorspace_settings.name = 'sRGB' if k == 'd' else 'Non-Color'
        if k == 'd': L.new(x.outputs[0], b.inputs[inp])
        elif k == 'r': s = N.new('ShaderNodeSeparateColor'); L.new(x.outputs[0], s.inputs[0]); L.new(s.outputs[1], b.inputs['Roughness'])
        else: s = N.new('ShaderNodeNormalMap'); L.new(x.outputs[0], s.inputs[1]); L.new(s.outputs[0], b.inputs['Normal'])
    print('baked', tag, flush=True)
bake(BO, 'hide', TS); bake(HE, 'head', TS); bake(WI, 'wing', TS)
for o in ALL:
    bm = bmesh.new(); bm.from_mesh(o.data); dl = bm.verts.layers.deform.verify(); n = len(bm.verts); geo = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']; nv = [g for g in geo if isinstance(g, bmesh.types.BMVert)]
    mp = {g.index: (o.vertex_groups.get(g.name[:-1] + 'R') or o.vertex_groups.new(name=g.name[:-1] + 'R')).index for g in list(o.vertex_groups) if g.name.endswith('L')}
    for v in nv:
        v.co.x *= -1; w = dict(v[dl].items()); v[dl].clear()
        for k, x in w.items(): v[dl][mp.get(k, k)] = x
    bmesh.ops.reverse_faces(bm, faces=[g for g in geo if isinstance(g, bmesh.types.BMFace)])
    if o is not WI: bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-5], dist=1e-4)
    bm.to_mesh(o.data); bm.free(); o.data.attributes.remove(o.data.attributes['kind'])
ar = bpy.data.armatures.new('rig'); ao = bpy.data.objects.new('dragon_' + V_, ar); sc.collection.objects.link(ao); sel([ao]); bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, p, _) in BN.items(): e = ar.edit_bones.new(n); e.head, e.tail = a, b; e.roll = 0; e.parent = ar.edit_bones[p] if p else None
bpy.ops.object.mode_set(mode='OBJECT')
for o in ALL: o.parent = ao; o.modifiers.new('a', 'ARMATURE').object = ao
print(V_, 'tris', [len(o.data.polygons) for o in ALL], 'bones', len(BN)); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{V_}.blend')
import fbm; bl = fbm.bonelist([(n, a, b, p) for n, (a, b, p, _) in BN.items()])
for o in ALL: fbm.save(f'{OUT}/{V_}_{o.name.split(".")[0]}.fbm', fbm.grab(o, bones=list(BN)), bl)
