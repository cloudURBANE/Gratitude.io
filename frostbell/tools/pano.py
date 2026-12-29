"""Path-traces the surroundings (ridge, forest, frozen lake, hills under the photographed sky) into one panorama."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import bpy, bmesh, math, random, numpy as np, look, tree
from mathutils import Vector, noise
W = int(sys.argv[1]); SPP = int(sys.argv[2]); bpy.ops.wm.read_factory_settings(use_empty=True); r = random.Random(5); sc = bpy.context.scene
fr = lambda x, y, s, o=6: noise.fractal((x * s, y * s, 4.2), 1, 2., o)
def hz(x, y):
    d = math.hypot(x, y * 1.1); lake = -62; so = max(0, min(1, (-y / max(d, 1) - .25) / .5)); f = 1 / (1 + math.exp(-(d - 70 + 42 * so - (14 - 10 * so) * fr(x, y, .02)) / (9 - 6 * so))); h = -1.5 * (1 - f) + f * (lake - 6 * so + 40 * math.exp(-max(0, d - 80 + 50 * so) / (60 - 45 * so)) + 7 * fr(x, y, .013))
    a = math.atan2(y, x); far = max(0, min(1, (d - 520 - 170 * fr(math.cos(a) * 3, math.sin(a) * 3, 1.)) / 600)); land = max(0, min(1, (y + 60) / 160)) * max(0, 1 - far) * min(1, max(0, (d - 60) / 80))
    return h + land * (48 + 30 * fr(x, y, .006)) + far**1.3 * (170 + 260 * (fr(x, y, .0016) * .5 + .35) + 26 * fr(x, y, .012)), lake
bm = bmesh.new(); NR, NA = 230, 460; V = []; P = []
for i in range(NR + 1):
    d = 20 * (3600 / 20)**(i / NR)
    for j in range(NA):
        a = j / NA * 2 * math.pi; x, y = d * math.cos(a), d * math.sin(a); h, lk = hz(x, y); P.append((x, y, h)); V.append(bm.verts.new((x, y, max(h, lk))))
for i in range(NR):
    for j in range(NA): bm.faces.new((V[i*NA+j], V[(i+1)*NA+j], V[(i+1)*NA+(j+1) % NA], V[i*NA+(j+1) % NA]))
me = bpy.data.meshes.new('t'); bm.to_mesh(me); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o)
m = bpy.data.materials.new('terr'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], s.inputs[0]); sn = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sn.inputs[0])
def noi(sc_, d=8): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc_; q.inputs['Detail'].default_value = d; L.new(g.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
def rmp(v, a, c, ca, cb): q = N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = a; q.color_ramp.elements[1].position = c; q.color_ramp.elements[0].color = (*ca, 1); q.color_ramp.elements[1].color = (*cb, 1); L.new(v, q.inputs[0]); return q.outputs[0]
def mx(f, a, c): q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; L.new(f, q.inputs[0]); L.new(a, q.inputs[6]); L.new(c, q.inputs[7]); return q.outputs[2]
ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(noi(.05), ad.inputs[0]); ad.inputs[1].default_value = .35; L.new(sn.outputs[2], ad.inputs[2]); land = rmp(ad.outputs[0], .88, .98, (.045, .045, .05), (.68, .74, .82)); fo = rmp(noi(.02, 12), .44, .5, (.02, .03, .03), (.68, .74, .82))
vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .022; w = N.new('ShaderNodeMixRGB'); w.inputs[0].default_value = .04; L.new(g.outputs['Position'], w.inputs[1]); q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = .03; L.new(g.outputs['Position'], q.inputs['Vector']); vm = N.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; L.new(q.outputs[1], vm.inputs[0]); vm.inputs[1].default_value = (30, 30, 0); L.new(g.outputs['Position'], vm.inputs[2]); L.new(vm.outputs[0], vo.inputs['Vector'])
ice = mx(rmp(noi(.012, 10), .46, .58, (0, 0, 0), (1, 1, 1)), rmp(vo.outputs[0], .0, .025, (.6, .7, .78), (.02, .035, .045)), rmp(noi(.4), .3, .7, (.5, .56, .64), (.66, .72, .8))); lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L.new(s.outputs[2], lt.inputs[0]); lt.inputs[1].default_value = -61.8
hi = N.new('ShaderNodeMapRange'); L.new(s.outputs[2], hi.inputs[0]); hi.inputs[1].default_value = 20; hi.inputs[2].default_value = 110; L.new(mx(lt.outputs[0], land, ice), b.inputs['Base Color']); L.new(rmp(lt.outputs[0], 0, 1, (.8,) * 3, (.28,) * 3), b.inputs['Roughness']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = 2; L.new(noi(.12, 12), bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); me.materials.append(m)
T = [tree.pine(f'p{k}', h, k, d) for k, (h, d) in enumerate(((17, 1.), (22, .9), (12, 1.1), (19, .8)))]
for o in T: tree.tree_mats(o)
n = 0
while n < 9000:
    d = 48 * (1500 / 48)**(r.random()**.75); a = r.random() * 6.2832; x, y = d * math.cos(a), d * math.sin(a); h, lk = hz(x, y); south = y < -20 and abs(x) < 40 and d < 90
    if h < lk + 2 or h > 150 or fr(x, y, .012) < -.12 or (south and h > -9): n += .2; continue
    o = bpy.data.objects.new('i', r.choice(T).data); o.location = (x, y, h - .4); o.rotation_euler = (r.uniform(-.05, .05), r.uniform(-.05, .05), r.random() * 6); o.scale = [r.uniform(.6, 1.25)] * 3; sc.collection.objects.link(o); n += 1
look.world(1.); look.light('SUN', 'moon', (0, 0, 50), (.62, .77, 1.), 1.25, -look.MOON, angle=.012)
fog = bpy.data.materials.new('fog'); fog.use_nodes = True; t = fog.node_tree; t.nodes.clear()
sc.view_layers[0].use_pass_z = True; look.cycles(SPP, W, W // 2, 3); c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 9000; o = bpy.data.objects.new('c', c); o.location = (0, -2, 9); o.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(o); sc.camera = o
sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(sc.render.image_settings, 'media_type') else None; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = look.SCR + '/b/pano.exr'; bpy.ops.render.render(write_still=True)
