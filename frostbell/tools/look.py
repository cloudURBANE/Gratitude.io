"""Shared look: scanned materials with a snow layer, graded winter sky, moon, floods, lamps."""
import bpy, json, math, numpy as np
from mathutils import Vector
SCR = '/tmp/claude-0/s/482978494560/scratchpad'
MOON = Vector((-.52, -.50, .69)).normalized()          # direction towards the moon
def img(p, nc):
    i = bpy.data.images.load(p, check_existing=True); i.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
def setup_mats(tex, snow=True):
    for m in bpy.data.materials:
        n = m.name.split('.')[0]; m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); L.new(b.outputs[0], out.inputs[0])
        S = lambda k, v: b.inputs[k].__setattr__('default_value', v)
        if n == 'ice': S('Base Color', (.62, .78, .86, 1)); S('Roughness', .08); S('IOR', 1.31); S('Transmission Weight', .85); continue
        if n == 'glass': S('Base Color', (.02, .015, .01, 1)); S('Emission Color', (1, .50, .16, 1)); S('Emission Strength', 3.2); S('Roughness', .1); continue
        if n == 'glassdark': S('Base Color', (.008, .012, .018, 1)); S('Roughness', .06); S('Specular IOR Level', .8); continue
        if n == 'lamp': S('Emission Color', (1, .72, .42, 1)); S('Emission Strength', 30); continue
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
        def T(f, nc):
            x = N.new('ShaderNodeTexImage'); x.image = img(f'{tex}/{f}.jpg', nc); L.new(uv.outputs[0], x.inputs[0]); return x
        def tri(set_): return T(set_ + '_d', 0), T(set_ + '_r', 1), T(set_ + '_n', 1)
        d, r, nm = tri(n); sr = N.new('ShaderNodeSeparateColor'); L.new(r.outputs[0], sr.inputs[0]); nn = N.new('ShaderNodeNormalMap'); nn.uv_map = 'UVMap'; L.new(nm.outputs[0], nn.inputs[1])
        S('Metallic', {'iron': .55}.get(n, 0))
        if n == 'snow' or not snow:
            L.new(d.outputs[0], b.inputs['Base Color']); L.new(sr.outputs[1], b.inputs['Roughness']); L.new(nn.outputs[0], b.inputs['Normal']); continue
        s, s2, s3 = tri('snow'); ge = N.new('ShaderNodeNewGeometry'); xyz = N.new('ShaderNodeSeparateXYZ'); L.new(nn.outputs[0], xyz.inputs[0]); gz = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'], gz.inputs[0]); at = N.new('ShaderNodeVertexColor'); at.layer_name = 'snow'; ac = N.new('ShaderNodeSeparateColor'); L.new(at.outputs[0], ac.inputs[0])
        def M(op, a, c, e=None):
            q = N.new('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((a, c, e)):
                if v is None: continue
                if isinstance(v, (int, float)): q.inputs[i].default_value = v
                else: L.new(v, q.inputs[i])
            return q.outputs[0]
        nz = M('ADD', M('MULTIPLY', gz.outputs[2], .6), M('MULTIPLY', xyz.outputs[2], .4)); k = M('ADD', M('MULTIPLY', M('SUBTRACT', nz, .62), 2.2), M('MULTIPLY', M('SUBTRACT', .55, sr.outputs[2]), 1.1)); k = M('ADD', k, M('SUBTRACT', M('MULTIPLY', ac.outputs[0], 1.5), 1.35)); a = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', k, 3.), 0), 1), M('GREATER_THAN', ac.outputs[0], .01))
        def mix(x, y, ty='RGBA'):
            q = N.new('ShaderNodeMix'); q.data_type = ty; L.new(a, q.inputs[0]); i = {'RGBA': 6, 'VECTOR': 4, 'FLOAT': 2}[ty]; L.new(x, q.inputs[i]); L.new(y, q.inputs[i + 1]); return q.outputs[{'RGBA': 2, 'VECTOR': 1, 'FLOAT': 0}[ty]]
        n3 = N.new('ShaderNodeNormalMap'); n3.uv_map = 'UVMap'; L.new(s3.outputs[0], n3.inputs[1]); ss = N.new('ShaderNodeSeparateColor'); L.new(s2.outputs[0], ss.inputs[0])
        L.new(mix(d.outputs[0], s.outputs[0]), b.inputs['Base Color']); L.new(mix(sr.outputs[1], ss.outputs[1], 'FLOAT'), b.inputs['Roughness']); L.new(mix(nn.outputs[0], n3.outputs[0], 'VECTOR'), b.inputs['Normal'])
def sky_image():
    if 'sky' in bpy.data.images: return bpy.data.images['sky']
    a = np.load(SCR + '/tex/sky_lin.npy')[::4, ::4].astype(np.float32); h, w, _ = a.shape
    v, u = np.mgrid[0:h, 0:w]; el = (.5 - v / h) * math.pi; az = u / w * 2 * math.pi
    # a second glow where our moon sits, seen through the same photographed cloud
    d = np.stack([np.cos(el) * np.cos(az), -np.cos(el) * np.sin(az), np.sin(el)], -1); c = np.clip(d @ np.array(MOON), 0, 1); y = a.mean(-1, keepdims=True)
    a = a + (y + .012) * (c**24 * 2.2 + c**300 * 7 + c**5 * .35)[..., None] * np.array([.8, .92, 1.1], np.float32); a = np.where((el < 0)[..., None], a * .7, a)
    i = bpy.data.images.new('sky', w, h, float_buffer=True, alpha=False); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], -1).ravel().astype(np.float32)); i.pack(); return i
def world(k=1.):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = sky_image(); t.links.new(e.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = k; return w
def light(kind, name, p, col, E, d=None, **k):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = E; o = bpy.data.objects.new(name, l); o.location = p
    for a, v in k.items(): setattr(l, a, v)
    if d is not None: o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o); return o
def lights(lamps, moon=1.25, flood=26000):
    out = dict(moon=[light('SUN', 'moon', (0, 0, 50), (.62, .77, 1.), moon, -MOON, angle=.012)], flood=[], lamp=[])
    for l in lamps:
        p = Vector(l['p'])
        if l['k'] == 'flood': out['flood'].append(light('SPOT', 'flood', p + Vector((0, 0, .3)), (1., .86, .68), flood, Vector(l['t']) - p, spot_size=1.75, spot_blend=.6, shadow_soft_size=.22))
        elif l['k'] == 'lamp': out['lamp'].append(light('POINT', 'lamp', p + Vector((0, 0, -.45)), (1., .56, .22), 90, shadow_soft_size=.12))
        elif l['k'] == 'win': out['lamp'].append(light('AREA', 'win', p, (1., .5, .18), 22 * l['w'] * l['h'], Vector(l['n']), shape='RECTANGLE', size=l['w'], size_y=l['h'] * .8))
        elif l['k'] == 'vend': out['lamp'].append(light('AREA', 'vend', p, (.5, .85, 1.), 90, (1, 0, 0), size=1.1))
    return out
def cycles(s=32, w=1280, h=720, bounces=5):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = s; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 4; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; return sc
def shoot(path, p, t, lens=24, expo=1.0):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; sc.view_settings.exposure = expo; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
