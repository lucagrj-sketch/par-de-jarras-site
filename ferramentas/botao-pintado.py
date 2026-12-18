# Botões pintados à mão (pincel com cerdas), em quadros de stop-motion.
# Gera assets/btn-<nome>.webp: tira vertical de QUADROS quadros; o último é o botão pronto.
# Uso: python3 ferramentas/botao-pintado.py
import math, random, io
import numpy as np, cairocffi as cairo
from PIL import Image

W, H, B, S = 300, 68, 12, 2          # botão 300x68 (CSS), sobra 12px em volta, escala 2x
CW, CH = (W + 2*B)*S, (H + 2*B)*S
QUADROS = 7

def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))
def tom(c, d): return tuple(min(1, max(0, v + d)) for v in c)

def pinc(ctx, pts, hw, cor, rng, tmax=1.0, seca=.28, nucleo=.78, cerda=2.6, redondo=0):
    """Pincelada: centro (pts Nx2), meia largura (hw N), até a fração tmax do caminho."""
    pts = np.asarray(pts, float); hw = np.asarray(hw, float); n = len(pts)
    tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
    ts = np.linspace(0, 1, n); fim = max(2, int(tmax*(n-1)) + 1)
    cor = hexrgb(cor)
    # miolo sólido (o texto fica sempre legível)
    a, b = int(.05*n), min(fim, int(.82*n))
    if b - a > 2:
        ctx.set_source_rgb(*cor)
        ctx.move_to(*(pts[a] + nr[a]*hw[a]*nucleo))
        for i in range(a, b): ctx.line_to(*(pts[i] + nr[i]*hw[i]*nucleo))
        for i in range(b-1, a-1, -1): ctx.line_to(*(pts[i] - nr[i]*hw[i]*nucleo))
        ctx.close_path(); ctx.fill()
    nb = max(10, int(hw.max()*2/(cerda*.62)))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for k in range(nb):
        o = -1 + 2*(k + rng.random())/nb
        al = rng.uniform(.8, 1); c = tom(cor, rng.uniform(-.045, .06))
        ctx.set_line_width(cerda*rng.uniform(.8, 1.25))
        t0 = rng.uniform(0, .01) + .04*(1 - math.sqrt(max(0, 1 - o*o)))*redondo
        t1 = 1 - rng.uniform(0, .16)*(.35 + abs(o))
        fase, freq = rng.uniform(0, 6.28), rng.uniform(2, 5)
        lim = 1 - seca*rng.uniform(.5, 1.2)
        ctx.set_source_rgba(*c, al)
        des = False
        for i in range(fim):
            t = ts[i]
            ok = t0 <= t <= t1
            if ok and t > lim:   # pincel secando: falhas na ponta
                ok = math.sin(t*28*freq + fase) + rng.uniform(-.6, .6) > (t - lim)/(1 - lim)*1.6 - .9
            if ok:
                oo = o + .035*math.sin(t*freq*6 + fase)
                p = pts[i] + nr[i]*hw[i]*oo
                if des: ctx.line_to(*p)
                else: ctx.move_to(*p); des = True
            elif des:
                ctx.stroke(); des = False
        if des: ctx.stroke()

def linha(x0, y0, x1, y1, n=160, onda=0, rng=None):
    t = np.linspace(0, 1, n); f = rng.uniform(0, 6) if rng else 0
    return np.stack([x0 + (x1-x0)*t, y0 + (y1-y0)*t + onda*np.sin(t*math.pi*1.3 + f)], 1)

def pilula(inset=0, n=260, rng=None, ruido=0):
    """Contorno da pílula (sentido horário a partir da esquerda), em px do canvas."""
    r = H/2 - inset; x0, x1 = B + H/2, B + W - H/2; cy = B + H/2
    L = 2*(x1-x0) + 2*math.pi*r; out = []
    for i in range(n):
        s = i/n*L
        if s < math.pi*r/2*0 + (x1-x0) and False: pass
        # percurso: arco esquerdo (de baixo p/ cima), topo, arco direito, base
        a1 = math.pi*r; seg = [a1, x1-x0, a1, x1-x0]
        if s < seg[0]:
            a = math.pi/2 + s/r; p = (x0 + r*math.cos(a), cy + r*math.sin(a))
        elif s < seg[0]+seg[1]:
            p = (x0 + (s-seg[0]), cy - r)
        elif s < seg[0]+seg[1]+seg[2]:
            a = -math.pi/2 + (s-seg[0]-seg[1])/r; p = (x1 + r*math.cos(a), cy + r*math.sin(a))
        else:
            p = (x1 - (s-seg[0]-seg[1]-seg[2]), cy + r)
        out.append(p)
    out = np.array(out)*S
    if ruido:
        c = out.mean(0); v = out - c; d = np.linalg.norm(v, axis=1)[:, None]
        k = np.arange(n); f = [rng.uniform(0, 6) for _ in range(3)]
        w = ruido*S*(np.sin(k/n*2*math.pi*3 + f[0])*.5 + np.sin(k/n*2*math.pi*7 + f[1])*.3 + np.sin(k/n*2*math.pi*13 + f[2])*.2)
        out = out + v/d*w[:, None]
    return out

