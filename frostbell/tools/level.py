"""Blackwood Academy courtyard: geometry, box UVs, colliders. Blender Z-up metres; +Y is north."""
import bpy, bmesh, math, random, json, sys
import numpy as np
from mathutils import Vector, Matrix, noise
R = random.Random(1912); pi = math.pi
SCALE = dict(ashlar=4., trim=3.4, slate=3., cobble=3.6, wood=1.6, copper=3., iron=1.5, rock=5., snow=4., ice=2., glass=1.2, glassdark=1.2, lamp=1.)
MATS = {}; PARTS = []; COL = []; LAMPS = []
def mat(n):
    if n not in MATS: MATS[n] = bpy.data.materials.new(n)
    return MATS[n]
def col(c, s, rz=0, rx=0, ry=0, k='stone'): COL.append(dict(c=[round(v, 3) for v in c], s=[round(v, 3) for v in s], r=[round(rx, 4), round(ry, 4), round(rz, 4)], k=k))
def add(me, m, M=Matrix(), snow=1., smooth=False):
    o = bpy.data.objects.new('p', me); me.transform(M); me.materials.clear(); me.materials.append(mat(m))
    a = me.color_attributes.new('snow', 'FLOAT_COLOR', 'POINT'); f = np.empty(len(me.vertices) * 4, np.float32); f[:] = snow; a.data.foreach_set('color', f)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    bpy.context.scene.collection.objects.link(o); PARTS.append(o); return o
def frombm(bm):
    me = bpy.data.meshes.new('m'); bm.to_mesh(me); bm.free(); return me
def box(c, s, m, rz=0, bev=.025, coll=False, snow=1., rx=0, ry=0, jag=0, k='stone'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=s, verts=bm.verts)
    if jag:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True); sd = Vector((R.random() * 99, 0, 0))
        for v in bm.verts: v.co += noise.noise_vector(v.co * 2.2 + sd) * jag
    elif bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(s) * .3), segments=1, affect='EDGES')
    M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
    if coll: col(c, s, rz, rx, ry, k)
    return add(frombm(bm), m, M, snow)
def cyl(p, r1, r2, h, m, n=16, smooth=True, snow=1., M=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=h)
    return add(frombm(bm), m, (M or Matrix.Translation(p)) @ Matrix.Translation((0, 0, h / 2)), snow, smooth)
