"""Renderiza, em Blender Cycles, uma peça sendo torneada (stop motion).
Uso: python3.11 torno.py [quadro ...]   (sem argumentos: todos)
Saída: quadros/torno-NN.png (RGBA, fundo transparente com sombra)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quadros')
os.makedirs(OUT, exist_ok=True)
RES = 900
SAMPLES = int(os.environ.get('SAMPLES', 72))

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)

# ---------- perfis (raio, altura) ----------
def cr(pts, n):
    """Catmull-Rom pelo polígono pts, n pontos."""
    P = [pts[0]] + pts + [pts[-1]]; out = []
    segs = len(pts) - 1
    for i in range(segs):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        m = max(2, n // segs)
        for k in range(m):
            t = k / m; t2 = t * t; t3 = t2 * t
            out.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1]); return out

def solido(ctrl):  # bolo fechado: do centro da base, pela borda, até o topo
    return cr([(0, 0)] + ctrl + [(0, ctrl[-1][1] + .0)], 90)

def aberto(ext, borda, inte, fundo):
    """ext: pontos externos da base até a borda; borda: ponto do lábio; inte: internos da borda até o fundo; fundo: altura do piso"""
    return cr([(0, 0)] + ext + [borda] + inte + [(inte[-1][0] * .5, fundo + .004), (0, fundo)], 150)

E = []  # (perfil, molhado 0..1, aneis 0..1, espiral, ondulação, nome)
E.append((solido([(.52, 0), (.6, .1), (.6, .28), (.48, .48), (.26, .6), (.08, .64)]), .35, 0, 0, .05, 'bolo'))
E.append((solido([(.42, 0), (.44, .12), (.36, .45), (.24, .8), (.13, 1.02), (.04, 1.1)]), .9, .2, 1, .012, 'cone alto'))
E.append((solido([(.56, 0), (.6, .08), (.58, .24), (.46, .4), (.26, .5), (.08, .53)]), .95, .2, -1, .01, 'cone baixo'))
E.append((solido([(.5, 0), (.53, .05), (.53, .28), (.47, .4), (.3, .45), (.1, .46)]), 1, .1, 0, .004, 'centrado'))
E.append((aberto([(.5, 0), (.53, .05), (.53, .3), (.48, .42)], (.38, .45), [(.25, .43), (.18, .33), (.14, .2)], .12), 1, .15, 0, .004, 'abrir'))
E.append((aberto([(.5, 0), (.53, .05), (.52, .32), (.5, .47)], (.47, .5), [(.4, .48), (.37, .35), (.36, .18)], .1), 1, .3, 0, .005, 'abrir o piso'))
E.append((aberto([(.47, 0), (.49, .05), (.46, .3), (.44, .62), (.44, .74)], (.41, .77), [(.36, .74), (.355, .5), (.36, .2)], .1), 1, .7, 0, .006, '1º puxada'))
E.append((aberto([(.45, 0), (.47, .05), (.43, .3), (.41, .7), (.41, 1.0)], (.385, 1.03), [(.345, 1.0), (.34, .6), (.35, .2)], .1), 1, .9, 0, .007, '2º puxada'))
E.append((aberto([(.44, 0), (.46, .05), (.41, .3), (.395, .8), (.395, 1.22)], (.37, 1.25), [(.338, 1.22), (.335, .7), (.34, .2)], .1), 1, 1, 0, .008, '3º puxada'))
E.append((aberto([(.44, 0), (.47, .05), (.55, .3), (.56, .52), (.48, .82), (.42, 1.1), (.43, 1.22)], (.41, 1.25), [(.38, 1.22), (.39, 1.05), (.45, .78), (.52, .5), (.5, .25), (.38, .12)], .1), 1, 1, 0, .009, 'barriga'))
E.append((aberto([(.44, 0), (.47, .05), (.56, .3), (.57, .5), (.47, .82), (.31, 1.04), (.3, 1.16), (.36, 1.27)], (.345, 1.3), [(.315, 1.27), (.27, 1.15), (.28, 1.03), (.44, .8), (.53, .5), (.5, .25), (.38, .12)], .1), 1, 1, 0, .009, 'colarinho'))
E.append((aberto([(.40, 0), (.45, .04), (.56, .3), (.57, .5), (.47, .82), (.31, 1.04), (.3, 1.16), (.375, 1.28)], (.37, 1.31), [(.338, 1.29), (.27, 1.15), (.28, 1.03), (.44, .8), (.53, .5), (.5, .25), (.38, .12)], .1), .75, .85, 0, .01, 'acabamento'))

# ---------- cena ----------
def limpa():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def no(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k == 'loc': n.location = v
        else: setattr(n, k, v)
    return n

def material_barro(molhado, aneis, espiral, seed):
    m = bpy.data.materials.new('barro'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = no(nt, 'ShaderNodeTexCoord'); sep = no(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    # fase dos anéis do torno: z*freq (+ ângulo se espiral)
    at = no(nt, 'ShaderNodeMath', operation='ARCTAN2'); L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
    zf = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(sep.outputs['Z'], zf.inputs[0]); zf.inputs[1].default_value = 190
    af = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(at.outputs[0], af.inputs[0]); af.inputs[1].default_value = 3.0 * espiral
    ad = no(nt, 'ShaderNodeMath', operation='ADD'); L.new(zf.outputs[0], ad.inputs[0]); L.new(af.outputs[0], ad.inputs[1])
    nz = no(nt, 'ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 3; nz.inputs['W'].default_value = seed
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    jit = no(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L.new(nz.outputs['Fac'], jit.inputs[0]); jit.inputs[1].default_value = 4.0; L.new(ad.outputs[0], jit.inputs[2])
    sn = no(nt, 'ShaderNodeMath', operation='SINE'); L.new(jit.outputs[0], sn.inputs[0])
    # ruído fino (grão)
    gr = no(nt, 'ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 260; gr.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], gr.inputs['Vector'])
    mx = no(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L.new(sn.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = .22 * aneis; L.new(gr.outputs['Fac'], mx.inputs[2])
    bump = no(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .32; bump.inputs['Distance'].default_value = .004
    L.new(mx.outputs[0], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    # cor: barro vermelho molhado, com manchas de barbotina
    mn = no(nt, 'ShaderNodeTexNoise'); mn.noise_dimensions = '4D'; mn.inputs['Scale'].default_value = 7; mn.inputs['Detail'].default_value = 8; mn.inputs['W'].default_value = seed + 3
    L.new(tc.outputs['Object'], mn.inputs['Vector'])
    rp = no(nt, 'ShaderNodeValToRGB'); L.new(mn.outputs['Fac'], rp.inputs[0])
    seco = 1 - molhado
    rp.color_ramp.elements[0].color = srgb('#8f4c3d' if molhado > .5 else '#a4644f'); rp.color_ramp.elements[0].position = .35
    rp.color_ramp.elements[1].color = srgb('#b06e5c' if molhado > .5 else '#b87a64'); rp.color_ramp.elements[1].position = .7
    L.new(rp.outputs[0], b.inputs['Base Color'])
    rr = no(nt, 'ShaderNodeMapRange'); L.new(mn.outputs['Fac'], rr.inputs[0])
    rr.inputs['To Min'].default_value = .14 + .45 * seco; rr.inputs['To Max'].default_value = .36 + .4 * seco
    L.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value = .06; b.inputs['Subsurface Radius'].default_value = (.02, .008, .005)
    b.inputs['Specular IOR Level'].default_value = .5 + .2 * molhado
    b.inputs['Coat Weight'].default_value = .35 * molhado; b.inputs['Coat Roughness'].default_value = .25
    return m

def material_torno(seed):
    m = bpy.data.materials.new('torno'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = no(nt, 'ShaderNodeTexCoord'); sep = no(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    x2 = no(nt, 'ShaderNodeVectorMath', operation='LENGTH')
    cxy = no(nt, 'ShaderNodeCombineXYZ'); L.new(sep.outputs['X'], cxy.inputs['X']); L.new(sep.outputs['Y'], cxy.inputs['Y']); L.new(cxy.outputs[0], x2.inputs[0])
    at = no(nt, 'ShaderNodeMath', operation='ARCTAN2'); L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
    # sulcos concêntricos
    rf = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(x2.outputs['Value'], rf.inputs[0]); rf.inputs[1].default_value = 140
    sn = no(nt, 'ShaderNodeMath', operation='SINE'); L.new(rf.outputs[0], sn.inputs[0])
    bump = no(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .25; bump.inputs['Distance'].default_value = .002; L.new(sn.outputs[0], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    # barbotina espalhada em círculos
    v = no(nt, 'ShaderNodeCombineXYZ'); rs = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(x2.outputs['Value'], rs.inputs[0]); rs.inputs[1].default_value = 14
    asn = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(at.outputs[0], asn.inputs[0]); asn.inputs[1].default_value = .35
    L.new(rs.outputs[0], v.inputs['X']); L.new(asn.outputs[0], v.inputs['Y']); v.inputs['Z'].default_value = seed
    nz = no(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 9; nz.inputs['Roughness'].default_value = .62; L.new(v.outputs[0], nz.inputs['Vector'])
    rp = no(nt, 'ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], rp.inputs[0]); rp.color_ramp.elements[0].position = .56; rp.color_ramp.elements[1].position = .66
    mixc = no(nt, 'ShaderNodeMix', data_type='RGBA'); L.new(rp.outputs[0], mixc.inputs['Factor'])
    mixc.inputs['A'].default_value = srgb('#8e9196'); mixc.inputs['B'].default_value = srgb('#ad6a57')
    L.new(mixc.outputs['Result'], b.inputs['Base Color'])
    mr = no(nt, 'ShaderNodeMix', data_type='FLOAT'); L.new(rp.outputs[0], mr.inputs['Factor']); mr.inputs['A'].default_value = .32; mr.inputs['B'].default_value = .3
    L.new(mr.outputs['Result'], b.inputs['Roughness'])
    mm = no(nt, 'ShaderNodeMix', data_type='FLOAT'); L.new(rp.outputs[0], mm.inputs['Factor']); mm.inputs['A'].default_value = .85; mm.inputs['B'].default_value = 0
    L.new(mm.outputs['Result'], b.inputs['Metallic'])
    return m

def malha(perfil, ond, seed, S=192):
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    verts = []; faces = []; n = len(perfil); H = max(p[1] for p in perfil) or 1
    for i, (r, z) in enumerate(perfil):
        for s in range(S):
            th = s / S * 2 * math.pi
            w = 1 + ond * (math.sin(3 * th + ph[0]) * .6 + math.sin(5 * th + ph[1]) * .3 + math.sin(2 * th + ph[2] + z * 6) * .5) * (.3 + .7 * z / H)
            verts.append((r * w * math.cos(th), r * w * math.sin(th), z * (1 + ond * .3 * math.sin(4 * th + ph[3]) * (z / H) ** 4)))
    for i in range(n - 1):
        for s in range(S):
            a = i * S + s; b = i * S + (s + 1) % S
            faces.append((a, b, b + S, a + S))
    me = bpy.data.meshes.new('peca'); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def cena(i):
    limpa()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 4
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = srgb('#efe6da'); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    perfil, molhado, aneis, esp, ond, nome = E[i]
    seed = 11 + i
    # peça
    ob = bpy.data.objects.new('peca', malha(perfil, ond, seed)); sc.collection.objects.link(ob)
    ob.data.materials.append(material_barro(molhado, aneis, esp, seed * .37))
    ob.location.z = .0
    # cabeça do torno
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=1.15, depth=.1, location=(0, 0, -.05))
    hd = bpy.context.active_object; hd.data.materials.append(material_torno(seed * 1.7))
    bev = hd.modifiers.new('b', 'BEVEL'); bev.width = .02; bev.segments = 4
    for p in hd.data.polygons: p.use_smooth = True
    hd.rotation_euler.z = random.Random(seed).uniform(0, 6.28)
    # chão que só recebe sombra
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -.42)); fl = bpy.context.active_object; fl.is_shadow_catcher = True
    # base do torno (eixo escondido) — um cilindro escuro curto
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.35, depth=.32, location=(0, 0, -.26)); sh = bpy.context.active_object
    mt = bpy.data.materials.new('eixo'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = srgb('#3a3634'); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5; sh.data.materials.append(mt)
    # luzes de estúdio
    def area(loc, energia, tam, cor='#fff4ea'):
        d = bpy.data.lights.new('l', 'AREA'); d.energy = energia; d.size = tam; d.color = srgb(cor)[:3]
        o = bpy.data.objects.new('l', d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-3.2, -2.6, 3.8), 520, 2.6)
    area((3.4, -2.2, 1.6), 110, 2.0, '#f2f4ff')
    area((.6, 3.2, 3.2), 330, 1.6, '#ffe2d2')
    # câmera
    cd = bpy.data.cameras.new('c'); cd.lens = 66; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -4.9, 2.05); cam.rotation_euler = (Vector((0, 0, .5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'torno-{i:02d}.png'); sc.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    qs = [int(a) for a in sys.argv[1:]] or list(range(len(E)))
    for i in qs:
        cena(i); print('ok', i, E[i][5], flush=True)
