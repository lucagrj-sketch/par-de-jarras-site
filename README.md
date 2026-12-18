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
  - `torno.py` renderiza no Blender (Cycles) o vaso subindo no torno, quadro a quadro (`torno-00..11`). Rode com `python3.11 torno.py`, depois converta os PNG para WebP de 720 px.