def fundo(ctx, cor, rng):
    p = pilula()
    ctx.set_source_rgb(*hexrgb(cor)); ctx.move_to(*p[0])
    for q in p[1:]: ctx.line_to(*q)
    ctx.close_path(); ctx.fill_preserve()
    return p

def quadro(desenho, k, semente):
    if getattr(desenho, 'raster', None):
        base = pincelada_raster(desenho.raster, 1, random.Random(semente))
        if k == 0: return base
        demao = pincelada_raster(desenho.demao, k/(QUADROS-1), random.Random(semente))
        base.alpha_composite(demao); return base
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH); ctx = cairo.Context(sf)
    desenho(ctx, (k+1)/QUADROS, random.Random(semente))
    buf = np.frombuffer(sf.get_data(), np.uint8).reshape(CH, CW, 4).copy()
    a = buf[..., 3:4].astype(np.float32); rgb = buf[..., [2, 1, 0]].astype(np.float32)
    rgb = np.where(a > 0, rgb*255/np.maximum(a, 1), 0)
    return Image.fromarray(np.concatenate([rgb, a], 2).clip(0, 255).astype(np.uint8), 'RGBA')

def salva(nome, desenho, semente):
    fr = [quadro(desenho, k, semente) for k in range(QUADROS)]
    tira = Image.new('RGBA', (CW, CH*QUADROS))
    for k, f in enumerate(fr): tira.paste(f, (0, CH*k))
    tira.save(f'assets/btn-{nome}.webp', quality=88, method=6)
    fr[-1].save(f'/tmp/btn-{nome}.png')

def ruido1(n, rng, escalas):
    x = np.zeros(n)
    for k, a in escalas:
        pts = np.array([rng.uniform(-1, 1) for _ in range(k + 2)])
        x += a*np.interp(np.linspace(0, k + 1, n), np.arange(k + 2), pts)
    return x

