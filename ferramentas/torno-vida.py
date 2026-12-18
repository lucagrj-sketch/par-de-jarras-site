# A vida inteira da jarra, quadro a quadro e sem pulos: do bolo de barro à peça esmaltada.
# Usa as funções de torno-pecas.py. Cada mudança acontece aos poucos (forma, alça, secagem,
# forno, pintura, esmalte). Gera quadros/vida-NNN.png; os que já existem são pulados.
# Uso: PADRAO=1 RES=600 SAMPLES=12 python3.11 torno-vida.py [inicio fim]
import os, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, 'torno-pecas.py')).read().split("if __name__ == '__main__':")[0]
src = src.replace("AQUI = os.path.dirname(os.path.abspath(__file__))", f"AQUI = {AQUI!r}")
exec(src)
os.environ.setdefault('PADRAO', '1')

def suave(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)

def roteiro_vida(k='jarra'):
    sc = ESCALA[k]; (fin, H) = peca_final(k, sc)
    rs = [r for r, z in PF[k]['perfil']]; rc = sorted(rs)[len(rs) // 2] * sc
    vol = rc * rc * H; rd = rc * 1.28; hd = max(.32, min(.55, vol / (rd * rd) * .95))
    K = [  # (nome, forma, anéis, quadros até a próxima)
        ('Barro', domo(rd * .8, hd * 1.35), .1, 14),
        ('Barro', domo(rd, hd), .2, 14),
        ('Torno', aberto(rd * .97, hd * 1.02, rd * .3, .16), .3, 14),
        ('Torno', aberto(rc + .07, hd * 1.08, rc - .12, .1, .02), .45, 16),
        ('Torno', cilindro(rc, H * .55, .1), .75, 14),
        ('Torno', cilindro(rc * .99, H * .8, .075), .9, 14),
        ('Torno', cilindro(rc * .98, H * 1.0, .055), 1, 18),
        ('Torno', fin, 1, 0),
    ]
    q = []
    for a, b in zip(K, K[1:]):
        for m in range(a[3]):
            t = suave(m / a[3]); q.append((lerp_forma(a[1], b[1], t), 1, a[2] + (b[2] - a[2]) * t, {}, a[0]))
    for _ in range(4): q.append((fin, 1, 1, {}, 'Torno'))
    # alça e bico crescem juntos, depois a tampa desce
    for m in range(1, 19):
        t = suave(m / 18); q.append((fin, 1, .9, {'alca': max(.02, t), 'bico': t}, 'Torno'))
    for m in range(1, 13):
        t = suave(m / 12); q.append((fin, 1, .9, {'alca': 1, 'bico': 1, 'tampa': 1.1 * (1 - t) ** 1.3}, 'Torno'))  # a tampa desce de fora do quadro
    acab = {'alca': 1, 'bico': 1, 'tampa': 0}
    for _ in range(3): q.append((fin, 1, .9, dict(acab), 'Torno'))
    # secagem: o barro clareia devagar
    for m in range(1, 21):
        t = suave(m / 20); q.append((fin, 1 - t, .9 - .65 * t, dict(acab, seca=t), 'Secagem'))
    f = dict(acab, fase=1)
    # 1ª queima: esquenta, fica em brasa, esfria virando biscoito
    for m in range(1, 11):
        t = suave(m / 10); q.append((fin, 0, .25, dict(f, calor=.12 + .88 * t, bisc=0), '1ª queima'))
    for _ in range(5): q.append((fin, 0, .25, dict(f, calor=1, bisc=.3), '1ª queima'))
    for m in range(1, 14):
        t = suave(m / 13); q.append((fin, 0, .25, dict(f, calor=1 - t, bisc=.3 + .7 * t), '1ª queima'))
    b = dict(f, bisc=1)
    for _ in range(3): q.append((fin, 0, .25, dict(b), '1ª queima'))
    # pintura: filete da boca com o torno girando, depois os traços um a um
    for m in range(1, 16):
        q.append((fin, 0, .25, dict(b, banda=m / 15), 'Pintura'))
    for m in range(1, 33):
        q.append((fin, 0, .25, dict(b, banda=1, pint=m / 32), 'Pintura'))
    p = dict(b, banda=1, pint=1)
    for _ in range(3): q.append((fin, 0, .25, dict(p), 'Pintura'))
    # esmalte: a camada branca sobe de baixo para cima
    for m in range(1, 19):
        q.append((fin, 0, .25, dict(p, esm=suave(m / 18)), 'Esmalte'))
    for _ in range(3): q.append((fin, 0, .25, dict(p, esm=1), 'Esmalte'))
    # 2ª queima: esquenta, e ao esfriar o esmalte vira vidro
    for m in range(1, 10):
        t = suave(m / 9); q.append((fin, 0, .25, dict(p, esm=1, calor=.12 + .78 * t), 'Pronta'))
    for _ in range(4): q.append((fin, 0, .25, dict(p, esm=1, calor=.9), 'Pronta'))
    for m in range(1, 15):
        t = suave(m / 14); q.append((fin, 0, .25, dict(p, esm=1, calor=.9 * (1 - t), vidro=t), 'Pronta'))
    for _ in range(14): q.append((fin, 0, .25, dict(p, esm=1, vidro=1), 'Pronta'))
    return q, sc, H

if __name__ == '__main__':
    q, sc, H = roteiro_vida()
    if len(sys.argv) > 1 and sys.argv[1] == 'lista':
        nomes = [x[4] for x in q]; print(len(q))
        for n in dict.fromkeys(nomes): print(n, nomes.index(n))
        sys.exit()
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0; z = int(sys.argv[2]) if len(sys.argv) > 2 else len(q)
    OUTV = os.path.join(os.environ.get('SAIDA', AQUI), 'vida'); os.makedirs(OUTV, exist_ok=True)
    for i in range(a, min(z, len(q))):
        alvo = os.path.join(OUTV, f'vida-{i:03d}.png')
        if os.path.exists(alvo): continue
        globals()['OUT'] = OUTV
        # cena() usa o nome da peça para o perfil; o arquivo sai como jarra-NN e é renomeado
        cena('jarra', i, q, sc, H)
        os.replace(os.path.join(OUTV, f'jarra-{i:02d}.png'), alvo)
        print('ok', i, q[i][4], flush=True)
