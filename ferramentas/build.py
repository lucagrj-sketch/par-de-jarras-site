"""Monta index.html a partir do modelo, com versão nos arquivos (o navegador não usa imagem velha)."""
import re, time, json
V = time.strftime('%Y%m%d%H%M')
s = open('index.template.html').read()
s = s.replace('__PRATOS__', open('pratos.min.json').read().strip()).replace('__ROTEIRO__', open('roteiro.json').read().strip())
s = re.sub(r'(assets/[^"\'`\s?]*\.(?:webp|png|mp4|jpg))(?=["\'`)])', r'\1?v=' + V, s)
open('../index.html', 'w').write(s)
open('/tmp/teste.html', 'w').write(s.replace('https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/lenis.min.js', 'node_modules/lenis/dist/lenis.min.js'))
print('versão', V, 'arquivos com versão:', s.count('?v=' + V))
