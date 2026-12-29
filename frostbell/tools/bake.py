"""Lightmaps. Moon and floods stay real-time in game, so only their bounce is baked; everything else is baked in full.
mask: R=moon G=flood A B=flood B visibility (shadowmask)."""
import sys, os, time; sys.path.insert(0, os.path.dirname(__file__)); import bpy, json, numpy as np, look
S = look.SCR; step = sys.argv[1]; N = int(sys.argv[2]); SPP = int(sys.argv[3]); t0 = time.time()
if step == 'uv':
    bpy.ops.wm.open_mainfile(filepath=S + '/b/level.blend'); o = bpy.data.objects['arch']; me = o.data; bpy.context.view_layer.objects.active = o; [x.select_set(x == o) for x in bpy.context.view_layer.objects]
    lm = me.uv_layers.new(name='LM'); me.uv_layers.active = lm; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.0, area_weight=.2, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, shape_method='AABB', margin_method='FRACTION', margin=.00045); bpy.ops.object.mode_set(mode='OBJECT')
    lm = me.uv_layers['LM']; u = np.empty(len(me.loops) * 2, np.float32); lm.uv.foreach_get('vector', u); print('uv', u.min(), u.max(), time.time() - t0); bpy.ops.wm.save_as_mainfile(filepath=S + '/b/bake.blend'); sys.exit()
bpy.ops.wm.open_mainfile(filepath=S + '/b/bake.blend'); o = bpy.data.objects['arch']; look.setup_mats(S + '/tex'); lamps = json.load(open(S + '/b/level.json'))['lamps']; w = look.world(1.); L = look.lights(lamps); sc = look.cycles(SPP, 64, 64, 4); sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
me = o.data; me.uv_layers.active = me.uv_layers['LM']; me.uv_layers['UVMap'].active_render = True; bpy.context.view_layer.objects.active = o; [x.select_set(x == o) for x in bpy.context.view_layer.objects]
im = bpy.data.images.new('bk', N, N, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
def target():
    for m in me.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n
def bake(f):
    b = sc.render.bake; b.use_clear = True; b.margin = 6; b.margin_type = 'EXTEND'; b.target = 'IMAGE_TEXTURES'; bpy.ops.object.bake(type='DIFFUSE', pass_filter=f, margin=6, use_clear=True); a = np.empty(N * N * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(N, N, 4)[::-1].copy()
key, amb = L['moon'] + L['flood'], L['lamp']
if step == 'mask':
    for m in me.materials:
        t = m.node_tree; t.nodes.clear(); a = t.nodes.new('ShaderNodeOutputMaterial'); b = t.nodes.new('ShaderNodeBsdfDiffuse'); t.links.new(b.outputs[0], a.inputs[0])
    target(); w.node_tree.nodes['Background'].inputs[1].default_value = 0
    for l in amb: l.hide_render = True
    for l, c in zip(key, ((1, 0, 0), (0, 1, 0), (0, 0, 1))): l.data.color = c
    for x in bpy.data.objects:
        if x.name == 'fx': x.hide_render = True
    s = bake({'DIRECT'})
    for l in key: l.data.use_shadow = False
    sc.cycles.samples = 2; u = bake({'DIRECT'}); r = np.where(u[..., :3] > 1e-4, s[..., :3] / np.maximum(u[..., :3], 1e-4), 1); np.save(S + f'/b/mask_{N}.npy', np.clip(r, 0, 1).astype(np.float16))
else:
    target()
    if step == 'gi':                                                      # bounce of moon and floods
        w.node_tree.nodes['Background'].inputs[1].default_value = 0
        for l in amb: l.hide_render = True
        for m in bpy.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = 0
        a = bake({'INDIRECT'})
    else:
        for l in key: l.hide_render = True
        a = bake({'DIRECT', 'INDIRECT'})
    np.save(S + f'/b/{step}_{N}.npy', a.astype(np.float16))
print('done', step, N, round(time.time() - t0), 's')
