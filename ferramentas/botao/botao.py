"""Botão esculpido: placa de barro irregular com as letras cavadas (Blender Cycles).
Uso: python3.11 botao.py "Texto do botão" saida.png [terracota|claro] [semente]
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

texto, saida = sys.argv[1], sys.argv[2]
tom = sys.argv[3] if len(sys.argv) > 3 else 'claro'
SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 3
AQUI = os.path.dirname(os.path.abspath(__file__))
SAMPLES = int(os.environ.get('SAMPLES', 96)); LARG = int(os.environ.get('LARG', 1100))
rnd = random.Random(SEED)

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = srgb('#f1e8dc'); w.node_tree.nodes['Background'].inputs[1].default_value = .45

# ---------- texto (para medir e para cavar) ----------
fonte = bpy.data.fonts.load(os.path.join(AQUI, 'fraunces-800.ttf'))
cu = bpy.data.curves.new('t', 'FONT'); cu.body = texto; cu.font = fonte; cu.size = .36
cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .12; cu.space_character = 1.06
to = bpy.data.objects.new('texto', cu); sc.collection.objects.link(to)
bpy.context.view_layer.update()
bb = [to.matrix_world @ Vector(c) for c in to.bound_box]
tw = max(v.x for v in bb) - min(v.x for v in bb); th = max(v.y for v in bb) - min(v.y for v in bb)
W, H, ESP = tw + .42, max(.78, th + .44), .16

# ---------- placa: contorno irregular, como cortada à mão ----------
pts = []
N = 220; fases = [rnd.uniform(0, 6.3) for _ in range(6)]
lascas = [(rnd.uniform(0, 6.28), rnd.uniform(.05, .11), rnd.uniform(.012, .03)) for _ in range(5)]
for i in range(N):
    a = i / N * 2 * math.pi
    ca, sa = math.cos(a), math.sin(a)
    e = 5.0  # superelipse: retângulo de cantos bem arredondados
    r = (abs(ca) ** e + abs(sa) ** e) ** (-1 / e)
    x, y = r * ca * W / 2, r * sa * H / 2
    n = (.016 * math.sin(3 * a + fases[0]) + .01 * math.sin(7 * a + fases[1]) + .004 * math.sin(13 * a + fases[2]))
    for (la, lw, ld) in lascas:  # pequenas lascas na borda
        d = math.atan2(math.sin(a - la), math.cos(a - la))
        n -= ld * math.exp(-(d / lw) ** 2 * 4)
    nx, ny = ca * H / W, sa  # empurra a borda para fora/dentro na direção normal aproximada
    L_ = math.hypot(nx, ny) or 1
    pts.append((x + n * 1.6 * nx / L_, y + n * 1.6 * ny / L_))
pc = bpy.data.curves.new('placa', 'CURVE'); pc.dimensions = '2D'; pc.fill_mode = 'BOTH'
pc.extrude = ESP / 2 - .035; pc.bevel_depth = .035; pc.bevel_resolution = 4
sp = pc.splines.new('POLY'); sp.points.add(len(pts) - 1)
for p, (x, y) in zip(sp.points, pts): p.co = (x, y, 0, 1)
sp.use_cyclic_u = True
po = bpy.data.objects.new('placa', pc); sc.collection.objects.link(po)
bpy.context.view_layer.objects.active = po; po.select_set(True)
bpy.ops.object.convert(target='MESH'); po.select_set(False)
# espessura irregular: o lado de cima ondula um pouco
rm = po.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .012
bpy.context.view_layer.objects.active = po; bpy.ops.object.modifier_apply(modifier='rm')

# ---------- cavar as letras ----------
to.location = (rnd.uniform(-.02, .02), rnd.uniform(-.015, .015), ESP / 2 - .048 + .2)  # o texto extrudado vai de z-.2 a z+.2: o fundo do sulco fica a .048 da superfície
to.rotation_euler.z = math.radians(rnd.uniform(-1.4, 1.4))
cu.extrude = .2; bpy.context.view_layer.update()
bpy.context.view_layer.objects.active = to; to.select_set(True); bpy.ops.object.convert(target='MESH'); to.select_set(False)
# letras um pouco tortas, feitas à mão
me = to.data; bm = bmesh.new(); bm.from_mesh(me)
for v in bm.verts:
    v.co.x += .006 * math.sin(v.co.y * 31 + fases[4]) + .004 * math.sin(v.co.x * 17)
    v.co.y += .006 * math.sin(v.co.x * 23 + fases[5])
bm.to_mesh(me); bm.free()
bo = po.modifiers.new('cava', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = to; bo.solver = 'EXACT'
bpy.context.view_layer.objects.active = po; bpy.ops.object.modifier_apply(modifier='cava')
to.hide_render = True; to.hide_viewport = True
# barro macio: arredonda as quinas do sulco e dá ondulação da mão
rm = po.modifiers.new('rm2', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0065; bpy.ops.object.modifier_apply(modifier='rm2')
sm = po.modifiers.new('sm', 'SMOOTH'); sm.factor = .6; sm.iterations = 4; bpy.ops.object.modifier_apply(modifier='sm')
tx = bpy.data.textures.new('ruido', 'CLOUDS'); tx.noise_scale = .22; tx.noise_depth = 3
ds = po.modifiers.new('ds', 'DISPLACE'); ds.texture = tx; ds.strength = .022; ds.mid_level = .5; ds.texture_coords = 'GLOBAL'
bpy.ops.object.modifier_apply(modifier='ds')
for f in po.data.polygons: f.use_smooth = True

# ---------- material de barro cru ----------
m = bpy.data.materials.new('barro'); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord')
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], rp.inputs[0])
c1, c2, fundo = {'claro': ('#d8c0a0', '#cdb28f', '#5a3d27'), 'terracota': ('#b9734f', '#a8623f', '#4a1e10')}[tom]
rp.color_ramp.elements[0].color = srgb(c1); rp.color_ramp.elements[1].color = srgb(c2); rp.color_ramp.elements[0].position = .3; rp.color_ramp.elements[1].position = .75
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .06; ao.samples = 8
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
L.new(rp.outputs[0], ao.inputs['Color'])
inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(ao.outputs['AO'], inv.inputs[1])
inv2 = nt.nodes.new('ShaderNodeMath'); inv2.operation = 'MULTIPLY'; inv2.inputs[1].default_value = .6; L.new(inv.outputs[0], inv2.inputs[0])
L.new(inv2.outputs[0], mx.inputs['Factor']); L.new(rp.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = srgb(fundo)
# o fundo do sulco fica mais escuro (sombra e barro mais úmido lá dentro): legível mesmo pequeno
sx = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sx.inputs[0])
mr = nt.nodes.new('ShaderNodeMapRange'); L.new(sx.outputs['Z'], mr.inputs[0])
mr.inputs['From Min'].default_value = ESP / 2 - .03; mr.inputs['From Max'].default_value = ESP / 2 - .016
mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0
mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MIX'
L.new(mr.outputs[0], mx2.inputs['Factor']); L.new(mx.outputs['Result'], mx2.inputs['A']); mx2.inputs['B'].default_value = srgb('#3a0d16')
L.new(mx2.outputs['Result'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = .88
gr = nt.nodes.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 420; gr.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], gr.inputs['Vector'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .45; bp.inputs['Distance'].default_value = .003
L.new(gr.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
b.inputs['Subsurface Weight'].default_value = .03
po.data.materials.append(m)

# ---------- chão que só recebe sombra ----------
# sem sombra no chão

# ---------- luz baixa vinda de cima à esquerda (o sulco ganha sombra) ----------
def area(loc, e, tam, cor='#fff3e6'):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.size = tam; d.color = srgb(cor)[:3]
    o = bpy.data.objects.new('l', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-2.4, 1.6, 2.2), 300, 2.4)
area((2.5, -1.5, 3.2), 60, 4, '#eef0ff')

# ---------- câmera de frente, levemente de cima ----------
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
inc = math.radians(22)
cam.location = (0, -6 * math.sin(inc), 6 * math.cos(inc)); cam.rotation_euler = (inc, 0, 0)
cd.ortho_scale = W * 1.3
alt = H * math.cos(inc) + ESP * math.sin(inc) + .22
sc.render.resolution_x = LARG; sc.render.resolution_y = int(LARG * (alt + .55) / (W * 1.3))
sc.render.filepath = saida; sc.render.image_settings.color_mode = 'RGBA'
bpy.ops.render.render(write_still=True)
print('ok', saida, round(W, 2), round(H, 2))
