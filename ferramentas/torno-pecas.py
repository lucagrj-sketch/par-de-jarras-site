"""As 4 peças cruas do ateliê subindo no torno, em stop motion (Blender Cycles).
Uso: python3.11 torno2.py PECA [quadros...]     PECA: copo | xicara | jarra | caneca
Saída: quadros/PECA-NN.png (RGBA, fundo transparente com sombra)
O perfil de cada peça vem das fotos (perfis.json, gerado por ferramentas/perfis.py).
"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, 'quadros'); os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('RES', 720)); SAMPLES = int(os.environ.get('SAMPLES', 32))
PF = json.load(open(os.path.join(AQUI, 'perfis.json')))

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)
def mixhex(a, b, t):
    A = [int(a[i:i+2], 16) for i in (1, 3, 5)]; B = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#' + ''.join('%02x' % round(x + (y - x) * t) for x, y in zip(A, B))

# ---------- perfis ----------
def reamostra(pts, n):
    """n pontos igualmente espaçados ao longo da polilinha."""
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    L = d[-1] or 1; out = []; j = 0
    for k in range(n):
        t = k / (n - 1) * L
        while j < len(d) - 2 and d[j + 1] < t: j += 1
        seg = (d[j + 1] - d[j]) or 1; f = (t - d[j]) / seg
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f))
    return out

NO, NI = 56, 36   # pontos externos, internos
def forma(externo, interno):
    return reamostra(externo, NO), reamostra(interno, NI)

def peca_final(k, sc):
    p = PF[k]; prof = [(r * sc, z * sc) for r, z in p['perfil']]
    H = prof[-1][1]; t = .045 if k != 'jarra' else .05
    ext = [(0, 0), (prof[0][0] * .9, 0)] + prof[1:] + [(prof[-1][0] - t * .45, H + t * .35)]
    inn = [(prof[-1][0] - t, H)] + [(max(.02, r - t), z) for r, z in reversed(prof[3:-1])] + [(prof[2][0] * .55, .09), (0, .085)]
    return forma(ext, inn), H

def cilindro(rc, h, t=.06, base=1.0):
    ext = [(0, 0), (rc * 1.06 * base, 0), (rc * 1.03, h * .08), (rc, h * .3), (rc, h * .97), (rc - t * .45, h + t * .3)]
    inn = [(rc - t, h), (rc - t, h * .5), (rc - t * 1.05, .16), ((rc - t) * .6, .1), (0, .095)]
    return forma(ext, inn)

def domo(rd, hd):
    ext = [(rd * math.sqrt(max(0, 1 - (z / hd) ** 2.4)) * (1 + .04 * (z / hd < .1)), z) for z in [hd * i / 30 for i in range(31)]]
    ext = [(0, 0)] + ext
    inn = [(0, hd)] * 2
    return forma(ext, inn)

def aberto(rd, hd, buraco, piso, borda=.0):
    ext = [(0, 0), (rd * 1.02, 0), (rd * 1.03, hd * .15), (rd, hd * .7), (rd * .92, hd * .95), (buraco + (rd - buraco) * .45, hd + borda)]
    inn = [(buraco, hd * .96), (buraco * .97, hd * .6), (buraco * .9, piso + .06), (buraco * .5, piso + .01), (0, piso)]
    return forma(ext, inn)

def lerp_forma(A, B, t):
    return tuple([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(A[i], B[i])] for i in (0, 1))

ESCALA = {'copo': .95 / 510, 'jarra': 1.0 / 559, 'caneca': .86 / 434, 'xicara': .5 / 240}

def roteiro(k):
    """Lista de quadros: (forma, molhado, aneis, extras, nome)."""
    sc = ESCALA[k]; (fin, H) = peca_final(k, sc)
    rs = [r for r, z in PF[k]['perfil']]; rc = sorted(rs)[len(rs) // 2] * sc
    if k == 'caneca': rc *= .82
    vol = rc * rc * H
    rd = rc * 1.28; hd = max(.32, min(.55, vol / (rd * rd) * .95))
    K = [
        ('centrar', domo(rd, hd), .2),
        ('abrir', aberto(rd * .97, hd * 1.02, rd * .3, .16), .3),
        ('abrir o piso', aberto(rc + .07, hd * 1.08, rc - .12, .1, .02), .45),
        ('1ª puxada', cilindro(rc, H * .55, .1), .75),
        ('2ª puxada', cilindro(rc * .99, H * .8, .075), .9),
        ('3ª puxada', cilindro(rc * .98, H * 1.0, .055), 1),
        ('dar forma', None, 1),
        ('forma final', fin, 1),
    ]
    K[6] = ('dar forma', lerp_forma(K[5][1], fin, .55), 1)
    q = []
    for a, b in zip(K, K[1:]):
        q.append((a[1], 1, a[2], {}, a[0]))
        meio = 3 if a[0] in ('centrar', 'abrir o piso') else 2
        for m in range(1, meio + 1):
            t = m / (meio + 1); q.append((lerp_forma(a[1], b[1], t), 1, a[2] + (b[2] - a[2]) * t, {}, a[0] + '+'))
    q.append((fin, 1, 1, {}, 'forma final'))
    # acabamento aos poucos: nada surge do nada
    fim = {}
    if k in ('jarra', 'caneca'):
        for t in (.2, .45, .7, 1):   # a alça vai sendo colada, de cima para baixo
            ex = {'alca': t}
            if k == 'jarra': ex['bico'] = t
            q.append((fin, 1, .9, ex, 'alça')); fim = ex
    if k == 'jarra':
        for dz in (.32, .12, 0):     # a tampa desce até encaixar
            ex = {'alca': 1, 'bico': 1, 'tampa': dz}; q.append((fin, 1, .9, ex, 'tampa')); fim = ex
    if k == 'xicara':
        for t in (.35, .7, 1):       # a marca do dedo vai afundando
            ex = {'dedo': t}; q.append((fin, 1, .9, ex, 'dedo')); fim = ex
    q.append((fin, .5, .6, dict(fim), 'secando'))
    q.append((fin, 0, .25, dict(fim, seca=1), 'seca'))
    if os.environ.get('VIDA'):   # a vida inteira da peça: queima, pintura, esmalte e pronta
        f = dict(fim, fase=1)
        for nome, ex in [('forno', dict(calor=1)), ('forno', dict(calor=.4)), ('biscoito', dict(bisc=1)),
                         ('pintura', dict(bisc=1, banda=.5)), ('pintura', dict(bisc=1, banda=1)),
                         ('pintura', dict(bisc=1, banda=1, pint=.3)), ('pintura', dict(bisc=1, banda=1, pint=.65)), ('pintura', dict(bisc=1, banda=1, pint=1)),
                         ('esmalte', dict(bisc=1, banda=1, pint=1, esm=.5)), ('esmalte', dict(bisc=1, banda=1, pint=1, esm=1)),
                         ('2ª queima', dict(bisc=1, banda=1, pint=1, esm=1, calor=.9)),
                         ('pronta', dict(bisc=1, banda=1, pint=1, brilho=1)), ('pronta', dict(bisc=1, banda=1, pint=1, brilho=1))]:
            q.append((fin, 0, .25, dict(f, **ex), nome))
    return q, sc, H

# ---------- cena ----------
def no(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k_, v in kw.items(): setattr(n, k_, v)
    return n

def material_barro(molhado, aneis, seed):
    m = bpy.data.materials.new('barro'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = no(nt, 'ShaderNodeTexCoord'); sep = no(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    zf = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(sep.outputs['Z'], zf.inputs[0]); zf.inputs[1].default_value = 175
    nz = no(nt, 'ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 3; nz.inputs['W'].default_value = seed; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    jit = no(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L.new(nz.outputs['Fac'], jit.inputs[0]); jit.inputs[1].default_value = 3.0; L.new(zf.outputs[0], jit.inputs[2])
    sn = no(nt, 'ShaderNodeMath', operation='SINE'); L.new(jit.outputs[0], sn.inputs[0])
    gr = no(nt, 'ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 320; gr.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], gr.inputs['Vector'])
    mx = no(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L.new(sn.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = .18 * aneis; L.new(gr.outputs['Fac'], mx.inputs[2])
    bump = no(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .2 + .08 * molhado; bump.inputs['Distance'].default_value = .004
    L.new(mx.outputs[0], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    mn = no(nt, 'ShaderNodeTexNoise'); mn.noise_dimensions = '4D'; mn.inputs['Scale'].default_value = 5; mn.inputs['Detail'].default_value = 4; mn.inputs['W'].default_value = seed + 3
    L.new(tc.outputs['Object'], mn.inputs['Vector'])
    rp = no(nt, 'ShaderNodeValToRGB'); L.new(mn.outputs['Fac'], rp.inputs[0])
    # cor do barro tirada das fotos: seco = pêssego claro; molhado = o mesmo barro, mais escuro e saturado
    c1, c2 = mixhex('#c9976f', '#99674a', molhado), mixhex('#c08e67', '#a26e50', molhado)
    rp.color_ramp.elements[0].color = srgb(c1); rp.color_ramp.elements[0].position = .3
    rp.color_ramp.elements[1].color = srgb(c2); rp.color_ramp.elements[1].position = .7
    L.new(rp.outputs[0], b.inputs['Base Color'])
    rr = no(nt, 'ShaderNodeMapRange'); L.new(mn.outputs['Fac'], rr.inputs[0])
    rr.inputs['To Min'].default_value, rr.inputs['To Max'].default_value = (.78 - .58 * molhado, .9 - .56 * molhado)
    L.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value = .05; b.inputs['Subsurface Radius'].default_value = (.02, .008, .005)
    b.inputs['Specular IOR Level'].default_value = .3 + .25 * molhado
    b.inputs['Coat Weight'].default_value = .22 * molhado; b.inputs['Coat Roughness'].default_value = .3
    return m

def material_fase(ex, seed, H, parte='corpo'):
    """Barro seco que vira biscoito, é pintado (filete vinho na boca e traços verdes), esmaltado e queimado."""
    m = bpy.data.materials.new('fase'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = no(nt, 'ShaderNodeTexCoord'); sep = no(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def val(v):
        n = no(nt, 'ShaderNodeValue'); n.outputs[0].default_value = v; return n.outputs[0]
    def op(o, a, b_=None, c=None):
        n = no(nt, 'ShaderNodeMath', operation=o)
        for i_, x in enumerate((a, b_, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i_].default_value = x
            else: L.new(x, n.inputs[i_])
        return n.outputs[0]
    def mixc(f, a, b_):
        n = no(nt, 'ShaderNodeMix', data_type='RGBA')
        if isinstance(f, (int, float)): n.inputs['Factor'].default_value = f
        else: L.new(f, n.inputs['Factor'])
        for nm, x in (('A', a), ('B', b_)):
            if isinstance(x, str): n.inputs[nm].default_value = srgb(x)
            else: L.new(x, n.inputs[nm])
        return n.outputs['Result']
    Z = sep.outputs['Z']; ang = op('ARCTAN2', sep.outputs['Y'], sep.outputs['X'])
    nz = no(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    nzf = no(nt, 'ShaderNodeTexNoise'); nzf.inputs['Scale'].default_value = 60; nzf.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], nzf.inputs['Vector'])
    bisc = ex.get('bisc', 0)
    base = mixc(nz.outputs['Fac'], mixhex('#c9976f', '#d2a081', bisc), mixhex('#c08e67', '#c9946f', bisc))
    cor = base
    # filete vinho na boca da peça (pintado com o torno girando)
    if ex.get('banda') and parte != 'alca':
        if parte == 'tampa': mb = val(1)
        else:
            w = op('MULTIPLY_ADD', nzf.outputs['Fac'], .012, Z)
            mb = op('MULTIPLY', op('GREATER_THAN', w, H * .875), op('LESS_THAN', w, H * .935))
        # a banda vai sendo fechada em volta
        vol = op('LESS_THAN', op('DIVIDE', op('ADD', ang, math.pi), 2 * math.pi), ex['banda'] + .001)
        cor = mixc(op('MULTIPLY', mb, vol), cor, '#45091a')
    # traços verdes em volta do corpo, um a um
    if ex.get('pint') and parte == 'corpo':
        N = 16
        fr = op('FRACT', op('MULTIPLY_ADD', op('ADD', ang, math.pi), N / (2 * math.pi), op('MULTIPLY', nzf.outputs['Fac'], .25)))
        larg = op('LESS_THAN', op('ABSOLUTE', op('SUBTRACT', fr, .5)), .17)
        zz = op('MULTIPLY_ADD', nz.outputs['Fac'], .05, Z)
        idx = op('FLOOR', op('MULTIPLY', op('ADD', ang, math.pi), N / (2 * math.pi)))
        # cada traço é puxado de cima para baixo, um depois do outro
        prog = op('MINIMUM', op('MAXIMUM', op('SUBTRACT', N * ex['pint'], idx), 0), 1)
        topo, pe = H * .74, H * .38
        alt = op('MULTIPLY', op('GREATER_THAN', zz, op('MULTIPLY_ADD', prog, -(topo - pe), topo)), op('LESS_THAN', zz, topo))
        mp = op('MULTIPLY', larg, alt)
        verde = mixc(nzf.outputs['Fac'], '#26300d', '#343f15')
        cor = mixc(mp, cor, verde)
    vidro = ex.get('vidro', 1 if ex.get('brilho') else 0)
    # esmalte cru: camada branca e farinhenta que cobre de baixo para cima; na 2ª queima ela vira vidro transparente
    if ex.get('esm'):
        lim = H * 1.15 * ex['esm'] if parte == 'corpo' else (10 if ex['esm'] >= 1 else -10)
        me_ = op('LESS_THAN', op('MULTIPLY_ADD', nz.outputs['Fac'], .06, Z), lim)
        cor = mixc(op('MULTIPLY', me_, .88 * (1 - vidro)), cor, '#ece6da')
    rough = .9 + (.07 - .9) * vidro
    b.inputs['Coat Weight'].default_value = vidro; b.inputs['Coat Roughness'].default_value = .04
    b.inputs['Specular IOR Level'].default_value = .25 + .35 * vidro
    L.new(cor, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    # no forno: a peça fica em brasa
    if ex.get('calor'):
        L.new(mixc(.7 * ex['calor'], cor, '#3a1a10'), b.inputs['Base Color'])   # em brasa: a cor some no brilho
        em = mixc(nz.outputs['Fac'], '#ff3a08', '#ff7a1a')
        L.new(em, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.2 * ex['calor'] ** 1.4
    return m

def material_torno(seed):
    m = bpy.data.materials.new('torno'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = no(nt, 'ShaderNodeTexCoord'); sep = no(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    cxy = no(nt, 'ShaderNodeCombineXYZ'); L.new(sep.outputs['X'], cxy.inputs['X']); L.new(sep.outputs['Y'], cxy.inputs['Y'])
    rl = no(nt, 'ShaderNodeVectorMath', operation='LENGTH'); L.new(cxy.outputs[0], rl.inputs[0])
    at = no(nt, 'ShaderNodeMath', operation='ARCTAN2'); L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
    rf = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(rl.outputs['Value'], rf.inputs[0]); rf.inputs[1].default_value = 140
    sn = no(nt, 'ShaderNodeMath', operation='SINE'); L.new(rf.outputs[0], sn.inputs[0])
    bump = no(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .22; bump.inputs['Distance'].default_value = .002; L.new(sn.outputs[0], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    v = no(nt, 'ShaderNodeCombineXYZ'); rs = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(rl.outputs['Value'], rs.inputs[0]); rs.inputs[1].default_value = 14
    asn = no(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(at.outputs[0], asn.inputs[0]); asn.inputs[1].default_value = .35
    L.new(rs.outputs[0], v.inputs['X']); L.new(asn.outputs[0], v.inputs['Y']); v.inputs['Z'].default_value = seed
    nz = no(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 9; nz.inputs['Roughness'].default_value = .62; L.new(v.outputs[0], nz.inputs['Vector'])
    rp = no(nt, 'ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], rp.inputs[0]); rp.color_ramp.elements[0].position = .52; rp.color_ramp.elements[1].position = .63
    mixc = no(nt, 'ShaderNodeMix', data_type='RGBA'); L.new(rp.outputs[0], mixc.inputs['Factor'])
    mixc.inputs['A'].default_value = srgb('#8e9196'); mixc.inputs['B'].default_value = srgb('#a06a4c')
    L.new(mixc.outputs['Result'], b.inputs['Base Color'])
    mr = no(nt, 'ShaderNodeMix', data_type='FLOAT'); L.new(rp.outputs[0], mr.inputs['Factor']); mr.inputs['A'].default_value = .32; mr.inputs['B'].default_value = .28
    L.new(mr.outputs['Result'], b.inputs['Roughness'])
    mm = no(nt, 'ShaderNodeMix', data_type='FLOAT'); L.new(rp.outputs[0], mm.inputs['Factor']); mm.inputs['A'].default_value = .85; mm.inputs['B'].default_value = 0
    L.new(mm.outputs['Result'], b.inputs['Metallic'])
    return m

def malha(perfil, seed, H, deforma=None, S=192):
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    verts = []; faces = []; n = len(perfil); Hm = max(.2, max(p[1] for p in perfil))
    for i, (r, z) in enumerate(perfil):
        for s in range(S):
            th = s / S * 2 * math.pi
            w = 1 + .006 * (math.sin(3 * th + ph[0]) + .6 * math.sin(5 * th + ph[1])) * (.3 + .7 * z / Hm)
            rr = r * w; zz = z
            if deforma: rr, zz = deforma(th, rr, zz)
            verts.append((rr * math.cos(th), rr * math.sin(th), zz))
    for i in range(n - 1):
        for s in range(S):
            a = i * S + s; b = i * S + (s + 1) % S
            faces.append((a, b, b + S, a + S))
    me = bpy.data.meshes.new('peca'); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def tubo(pontos, raio, mat):
    cu = bpy.data.curves.new('alca', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = raio; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pontos) - 1)
    for p, c in zip(sp.points, pontos): p.co = (c[0], c[1], c[2], 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    ob = bpy.data.objects.new('alca', cu); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(mat)
    return ob

def px(k, sc, x, y):
    p = PF[k]; return ((x - p['x0']) * sc, (p['ybase'] - y) * sc)

def cena(k, i, q, sc, H):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s_ = bpy.context.scene
    s_.render.engine = 'CYCLES'; s_.cycles.seed = 3; s_.cycles.device = 'CPU'; s_.cycles.samples = SAMPLES; s_.cycles.use_denoising = True
    s_.render.resolution_x = s_.render.resolution_y = RES; s_.render.film_transparent = True
    s_.view_settings.view_transform = 'AgX'; s_.view_settings.look = 'AgX - Medium High Contrast'
    s_.cycles.max_bounces = 6
    w = bpy.data.worlds.new('w'); s_.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = srgb('#efe6da'); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    (ext, inn), molhado, aneis, extras, nome = q[i]
    if extras.get('calor') or os.environ.get('PADRAO'):   # no forno: sem o AgX, que lava o laranja da brasa
        s_.view_settings.view_transform = 'Standard'; s_.view_settings.look = 'None'; s_.view_settings.exposure = -.35
    perfil = ext + inn
    seed = 7 + len(k)
    giro = 0.0 if extras else -i * .42
    mat = material_fase(extras, seed, H) if extras.get('fase') else material_barro(molhado, aneis, seed * .31)
    mat_alca = material_fase(extras, seed, H, 'alca') if extras.get('fase') else mat
    mat_tampa = material_fase(extras, seed, H, 'tampa') if extras.get('fase') else mat
    z0 = 0
    def deforma(th, r, z):
        if extras.get('bico') and z > H * .9:  # bico da jarra, do lado esquerdo da foto
            d = (th - math.pi); d = math.atan2(math.sin(d), math.cos(d)); f = math.exp(-d * d / .06) * ((z - H * .9) / (H * .1)) ** 2 * extras['bico']
            return r + .11 * f, z + .02 * f
        if extras.get('dedo'):  # a marca do dedo na frente da xícara
            d = th - (-math.pi / 2); d = math.atan2(math.sin(d), math.cos(d)); f = math.exp(-d * d / .05 - ((z - H * .45) / (H * .17)) ** 2) * extras['dedo']
            return r - .07 * f, z
        return r, z
    ob = bpy.data.objects.new('peca', malha(perfil, seed, H, deforma)); s_.collection.objects.link(ob); ob.data.materials.append(mat); ob.location.z = z0; ob.rotation_euler.z = giro
    if extras.get('alca'):
        pts = PF[k]['direita']
        cen = [px(k, sc, x, y) for y, x in pts if x - PF[k]['x0'] > 0 and y > PF[k]['ytop'] + 25 and y < PF[k]['ybase'] - 30]
        cen = [c for c in cen if c[1] > .05]
        rad = (.05 if k == 'jarra' else .042)
        lin = [(x - rad * 1.05, 0, z) for x, z in cen]
        # entra no corpo nas pontas
        def rcorpo(z):  # raio da parede externa nessa altura
            pts_ = [(r * sc, zz * sc) for r, zz in PF[k]['perfil']]
            for (r0, z0_), (r1, z1_) in zip(pts_, pts_[1:]):
                if z0_ <= z <= z1_: return r0 + (r1 - r0) * (z - z0_) / max(1e-6, z1_ - z0_)
            return pts_[-1][0]
        a0, a1 = lin[0], lin[-1]
        lin = [(rcorpo(a0[2]) - .06, 0, a0[2]), (rcorpo(a0[2]) + .01, 0, a0[2])] + lin[1:-1] + [(rcorpo(a1[2]) + .01, 0, a1[2]), (rcorpo(a1[2]) - .06, 0, a1[2])]
        al = tubo(lin, rad, mat_alca); al.data.bevel_factor_mapping_end = 'SPLINE'; al.data.bevel_factor_end = extras['alca']
    if extras.get('tampa') is not None:
        rt = PF[k]['perfil'][-1][0] * sc
        tp = [(0, 0), (rt * .92, 0), (rt * 1.08, .005), (rt * 1.12, .03), (rt * 1.08, .052), (0, .055)]
        tob = bpy.data.objects.new('tampa', malha(reamostra(tp, 40), seed + 2, .06)); s_.collection.objects.link(tob); tob.data.materials.append(mat_tampa); tob.location.z = H - .01 + extras['tampa']
    # torno
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=1.15, depth=.1, location=(0, 0, -.05))
    hd = bpy.context.active_object; hd.data.materials.append(material_torno(seed * 1.7))
    bev = hd.modifiers.new('b', 'BEVEL'); bev.width = .02; bev.segments = 4
    for p in hd.data.polygons: p.use_smooth = True
    ang_roda = 1.3 - i * .42
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    s_.frame_set(1); hd.rotation_euler.z = ang_roda; hd.keyframe_insert('rotation_euler', index=2, frame=1)
    hd.rotation_euler.z = ang_roda - .9; hd.keyframe_insert('rotation_euler', index=2, frame=2)
    hd.cycles.motion_steps = 7
    if not extras:  # a peça gira junto enquanto é torneada
        ob.keyframe_insert('rotation_euler', index=2, frame=1); ob.rotation_euler.z = giro - .9; ob.keyframe_insert('rotation_euler', index=2, frame=2); ob.rotation_euler.z = giro
        ob.cycles.motion_steps = 5
    s_.frame_set(1)
    s_.render.use_motion_blur = True; s_.render.motion_blur_shutter = .6
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -.42)); bpy.context.active_object.is_shadow_catcher = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.35, depth=.32, location=(0, 0, -.26)); sh = bpy.context.active_object
    mt = bpy.data.materials.new('eixo'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = srgb('#3a3634'); sh.data.materials.append(mt)
    def area(loc, energia, tam, cor='#fff4ea'):
        d = bpy.data.lights.new('l', 'AREA'); d.energy = energia; d.size = tam; d.color = srgb(cor)[:3]
        o = bpy.data.objects.new('l', d); s_.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-3.2, -2.6, 3.8), 520, 2.6); area((3.4, -2.2, 1.6), 120, 2.0, '#f2f4ff'); area((.6, 3.2, 3.2), 300, 1.6, '#ffe8da')
    cd = bpy.data.cameras.new('c'); cd.lens = 64; cam = bpy.data.objects.new('c', cd); s_.collection.objects.link(cam); s_.camera = cam
    cam.location = (0, -4.9, 2.0); cam.rotation_euler = (Vector((0, 0, .48)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s_.render.filepath = os.path.join(OUT, f'{k}-{i:02d}.png'); s_.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    k = sys.argv[1]; q, sc, H = roteiro(k)
    qs = [int(a) for a in sys.argv[2:]] or list(range(len(q)))
    print(k, 'quadros', len(q), flush=True)
    for i in qs:
        cena(k, i, q, sc, H); print('ok', k, i, q[i][4], flush=True)
