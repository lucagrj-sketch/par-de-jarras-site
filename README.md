# Par de Jarras — site

Site do ateliê Par de Jarras (Brooklin, São Paulo), publicado pelo GitHub Pages.

- `index.html` — o site.
- `assets/` — fotos das peças, quadros do stop motion e o vídeo da placa.
- `versao-muse.html` — versão anterior, feita no Muse.
- `ferramentas/` — scripts em Python que geram os quadros do stop motion a partir das fotos:
  - `contorno-pratos.py` acha o contorno de cada prato;
  - `pintura.py` gera o prato sem pintura e a ordem das pinceladas (`prato-*-cru.webp`, `prato-*-ordem.png`, `pratos.json`);
  - `recorte.py` recorta as peças cruas;
  - `moldagem.py` gera os quadros do barro sendo moldado (`molde-*-0..8.webp`);
  - `perfis.py` mede nas fotos o perfil, a alça e a cor de cada peça crua (`perfis.json`);
  - `torno-pecas.py` renderiza no Blender (Cycles) cada peça subindo no torno, quadro a quadro (`torno-PECA-NN`, de 26 a 33 quadros por peça). Rode com `python3.11 torno-pecas.py copo` (ou jarra, caneca, xicara) e converta os PNG para WebP;
  - `torno.py` é a primeira versão (um vaso genérico).