def cap(c, sx, sy, h, rz=0, rx=0, ry=0):
    """Settled snow: a rounded, lumpy slab, thicker in the middle and slumping over the edge."""
    nx, ny = max(4, min(60, int(sx / .16))), max(4, min(24, int(sy / .16))); bm = bmesh.new(); g = []; sd = R.random() * 90
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1; ex, ey = (1 - abs(u)) * sx / 2, (1 - abs(v)) * sy / 2; e = min(1, min(ex, ey) / (h * 1.1)); e = math.sqrt(max(0, 1 - (1 - e)**2))
            n = noise.noise((u * sx * .9 + sd, v * sy * .9, sd)); w = 1.05 + .05 * n
            g.append(bm.verts.new((u * sx / 2 * w, v * sy / 2 * w, e * h * (.8 + .5 * n) - .015 - (.05 * (1 - e)))))
    for j in range(ny):
        for i in range(nx): bm.faces.new((g[j*(nx+1)+i], g[j*(nx+1)+i+1], g[(j+1)*(nx+1)+i+1], g[(j+1)*(nx+1)+i]))
    return add(frombm(bm), 'snow', Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X'), 1, True)
def arch(w, h, x=0, y=0, n=7, off=0):
    """Equilateral gothic arch outline, counter-clockwise from bottom left."""
    w2 = w / 2 + off; rise = w * .866; sp = h - rise; r = w + off; p = [(x - w2, y - off), (x + w2, y - off)]
    a1 = math.acos((w / 2) / r)
    p += [(x - w / 2 + r * math.cos(a1 * i / n), y + sp + r * math.sin(a1 * i / n)) for i in range(n + 1)]
    p += [(x + w / 2 - r * math.cos(a1 * i / n), y + sp + r * math.sin(a1 * i / n)) for i in range(n - 1, -1, -1)]; return p
def circ(x, y, r, n=20): return [(x + r * math.cos(2 * pi * i / n), y + r * math.sin(2 * pi * i / n)) for i in range(n)]
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def plate(loops, depth, m, M, bev=0, snow=1.):
    """Filled 2D outline with holes, extruded: walls, tracery, frames."""
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = depth / 2 - bev; cu.bevel_depth = bev; cu.bevel_resolution = 0
    for l in loops:
        s = cu.splines.new('POLY'); s.points.add(len(l) - 1); s.use_cyclic_u = True
        for q, pt in zip(s.points, l): q.co = (pt[0], pt[1], 0, 1)
    o = bpy.data.objects.new('c', cu); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    return add(me, m, M, snow)
class Wall:
    """Local frame: x along the wall, y up, z out of the face."""
    def __init__(s, o, rz, L, H, t=.8): s.o, s.rz, s.L, s.H, s.t = Vector(o), rz, L, H, t; s.F = Matrix.Translation(o) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X'); s.holes = []
    def at(s, x, y, z): return s.F @ Vector((x, y, z))
    def T(s, z=0): return s.F @ Matrix.Translation((0, 0, z))
    def bx(s, x, y, z, sx, sy, sz, m, **k): return box(s.at(x, y, z), (sx, sz, sy), m, rz=s.rz, **k)
    def window(s, x, y, w, h, lit=False, tr=True):
        a = arch(w, h, x, y); s.holes.append(a); z = .06
        plate([arch(w, h, x, y, off=.2), arch(w, h, x, y, off=-.035)], .26, 'trim', s.T(z), .04); plate([arch(w, h, x, y, off=.38)[2:] + arch(w, h, x, y, off=.22)[2:][::-1]], .3, 'trim', s.T(.12), .04)
        if tr:
            sp = h - w * .866; hw = w / 2; b = .055
            if w > 2.4:
                for k in (-1, 0, 1): s.bx(x + k * w / 4, y + (sp + .3) / 2, -.18, .1, sp + .3, .13, 'trim')
                for k in (-1.5, -.5, .5, 1.5): plate([arch(w / 4, w * .32, x + k * w / 4, y + sp - w * .1), arch(w / 4 - .12, w * .32 - .09, x + k * w / 4, y + sp - w * .1)], .12, 'trim', s.T(-.18), .02)
                for cx, cy, r in ((0, .47, .24), (-.24, .22, .13), (.24, .22, .13)):
                    plate([circ(x + cx * w, y + sp + cy * w, r * w), circ(x + cx * w, y + sp + cy * w, r * w - .09)], .12, 'trim', s.T(-.18), .02)
                    for q in range(4 if r < .2 else 6):
                        A = 2 * pi * q / (4 if r < .2 else 6); rr = r * w * .36; plate([circ(x + cx * w + math.cos(A) * r * w * .56, y + sp + cy * w + math.sin(A) * r * w * .56, rr, 12), circ(x + cx * w + math.cos(A) * r * w * .56, y + sp + cy * w + math.sin(A) * r * w * .56, rr - .045, 12)], .08, 'trim', s.T(-.18), .01)
            else:
                s.bx(x, y + (sp + .15) / 2, -.18, .1, sp + .15, .13, 'trim')
                for k in (-.5, .5): plate([arch(hw, hw * 1.3, x + k * hw, y + sp - hw * .4), arch(hw - .12, hw * 1.3 - .09, x + k * hw, y + sp - hw * .4)], .12, 'trim', s.T(-.18), .02)
                plate([circ(x, y + sp + w * .42, w * .19), circ(x, y + sp + w * .42, w * .19 - .07)], .12, 'trim', s.T(-.18), .02)
            for q in range(1, int(sp / 1.1) + 1): s.bx(x, y + q * 1.1, -.2, w, .05, .05, 'iron', bev=0)
        plate([a], .02, 'glass' if lit else 'glassdark', s.T(-.24)); s.bx(x, y - .13, .14, w + .7, .2, .44, 'trim', bev=.05); cap(s.at(x, y - .03, .16), w + .5, .4, .13, s.rz)
        if lit: LAMPS.append(dict(k='win', p=list(s.at(x, y + h * .45, .25)), n=list(s.F.to_3x3() @ Vector((0, 0, 1))), w=w, h=h))
    def build(s, m='ashlar', outer=None, coll=True, snow=1.):
        plate([outer or rect(0, 0, s.L, s.H)] + s.holes, s.t, m, s.T(-s.t / 2), 0, snow)
        if coll: col(s.at(s.L / 2, s.H / 2, -s.t / 2), (s.L, s.t, s.H), s.rz)
    def buttress(s, x, h, d=.9, w=.8):
        for (y0, y1, dd) in ((0, h * .5, d), (h * .5, h * .85, d * .66)):
            s.bx(x, (y0 + y1) / 2, dd / 2, w, y1 - y0, dd, 'ashlar', bev=.03)
            q = s.F @ Matrix.Translation((x, y1, 0)); bm = bmesh.new(); dn = dd; up = dd * .95
            v = [bm.verts.new(p) for p in ((-w/2-.05, 0, -.02), (w/2+.05, 0, -.02), (w/2+.05, 0, dn+.06), (-w/2-.05, 0, dn+.06), (-w/2-.05, up, -.02), (w/2+.05, up, -.02))]
            for f in ((3, 2, 5, 4), (0, 3, 4), (2, 1, 5), (0, 1, 2, 3)): bm.faces.new([v[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(frombm(bm), 'trim', q)
        c = s.at(x, h * .25, d / 2); col(c, (w, d, h * .5), s.rz); s.bx(x, .35, d / 2, w + .2, .7, d + .2, 'trim', bev=.05)
    def band(s, y, h=.22, d=.16, x0=0, x1=None, sn=True):
        x1 = s.L if x1 is None else x1; s.bx((x0 + x1) / 2, y, d / 2, x1 - x0, h, d + .1, 'trim', bev=.05)
        if sn: cap(s.at((x0 + x1) / 2, y + h / 2, d / 2 + .02), x1 - x0, d + .1, .07, s.rz)
    def parapet(s, y, x0=0, x1=None, z=0):
        x1 = s.L if x1 is None else x1; n = max(1, round((x1 - x0) / 1.7)); st = (x1 - x0) / n
        s.bx((x0 + x1) / 2, y + .3, z, x1 - x0, .6, .42, 'ashlar'); col(s.at((x0 + x1) / 2, y + .5, z), (x1 - x0, .42, 1.), s.rz)
        for i in range(n):
            x = x0 + (i + .5) * st; s.bx(x, y + .9, z, st * .56, .62, .42, 'ashlar'); s.bx(x, y + 1.25, z, st * .56 + .14, .14, .56, 'trim', bev=.04); cap(s.at(x, y + 1.32, z), st * .56 + .1, .54, .16, s.rz); cap(s.at(x0 + i * st, y + .6, z), st * .42, .42, .12, s.rz)
    def icicles(s, y, z, x0=0, x1=None, dens=5, mx=.9):
        x1 = s.L if x1 is None else x1; bm = bmesh.new(); x = x0; sd = R.random() * 50
        while x < x1:
            big = max(0, noise.noise((x * .55 + sd, 0, 0)) + .25); l = (.06 + R.random()**2.4 * mx * 1.5) * big; r = .012 + l * .032
            if l > .07:
                for q in range(3 if l > .3 else 2):
                    f0, f1 = q / (3 if l > .3 else 2), (q + 1) / (3 if l > .3 else 2)
                    a = [bm.verts.new((x + math.cos(t * pi / 3) * r * (1 - f)**.8 * (1 + .25 * math.sin(f * 21 + x)), y - l * f, z + math.sin(t * pi / 3) * r * (1 - f)**.8)) for f in (f0, f1) for t in range(6)]
                    for t in range(6): bm.faces.new((a[t], a[(t+1) % 6], a[6 + (t+1) % 6], a[6 + t]))
            x += R.uniform(.3, 1.7) / dens
        if bm.verts: bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(frombm(bm), 'ice', s.F.copy(), 0, True)
        else: bm.free()
def roof(p0, p1, wdir, run, rise, m='slate', over=.45, holes=None, th=.22):
    """One roof slope from eave line p0-p1 climbing along wdir."""
    p0, p1, w = Vector(p0), Vector(p1), Vector(wdir).normalized(); u = (p1 - p0).normalized(); L = (p1 - p0).length; S = math.hypot(run, rise); sl = (w * run + Vector((0, 0, rise))) / S; n = u.cross(sl); n = n if n.z > 0 else -n
    F = Matrix((u.to_4d(), sl.to_4d(), n.to_4d(), (0, 0, 0, 1))).transposed(); F.col[3] = p0.to_4d(); F[3][:] = (0, 0, 0, 1); lo = rect(-.1, -over, L + .1, S)
    plate([lo] + (holes or []), th, m, F); c = F @ Vector((L / 2, S / 2, 0)); e = F.to_euler('XYZ')
    if not holes: COL.append(dict(c=[round(v, 3) for v in c], s=[L, S, th], M=[[round(F[i][j], 5) for j in range(3)] for i in range(3)], k='slate'))
    else:
        hx = [q[0] for q in holes[0]]; a, b = min(hx), max(hx)
        for x0, x1 in ((0, a), (b, L)): COL.append(dict(c=[round(v, 3) for v in F @ Vector(((x0 + x1) / 2, S / 2, 0))], s=[x1 - x0, S, th], M=[[round(F[i][j], 5) for j in range(3)] for i in range(3)], k='slate'))
    # wind-packed snow lying on the slope, torn along its lower edge
    nx, ny = int(L / .45), int(S / .4); bm = bmesh.new(); g = {}; sd = R.random() * 80
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = i / nx * L, j / ny * S * 1.0; k = noise.fractal((x * .28 + sd, y * .35, sd), 1., 2., 4); t = max(0, min(1, (y / S - .30) * 2.0 + k * 1.1)); g[i, j] = (bm.verts.new((x, y, th / 2 - .06 + .2 * t**.6)), t)
    for j in range(ny):
        for i in range(nx):
            q = [g[i, j], g[i+1, j], g[i+1, j+1], g[i, j+1]]; cx, cy = (i + .5) / nx * L, (j + .5) / ny * S
            if max(a[1] for a in q) > .02 and not (holes and any(min(p[0] for p in h) - .2 < cx < max(p[0] for p in h) + .2 for h in holes)): bm.faces.new([a[0] for a in q])
    add(frombm(bm), 'snow', F, 1, True)
def balustrade(a, b, z, coll=True):
    a, b = Vector((*a, z)), Vector((*b, z)); d = b - a; L = d.length; rz = math.atan2(d.y, d.x); c = (a + b) / 2; n = int(L / .34)
    box(c + Vector((0, 0, .1)), (L, .34, .2), 'trim', rz); box(c + Vector((0, 0, 1.0)), (L, .36, .16), 'trim', rz, bev=.05); cap(c + Vector((0, 0, 1.08)), L, .36, .15, rz)
    bm = bmesh.new(); prof = ((.2, .085), (.26, .085), (.3, .05), (.45, .095), (.58, .085), (.78, .045), (.86, .08), (.92, .08))
    for i in range(n):
        p = a + d * ((i + .5) / n); rings = [[bm.verts.new((p.x + r * math.cos(k * pi / 4), p.y + r * math.sin(k * pi / 4), z + h)) for k in range(8)] for h, r in prof]
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(8): bm.faces.new((r0[k], r0[(k+1) % 8], r1[(k+1) % 8], r1[k]))
    add(frombm(bm), 'trim', Matrix(), 1, True)
    if coll: col(c + Vector((0, 0, .54)), (L, .36, 1.08), rz)
def pier(x, y, z, h, s=.62, ball=True):
    box((x, y, z + h / 2), (s, s, h), 'ashlar', coll=True); box((x, y, z + h + .08), (s + .22, s + .22, .18), 'trim', bev=.06); box((x, y, z + .18), (s + .16, s + .16, .36), 'trim', bev=.05)
    if ball:
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=s * .42); add(frombm(bm), 'trim', Matrix.Translation((x, y, z + h + .16 + s * .4)), 1, True); cap((x, y, z + h + .16 + s * .68), s * .6, s * .6, .16)
    else: cap((x, y, z + h + .16), s + .2, s + .2, .22)
def lantern(p, rz=0):
    p = Vector(p); box(p, (.3, .3, .5), 'lamp', rz, bev=0, snow=0); cyl(p + Vector((0, 0, .26)), .3, .02, .3, 'iron', 4, False)
    for a in range(4): box(p + Vector((math.cos(a * pi / 2 + pi / 4) * .22, math.sin(a * pi / 2 + pi / 4) * .22, 0)), (.035, .035, .56), 'iron', bev=0)
    box(p + Vector((0, 0, -.28)), (.36, .36, .06), 'iron'); LAMPS.append(dict(k='lamp', p=list(p)))
def rubble(cx, cy, rx, ry, n, z0=0, big=.9, pile=1.6):
    for i in range(n):
        a = R.random() * 2 * pi; q = math.sqrt(R.random()); x, y = cx + rx * q * math.cos(a), cy + ry * q * math.sin(a); s = (.12 + R.random()**2 * big); zz = z0 + max(0, (1 - q) * pile * R.random())
        c = (x, y, zz + s * .22); S = (s * R.uniform(.8, 1.7), s * R.uniform(.6, 1.1), s * R.uniform(.5, .9)); box(c, S, R.choice(('ashlar', 'ashlar', 'trim', 'rock')), R.random() * 6, rx=R.uniform(-.6, .6), ry=R.uniform(-.6, .6), jag=s * .16)
        if s > .7: cap((x, y, zz + s * .5), s, s * .8, .14, R.random() * 6)

def build():
    # ---- ground: trodden snow over cobbles, drifts at the walls
    bm = bmesh.new(); nx, ny = 150, 130; V = []; amt = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -29 + 58 * i / nx, -25 + 46 * j / ny; n = noise.fractal((x * .22, y * .22, 3.1), 1, 2, 5); edge = min(22 - abs(x), 18 - y); dr = max(0, 1 - max(0, edge) / 2.4)**2 * .5 if abs(x) < 22 else 0
            pth = min(abs(x - 4 + 2.2 * noise.noise((y * .12, 7, 0))) / 3.0, 9); pth = min(pth, max(abs(y + 3 + 1.8 * noise.noise((x * .1, 3, 1))) / 2.2, 0)); w = max(0, min(1, (pth - .55) * 1.4 + n * .8)); ins = abs(x) > 22.3
            z = (.02 if ins else .03 + w * (.13 + .09 * n) + dr * (1 + .5 * n)) if y > -19.5 else .15 + .2 * n - max(0, -20.5 - y) * .35; V.append(bm.verts.new((x, y, z))); amt.append(0 if ins else .30 + .70 * w)
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j*(nx+1)+i], V[j*(nx+1)+i+1], V[(j+1)*(nx+1)+i+1], V[(j+1)*(nx+1)+i]))
    g = add(frombm(bm), 'cobble', Matrix(), 1, True); f = np.repeat(np.array(amt, np.float32), 4); g.data.color_attributes['snow'].data.foreach_set('color', f); col((0, 0, -1), (70, 60, 2), k='snow')
    # ---- north hall
    N = Wall((-13, 18, 0), 0, 35, 12.6)
    for x in (2.6, 6.9, 11.2): 
        N.window(x, 1.6, 1.9, 3.9, lit=x == 11.2); N.window(x, 7.2, 1.9, 4., lit=x == 2.6)
    for x in (23.2, 27.5, 31.8): N.window(x, 1.6, 1.9, 3.9, lit=x == 27.5); N.window(x, 7.2, 1.9, 4., lit=x == 31.8)
    N.build(); N.band(6.2); N.band(12.4, .4, .35)
    for x in (.5, 4.75, 9.05, 21., 25.35, 29.65, 34.): N.buttress(x, 9.4)
    N.parapet(12.6, 0, 12.8, .1); N.parapet(12.6, 21.2, 35, .1); N.icicles(12.2, .42, 0, 13); N.icicles(12.2, .42, 21, 35); N.icicles(6.1, .2, 0, 35, 3, .4)
    roof((-13, 18.6, 12.9), (24, 18.6, 12.9), (0, 1, 0), 6, 7); roof((24, 30.6, 12.9), (-13, 30.6, 12.9), (0, -1, 0), 6, 7); box((5.5, 24.6, 20), (37, .3, .3), 'trim'); cap((5.5, 24.6, 20.12), 37, .5, .28); col((5.5, 24.6, 6.4), (37, 12, 12.8))
    for x in (-6, 14.5): 
        box((x, 23, 19), (1.8, 1.1, 5), 'ashlar', coll=True); box((x, 23, 21.6), (2.1, 1.4, .3), 'trim', bev=.08); cap((x, 23, 21.75), 2., 1.3, .3)
        for k in (-.5, .5): cyl((x + k, 23, 21.7), .22, .18, .9, 'trim', 10)
    # entrance gable
    G = Wall((-1, 15.6, 0), 0, 10, 13.4); d = arch(2.6, 4.3, 5, 1.4); G.holes.append(d); G.window(5, 7.3, 4.2, 6.1, lit=True)
    G.build(outer=[(0, 0), (10, 0), (10, 13.4), (5, 20.4), (0, 13.4)]); col(G.at(5, 16, -.4), (5, .8, 5))
    for i, o in enumerate((.16, .42, .7)): plate([arch(2.6, 4.3, 5, 1.4, off=o + .22), arch(2.6, 4.3, 5, 1.4, off=o - .03)], .3, 'trim', G.T(.02 + i * .16), .05)
    plate([d], .1, 'wood', G.T(-.35), 0, 0); 
    for y in (2.2, 3.5): 
        for k in (-1, 1): G.bx(5 + k * .68, y, -.27, 1.1, .1, .05, 'iron', snow=0)
    G.bx(5, 3.1, -.28, .05, 3.6, .06, 'iron', snow=0); G.band(6.6, .3, .22); G.buttress(.4, 12.2, 1., .9); G.buttress(9.6, 12.2, 1., .9)
    for s_ in (-1, 1):
        L = math.hypot(5, 7); a = math.atan2(7, 5); c = G.at(5 + s_ * 2.5, 17., -.3); box(c + Vector((0, 0, .1)), (L + .5, 1.1, .26), 'trim', ry=s_ * a, bev=.06); cap(c + Vector((s_ * .16, 0, .25)), L + .3, 1.05, .16, ry=s_ * a)
        for q in range(1, 6): t = q / 6; box(G.at(5 + s_ * 5 * (1 - t), 13.6 + 7 * t, .1), (.3, .5, .42), 'trim', ry=s_ * a, jag=.05)
        roof((4 + s_ * 5, 15.4, 13.4) if s_ > 0 else (4 + s_ * 5, 24, 13.4), (4 + s_ * 5, 24, 13.4) if s_ > 0 else (4 + s_ * 5, 15.4, 13.4), (-s_, 0, 0), 5, 7)
        W = Wall((4 + s_ * 5, 15.6 if s_ > 0 else 18.2, 0), s_ * pi / 2, 2.6, 13.4, .7); W.build(); W.icicles(13.2, .4, 0, 2.6)
    box(G.at(5, 21, -.3), (.3, .3, 1.5), 'trim'); box(G.at(5, 21.2, -.3), (.95, .28, .28), 'trim'); lantern(G.at(2.6, 4.2, .75)); lantern(G.at(7.4, 4.2, .75))
    for x in (2.6, 7.4): G.bx(x, 4.62, .4, .05, .05, .8, 'iron')
    # terrace and stairs
    box((4, 13.7, .7), (15, 3.8, 1.4), 'trim', coll=True, bev=.05); cap((-1, 13.6, 1.39), 4.4, 3.2, .14); cap((9.2, 13.6, 1.39), 4.2, 3.2, .16)
    for i in range(8): box((4, 11.8 - .36 * (i + .5) + 1.2, 1.39 - .175 * i + .0875 - .6875), (6.2 + .06 * i, .36 + 2.4, 1.2), 'trim', bev=.03)
    q = math.atan2(1.4, 2.9); col((4, 10.35, .55 - .12), (6.4, 3.3, .3), 0, q)
    for x in (.55, 7.45): pier(x, 11.7, 0, 2.7); pier(x, 9., 0, 1.5); box((x, 10.4, .55), (.42, 2.4, 1.1), 'ashlar', coll=True)
    balustrade((-3.4, 11.95), (.2, 11.95), 1.4); balustrade((7.8, 11.95), (11.4, 11.95), 1.4); pier(-3.4, 11.95, 1.4, 1.3); pier(11.4, 11.95, 1.4, 1.3); balustrade((-3.4, 12.2), (-3.4, 15.4), 1.4); balustrade((11.4, 12.2), (11.4, 15.4), 1.4)
    # ---- bell tower
    tx, ty, tw = -17.5, 20.5, 9.
    for k in range(4):
        a = k * pi / 2; o = Vector((tx, ty, 0)) + Matrix.Rotation(a, 3, 'Z') @ Vector((-tw / 2, -tw / 2, 0)); W = Wall(o, a, tw, 34, .9)
        if k != 2:
            W.window(tw / 2, 2.2, 2., 4.4, lit=False); W.window(tw / 2, 10, 1.5, 4.2, lit=k == 0); W.window(tw / 2, 18.5, 1.5, 4.2)
        for x in (2.7, 6.3): 
            W.holes.append(arch(2.3, 6., x, 26.4)); plate([arch(2.3, 6., x, 26.4, off=.24), arch(2.3, 6., x, 26.4, off=-.05)], 1.1, 'trim', W.T(-.4), .06); W.bx(x, 26.25, -.3, 2.8, .25, 1.4, 'trim', bev=.05); cap(W.at(x, 26.36, .15), 2.6, .5, .16, W.rz)
        W.build(coll=False)
        for y in (8.2, 16.6, 24.6): W.band(y, .3, .2)
        for q in range(4): W.bx(q * .0 + .55, 4.2 + q * 6.1, .3, 1.3, 6.1, .7 - q * .1, 'ashlar'); W.bx(tw - .55, 4.2 + q * 6.1, .3, 1.3, 6.1, .7 - q * .1, 'ashlar')
        W.band(33.7, .5, .55); W.parapet(34, 0, tw, .2); W.icicles(33.4, .6, 0, tw, 6, 1.4); W.icicles(24.4, .22, 0, tw, 3, .6); W.icicles(32., .1, 1.6, 7.4, 4, .8)
        c, s_ = math.cos(a), math.sin(a)
        roof(Vector((tx, ty, 34.6)) + Vector((-c * 4 + s_ * 4, -s_ * 4 - c * 4, 0)), Vector((tx, ty, 34.6)) + Vector((c * 4 + s_ * 4, s_ * 4 - c * 4, 0)), (-s_, c, 0), 4, .1, 'copper', 0)
        bm = bmesh.new(); prev = None                                       # flared copper spire
        for q in range(9):
            t = q / 8; hw = 3.7 * (1 - t)**1.25 + .06; z = 34.7 + 10 * t; r = [bm.verts.new((tx + c * u * hw + s_ * hw, ty + s_ * u * hw - c * hw, z)) for u in (-1, -.5, 0, .5, 1)]
            if prev: [bm.faces.new((prev[i], prev[i+1], r[i+1], r[i])) for i in range(4)]
            prev = r
        add(frombm(bm), 'copper')
        M = Vector((tx, ty, 0)); W2 = [((tw / 2 - .45) * v) for v in (s_, -c)]; col((tx + W2[0], ty + W2[1], 13), (tw, .9, 26), a); col((tx + W2[0], ty + W2[1], 33.4), (tw, .9, 1.6), a)
        for x in (-4, 0, 4): col((tx + W2[0] + c * x, ty + W2[1] + s_ * x, 29.5), (1.2, .9, 7), a)
    cyl((tx, ty, 44.5), .07, .04, 2.2, 'iron', 8); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=.28); add(frombm(bm), 'copper', Matrix.Translation((tx, ty, 45)), 1, True)
    box((tx, ty, 26), (tw - 1.6, tw - 1.6, .5), 'wood', coll=True, snow=.7); col((tx, ty, 34.5), (tw, tw, .6)); col((tx, ty, 38), (4.6, 4.6, 7)); box((tx, ty, 32.2), (tw - 1, .45, .5), 'wood', snow=0); box((tx, ty, 31.7), (2.2, .5, .5), 'iron', snow=0)
    prof = ((0, 1.02), (.06, 1.12), (.3, .98), (.7, .8), (1.2, .68), (1.6, .6), (1.85, .45), (1.95, .1)); bm = bmesh.new(); rs = [[bm.verts.new((r * math.cos(k * pi / 16), r * math.sin(k * pi / 16), h)) for k in range(32)] for h, r in prof]
    for a, b in zip(rs, rs[1:]):
        for k in range(32): bm.faces.new((a[k], a[(k+1) % 32], b[(k+1) % 32], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(frombm(bm), 'copper', Matrix.Translation((tx, ty, 29.5)), 0, True); col((tx, ty, 30.4), (1.7, 1.7, 1.9), k='bell')
    # ---- cloister wings
    for sgn in (-1, 1):
        E = sgn > 0; y0, y1 = -18, (18 if E else 16); L = y1 - y0; W = Wall((sgn * 22, y1 if E else y0, 0), -pi / 2 if E else pi / 2, L, 9.2); n = 8; st = L / n; br = 5 if E else -1; Z = lambda x: W.at(x, 0, 0).y
        for i in range(n):
            x = (i + .5) * st
            if i == br: continue
            W.holes.append(arch(3.1, 3.9, x, 0)); 
            for o, z in ((0, -.1), (.24, .06)): plate([arch(3.1, 3.9, x, 0, off=o + .24)[2:] + [(x - 1.55 - o - .24, 0), (x - 1.55 - o + .04, 0)] + arch(3.1, 3.9, x, 0, off=o - .04)[2:][::-1] + [(x + 1.55 + o - .04, 0), (x + 1.55 + o + .24, 0)]], .9 if o == 0 else .3, 'trim', W.T(z - (.3 if o == 0 else 0)), .05)
            W.window(x, 5.4, 1.6, 3., lit=(i in ((1, 3) if E else (2, 5))))
        if E:                                                             # the breach
            c = (br + .5) * st; jag = [(c - 2.6, 0), (c + 2.5, 0), (c + 2.1, 1.3), (c + 2.7, 2.2), (c + 2.2, 3.6), (c + 3.0, 4.7), (c + 2.4, 6), (c + 3.2, 7.4), (c + 2.9, 9.21), (c - 3.0, 9.21), (c - 2.5, 7.6), (c - 3.1, 6.6), (c - 2.2, 5.3), (c - 2.8, 3.9), (c - 2.1, 2.8), (c - 2.7, 1.4)]
            o = [(0, 0), jag[0]] + jag[:0:-1][::1][::-1][::-1]; left = [(0, 0)] + [jag[0]] + jag[:8:-1] + [(0, 9.2)]; right = [jag[1], (L, 0), (L, 9.2)] + jag[8:1:-1]
            hl = [h for h in W.holes if max(p[0] for p in h) < c]; hr = [h for h in W.holes if min(p[0] for p in h) > c]
            for out, hs in ((left, hl), (right, hr)): plate([out] + hs, W.t, 'ashlar', W.T(-W.t / 2))
            for q in range(26): p = R.choice(jag[2:]); W.bx(p[0] + R.uniform(-.25, .25), p[1] + R.uniform(-.3, .3), -.4 + R.uniform(-.2, .2), R.uniform(.35, .75), .42, R.uniform(.5, .8), 'ashlar', jag=.07)
            p = W.at(c, 0, .4); rubble(p.x, p.y, 3.4, 3.2, 95, 0, 1.1, 1.5); rubble(p.x - 3.5, p.y, 3, 3.5, 40, 0, .5, .2)
            for q in range(5): W.bx(c - 2 + q, 8 - q * .5, -1.6 - q * .3, .22, .28, 5, 'wood', rx=.5 - q * .13, rz=0) if False else box(W.at(c - 2 + q * 1.05, 7.4 - q * .45, -2), (.24, 5.2, .3), 'wood', W.rz, rx=.35 + q * .08)
            segs = ((0, c - 3), (c + 3, L))
        else: W.build(coll=False); segs = ((0, L),)
        for i in range(n + 1):
            if E and i in (br, br + 1): continue
            W.buttress(min(max(i * st, .5), L - .5), 7.2, .8, .8); col(W.at(i * st, 1.6, -.4), (st - 3.1, .9, 3.4), W.rz)
        if E:
            for i in (br, br + 1): col(W.at(i * st + (-.55 if i == br else .6), 3, -.4), (1.1, .9, 6), W.rz)
        for a, b in segs:
            W.band(4.9, .24, .16, a, b); W.band(9.1, .36, .3, a, b); W.parapet(9.2, a, b, .05); W.icicles(8.9, .36, a, b, 5, .9); W.icicles(4.8, .2, a, b, 3, .35); col(W.at((a + b) / 2, 6.6, -.4), (b - a, .8, 5.6), W.rz)
        xo = sgn * 28; bw = Wall((sgn * 26.4, y1 if E else y0, 0), W.rz, L, 4.6, .5)
        for i in range(n):
            if i % 3 == 1: bw.holes.append(arch(1.5, 2.9, (i + .5) * st, 0)); plate([bw.holes[-1]], .08, 'wood', bw.T(-.2), 0, 0); plate([arch(1.5, 2.9, (i + .5) * st, 0, off=.2), bw.holes[-1]], .3, 'trim', bw.T(.05), .04, 0)
        bw.build(snow=0); box((sgn * 24.4, (y0 + y1) / 2, 4.55), (4.4, L, .3), 'ashlar', snow=0, bev=0); col((sgn * 24.4, (y0 + y1) / 2, 4.6), (4.4, L, .3))
        for i in range(n + 1):
            if not (E and i in (br, br + 1)): box((sgn * 24.4, Z(min(max(i * st, .3), L - .3)), 4.2), (4.2, .4, .5), 'trim', snow=0)
        for i in range(0, n, 2): lantern((sgn * 24.4, Z((i + .5) * st), 3.5)); box((sgn * 24.4, Z((i + .5) * st), 4.1), (.04, .04, .8), 'iron', snow=0)
        a, b = (sgn * 22.5, y0 - .2, 9.4), (sgn * 22.5, y1 + .2, 9.4); S = math.hypot(5.5, 6); cx = 18 - (br + .5) * st + 18.2
        hole = [[(cx - 3.0, -.5), (cx + 2.8, -.5), (cx + 3.1, 1.2), (cx + 2.2, 2.6), (cx + 2.5, 3.9), (cx + .8, 5.2), (cx - 1.2, 4.7), (cx - 2.4, 3.2), (cx - 3.3, 1.9)]] if E else None
        roof(a if E else b, b if E else a, (sgn, 0, 0), 5.5, 6, holes=hole); roof((sgn * 33.5, y1, 9.4), (sgn * 33.5, y0, 9.4), (-sgn, 0, 0), 5.5, 6); box((sgn * 28, (y0 + y1) / 2, 15.5), (.3, L + .4, .3), 'trim'); cap((sgn * 28, (y0 + y1) / 2, 15.6), .5, L, .25)
        for y in (y0, y1): plate([[(-5.5, 0), (5.5, 0), (5.5, 9.4), (0, 15.4), (-5.5, 9.4)]], .6, 'ashlar', Matrix.Translation((sgn * 28, y + (.3 if y < 0 else -.3), 0)) @ Matrix.Rotation(pi / 2, 4, 'X')); col((sgn * 28, y + (.3 if y < 0 else -.3), 5), (11, .6, 10))
        for yy in (-9, 7): box((sgn * 28, yy, 16), (1.1, 1.7, 3.6), 'ashlar', coll=True); box((sgn * 28, yy, 17.9), (1.4, 2., .28), 'trim', bev=.08); cap((sgn * 28, yy, 18), 1.3, 1.9, .28)
    # ---- south overlook, gate and corner turret
    for a, b in ((-22, 1), (7, 18.5)): balustrade((a, -18), (b, -18), 0.1, True)
    for x in (-14.3, -6.6): pier(x, -18, 0, 1.4)
    for x in (1.2, 6.8): pier(x, -18, 0, 5.2, 1.3, False)
    A = Wall((.6, -17.6, 0), 0, 6.8, 7.2, .8); A.holes.append(arch(4.3, 5.4, 3.4, 0)); 
    plate([[(0, 5.2), (1.25, 5.2)] + arch(4.3, 5.6, 3.4, 0)[2:][::-1] + [(5.55, 5.2), (6.8, 5.2), (6.8, 6.6), (3.4, 8.2), (0, 6.6)]], .8, 'ashlar', A.T(-.4)); col((4, -18, 6.9), (6.8, .8, 1.6))
    plate([arch(4.3, 5.6, 3.4, 0, off=.02), arch(4.3, 5.6, 3.4, 0, off=-.22)], 1., 'trim', A.T(-.4), .04)
    for s_ in (-1, 1): cap((4 + s_ * 1.7, -18, 7.43), 3.7, .9, .2, ry=s_ * math.atan2(1.6, 3.4)); A.icicles(5.2, .02, 1.3, 5.5, 6, .5)
    ox, oy, r = 22.5, -20., 3.4
    for k in range(8):
        a = k * pi / 4 + pi / 8; ln = 2 * r * math.tan(pi / 8); W = Wall(Vector((ox, oy, -4)) + Vector((math.cos(a) * r - math.sin(a) * -ln / 2, math.sin(a) * r + math.cos(a) * -ln / 2, 0)), a + pi / 2, ln, 17, .6)
        if k % 2 == 0: W.window(ln / 2, 10, .8, 2.6, tr=False, lit=k == 4)
        W.build(coll=False); W.band(16.9, .5, .4); W.parapet(17, 0, ln, .1); W.icicles(16.6, .4, 0, ln)
    cyl((ox, oy, 12.8), r, r, .3, 'trim', 8, False); col((ox, oy, 5), (6, 6, 16)); cap((ox, oy, 13.05), 5.2, 5.2, .4)
    # ---- frozen fountain
    fx, fy = -7, -3
    for z, r1, r2, h in ((0, 3.3, 3.3, .22), (.2, 3., 3., .55)): cyl((fx, fy, z), r1, r2, h, 'trim', 8, False)
    cyl((fx, fy, .7), 2.75, 2.75, .02, 'ice', 32, snow=0); cyl((fx, fy, .3), .55, .38, 1.9, 'trim', 12); cyl((fx, fy, 2.1), .5, 1.5, .4, 'trim', 24); cyl((fx, fy, 2.4), .3, .2, 1.2, 'trim', 12); cyl((fx, fy, 3.5), .25, .8, .28, 'trim', 20); col((fx, fy, .4), (5.6, 5.6, .8)); col((fx, fy, 1.8), (1.4, 1.4, 3.6)); cap((fx, fy, 3.76), 1.4, 1.4, .35)
    for zz, rr, n, mx in ((2.45, 1.48, 60, 1.75), (3.72, .8, 34, 1.3)):
        for q in range(n): a = q / n * 2 * pi + R.uniform(-.05, .05); l = R.uniform(.3, 1) * mx; cyl(None, .004, R.uniform(.035, .09), l, 'ice', 6, M=Matrix.Translation((fx + rr * math.cos(a), fy + rr * math.sin(a), zz - l)))
    # ---- floodlight masts, field gear, containment crates
    for x, y, aim in ((17.5, -14.5, (-4, 6)), (-18.5, -13.5, (2, 8))):
        for a in range(3): cyl((x + .28 * math.cos(a * 2.1), y + .28 * math.sin(a * 2.1), 0), .035, .035, 9, 'iron', 6)
        for q in range(16): box((x, y, .4 + q * .56), (.5, .03, .03), 'iron', q * 2.1, bev=0, ry=.5)
        box((x, y, .1), (1.4, 1.4, .3), 'iron', coll=True); col((x, y, 4.5), (.6, .6, 9), k='metal'); rz = math.atan2(aim[1] - y, aim[0] - x)
        for k in (-1, 0, 1):
            c = Vector((x, y, 9.1)) + Matrix.Rotation(rz, 3, 'Z') @ Vector((.1, k * .75, 0)); box(c, (.35, .62, .5), 'iron', rz, ry=.35); box(c + Matrix.Rotation(rz, 3, 'Z') @ Vector((.18, 0, -.06)), (.03, .52, .4), 'lamp', rz, ry=.35, bev=0, snow=0); cap(c + Vector((0, 0, .26)), .35, .6, .12, rz)
        LAMPS.append(dict(k='flood', p=[x, y, 9.1], t=[aim[0], aim[1], 0]))
    for x, y, s_, rz in ((-19.5, 9, 1.3, .2), (-18.2, 9.4, 1.1, -.3), (-19.2, 9.2, .8, .7), (15.5, 9.8, 1.4, .15), (17, 10.4, 1.1, -.2), (-14, -15.5, 1.2, .4), (12.5, -15.8, 1.2, -.25), (13.9, -16, 1., .3)):
        z = 1.3 if s_ == .8 else 0; box((x, y, z + s_ / 2), (s_ * 1.3, s_, s_), 'wood', rz, coll=True); cap((x, y, z + s_), s_ * 1.3, s_, .2, rz)
        for k in (-.42, .42): box(Vector((x, y, z + s_ / 2)) + Matrix.Rotation(rz, 3, 'Z') @ Vector((k * s_ * 1.3, 0, 0)), (.09, s_ + .05, s_ + .05), 'iron', rz, bev=.01)
    for x, y in ((19.4, 8.2), (20.1, 8.9), (18.9, 9.2), (-20.3, -6), (-19.6, -5.3)):
        cyl((x, y, 0), .34, .34, 1.1, 'iron', 20); [cyl((x, y, h), .365, .365, .05, 'iron', 20) for h in (.05, .38, .72, 1.05)]; cap((x, y, 1.1), .62, .62, .14); col((x, y, .55), (.6, .6, 1.1), k='metal')
    # Cryo-Stim autovendor under the west cloister
    v = Vector((-25.3, -1., 0)); box(v + Vector((0, 0, 1.15)), (1., 1.7, 2.3), 'iron', coll=True, bev=.08, snow=0, k='metal'); box(v + Vector((.51, .18, 1.45)), (.04, 1.0, 1.2), 'glassdark', bev=0, snow=0); box(v + Vector((.52, -.6, 1.4)), (.05, .3, .9), 'copper', snow=0); box(v + Vector((.52, .1, .5)), (.08, .9, .3), 'trim', snow=0); box(v + Vector((.5, 0, 2.17)), (.05, 1.4, .16), 'lamp', bev=0, snow=0); LAMPS.append(dict(k='vend', p=list(v + Vector((.7, .18, 1.5)))))
    # cliff under the overlook
    for i in range(46): x = -30 + i * 1.35; box((x, -24 + R.uniform(-1.2, .8), -3 + R.uniform(-2, .6)), (R.uniform(2, 4), R.uniform(2, 4), R.uniform(3.5, 7)), 'rock', R.random() * 6, jag=.7)

def finish(PARTS, name='arch'):
    """Join, box-project UVs, unwrap lightmap UVs."""
    c = bpy.context; vl = c.view_layer
    for o in vl.objects: o.select_set(False)
    for o in PARTS: o.select_set(True)
    vl.objects.active = PARTS[0]; bpy.ops.object.join(); o = c.object; o.name = name; me = o.data
    n = len(me.loops); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi)
    fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    f = np.repeat(np.arange(len(lt)), lt); nn = fn[f]; h = np.stack([-nn[:, 1], nn[:, 0], np.zeros(n)], 1); hl = np.linalg.norm(h, axis=1, keepdims=True); flat = (np.abs(nn[:, 2]) > .93)[:, None]
    t = np.where(flat, [1, 0, 0], h / np.maximum(hl, 1e-5)); b = np.where(flat, [0, 1, 0], np.cross(nn, t)); sc = np.array([SCALE[m.name.split('.')[0]] for m in me.materials])[mi][f]; p = co[vi]
    uv = np.stack([(p * t).sum(1) / sc, (p * b).sum(1) / sc], 1).astype(np.float32)
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    a = me.uv_layers.new(name='UVMap'); a.uv.foreach_set('vector', uv.ravel()); print('tris', int((lt - 2).sum()), 'parts', len(PARTS), 'colliders', len(COL), flush=True); return o
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); build(); G = ('ice', 'glass', 'glassdark', 'lamp'); isg = lambda o: o.data.materials[0].name in G; A, B = [o for o in PARTS if isg(o)], [o for o in PARTS if not isg(o)]; finish(A, 'fx'); finish(B); out = sys.argv[-1]
    json.dump(dict(col=COL, lamps=LAMPS), open(out + '/level.json', 'w')); bpy.ops.wm.save_as_mainfile(filepath=out + '/level.blend')