def pincelada_raster(cor, p, rng):
    cor = np.array(hexrgb(cor))
    xs = (np.arange(CW) + .5)/S - B; ys = (np.arange(CH) + .5)/S - B   # px do botão
    X, Y = np.meshgrid(xs, ys)
    x0, x1 = 5, W - 3
    u = (X - x0)/(x1 - x0)
    uu = np.linspace(-.1, 1.1, 1200)
    cy = 34 + 1.6*np.sin(uu*3.1 + rng.uniform(0, 6)) + .6*ruido1(1200, rng, [(6, 1)])
    top = 29.5 + 1.4*ruido1(1200, rng, [(5, 1), (40, .35), (140, .18)])
    bot = 29.5 + 1.4*ruido1(1200, rng, [(5, 1), (40, .35), (140, .18)])
    uc = np.clip(u, -.1, 1.1)
    C = np.interp(uc, uu, cy); T = np.interp(uc, uu, top); Bo = np.interp(uc, uu, bot)
    dy = Y - C
    v = np.where(dy < 0, dy/T, dy/Bo)                  # -1..1 atravessando a pincelada
    hpx = np.where(dy < 0, T, Bo)
    borda = np.clip((1 - np.abs(v))*hpx*S + .5, 0, 1)  # antialias da borda
    vv = np.linspace(-1.2, 1.2, 900)
    est = ruido1(900, rng, [(18, .5), (70, .35), (220, .25)])           # estrias das cerdas
    est2 = ruido1(900, rng, [(25, .6), (90, .4), (260, .3)])
    deriva = .015*np.sin(u*7 + 1)
    vs = np.clip(v + deriva, -1.2, 1.2)
    E = np.interp(vs, vv, est); E2 = np.interp(vs, vv, est2)
    # começo arredondado (o pincel encosta) e ponta de cada cerda
    ini = .028*(1 - np.sqrt(np.clip(1 - v*v, 0, 1))) + .004*np.interp(vs, vv, ruido1(900, rng, [(60, 1)]))
    fimc = .995 - .05*np.abs(v)**2 - .03*(np.interp(vs, vv, ruido1(900, rng, [(40, 1), (160, .5)])) + 1)
    a = borda*np.clip((u - ini)*(x1 - x0)*S + .5, 0, 1)
    # pincel secando: falhas compridas nas estrias perto do fim
    seca = np.clip((u - .8)/(fimc - .8), 0, 1.4)
    lim = E2*.9 + .25*np.sin(u*60 + E2*9)
    a *= np.where(seca > 0, np.clip((lim - (seca*1.9 - 1))*6, 0, 1), 1)
    a *= np.clip((fimc - u)*(x1 - x0)*S*.6, 0, 1)
    # pintando: a cabeça do pincel avança da esquerda pra direita
    if p < 1:
        frente = p*1.02 - .02*(1 - np.sqrt(np.clip(1 - v*v, 0, 1)))
        a *= np.clip((frente - u)*(x1 - x0)*S*.5, 0, 1)
    tomv = 1 + .09*E + .04*np.sin(u*2.5 + v*2)
    rgb = np.clip(cor[None, None, :]*tomv[..., None], 0, 1)
    img = np.concatenate([rgb*255, a[..., None]*255], 2).clip(0, 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')

# A · pincelada: uma demão só, de ponta a ponta
def pincelada(cor, demao):
    def d(ctx, p, rng):
        cx = B*S
        pts = linha(cx + 6*S, (B + 33)*S, cx + (W - 4)*S, (B + 35)*S, onda=2*S, rng=rng)
        t = np.linspace(0, 1, len(pts))
        hw = (29 + 2*np.sin(t*math.pi*2.2 + 1)) * S
        pinc(ctx, pts, hw, cor, rng, tmax=p, seca=.2, nucleo=.6, cerda=4.2*S, redondo=1)
    d.raster = cor; d.demao = demao
    return d

def tom_hex(h, d): return '#%02x%02x%02x' % tuple(int(v*255) for v in tom(hexrgb(h), d))

# B · borda do prato: tracinhos pintados em volta, como o prato verde
def borda(cor_traco, cor_fundo='#f7f0e6'):
    def d(ctx, p, rng):
        fundo(ctx, cor_fundo, rng); ctx.new_path()
        perc = pilula(inset=8.5, n=600)
        n = 34; idx = (np.arange(n)/n*len(perc)).astype(int)
        c = np.array([(B + W/2)*S, (B + H/2)*S])
        mostra = int(round(p*n))
        for j, i in enumerate(idx[:mostra]):
            q = perc[i]; tg = perc[(i+3) % len(perc)] - perc[i-3]; tg /= np.linalg.norm(tg)
            nr = np.array([-tg[1], tg[0]])  # para fora
            if np.dot(nr, q - c) < 0: nr = -nr
            ang = rng.uniform(-.18, .18); ca, sa = math.cos(ang), math.sin(ang)
            nr = np.array([nr[0]*ca - nr[1]*sa, nr[0]*sa + nr[1]*ca])
            comp = rng.uniform(9, 12.5)*S
            a = q + nr*comp*.5; b = q - nr*comp*.5
            pts = np.linspace(a, b, 40)
            t = np.linspace(0, 1, 40)
            hw = rng.uniform(2.3, 3)*S*np.clip(1.15 - t*.55, .45, 1)
            pinc(ctx, pts, hw, cor_traco, rng, seca=.35, nucleo=.55, cerda=1.8)
    return d

# C · listras do prato rosa, com o filete do aro
def listras(cor_listra, cor_aro, cor_fundo='#f7f0e6'):
    def d(ctx, p, rng):
        cont = fundo(ctx, cor_fundo, rng); ctx.save(); ctx.clip(); ctx.new_path()
        n = 9; passo = (W + 40)/n
        mostra = int(round(p*n))
        for j in range(min(mostra, n)):
            x = B + 4 + j*passo + rng.uniform(-3, 3)
            pts = linha((x + 16)*S, (B - 6)*S, (x - 16)*S, (B + H + 6)*S, n=90, onda=1.2*S, rng=rng)
            hw = np.full(len(pts), rng.uniform(8, 10)*S)
            pinc(ctx, pts, hw, cor_listra, rng, seca=.3, nucleo=.7, cerda=2.2)
        ctx.restore()
        perc = pilula(inset=2.2, n=500)
        perc = np.concatenate([perc[420:], perc[:432]])
        pinc(ctx, perc, np.full(len(perc), 2.1*S), cor_aro, random.Random(77), tmax=p, seca=0, nucleo=.7, cerda=1.7)
    return d

if __name__ == '__main__':
    salva('pinc-vinho', pincelada('#5c1322', '#7d1d30'), 11)
    salva('pinc-rosa', pincelada('#eba3a7', '#e08990'), 23)
    salva('borda-verde', borda('#3f4a1c'), 5)
    salva('borda-vinho', borda('#5c1322'), 8)
    salva('listra-rosa', listras('#efb4b6', '#5c1322'), 3)
    salva('listra-verde', listras('#cfd6b4', '#3f4a1c'), 6)
    print('ok')
