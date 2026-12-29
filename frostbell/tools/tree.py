import bpy, bmesh, math, random
from mathutils import Vector, noise
def pine(name, H, seed, dens=1.):
    """Snow-loaded spruce built from drooping sprays."""
    r = random.Random(seed); g, s, b = bmesh.new(), bmesh.new(), bmesh.new(); bmesh.ops.create_cone(b, segments=7, radius1=H * .018, radius2=.01, depth=H); bmesh.ops.translate(b, vec=(0, 0, H / 2), verts=b.verts)
    z = H * .07
    while z < H * .99:
        t = z / H; L = (H * .20) * (1 - t)**.85 + .12; n = max(4, int((9 - 3 * t) * dens)); a0 = r.random() * 6
        for i in range(n):
            a = a0 + i / n * 6.283 + r.uniform(-.3, .3); l = L * r.uniform(.7, 1.15); d = Vector((math.cos(a), math.sin(a), 0)); p = Vector((0, 0, z)); side = Vector((-d.y, d.x, 0)); prev = None; k = 5
            for q in range(k + 1):
                f = q / k; c = p + d * l * f + Vector((0, 0, l * (.18 * f - .55 * f * f))); w = l * .26 * math.sin(min(1, f * 1.25 + .12) * 2.6) * r.uniform(.6, 1.3) + .02
                row = (c + side * w + Vector((0, 0, -w * .55)), c, c - side * w + Vector((0, 0, -w * .55)))
                if prev:
                    for u, v in ((0, 1), (1, 2)):
                        A, B, C, D = prev[u], prev[v], row[v], row[u]; g.faces.new([g.verts.new(x) for x in (A, B, C, D)])
                        o = A if u == 0 else B; e = D if u == 0 else C                      # hanging needles
                        for h in range(2): m = o.lerp(e, h * .5 + .25); g.faces.new([g.verts.new(x) for x in (o.lerp(e, h * .5), o.lerp(e, h * .5 + .5), m + Vector((0, 0, -l * r.uniform(.08, .2))) + d * l * .05)])
                    if r.random() < .82: up = Vector((0, 0, .03 + .025 * l)); s.faces.new([s.verts.new(x + up) for x in (prev[0].lerp(prev[1], .35), prev[1], row[1], row[0].lerp(row[1], .35))]); s.faces.new([s.verts.new(x + up) for x in (prev[1], prev[2].lerp(prev[1], .35), row[2].lerp(row[1], .35), row[1])])
                prev = row
        z += H * .034 / dens * (1.15 - .5 * t)
    me = bpy.data.meshes.new(name); out = bmesh.new()
    for i, x in enumerate((g, s, b)):
        for f in x.faces: f.material_index = i
        m = bpy.data.meshes.new('t'); x.to_mesh(m); x.free(); out.from_mesh(m)
    out.to_mesh(me); out.free(); return bpy.data.objects.new(name, me)
def tree_mats(o):
    for n, c, ro in (('needle', (.012, .022, .016), .75), ('tsnow', (.72, .78, .86), .7), ('tbark', (.05, .04, .032), .9)):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = ro; o.data.materials.append(m)
