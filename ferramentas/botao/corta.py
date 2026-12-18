import numpy as np, sys
from PIL import Image
for f in sys.argv[1:]:
    im=Image.open(f+'.png'); a=np.asarray(im)[...,3]
    ys,xs=np.nonzero(a>8); p=6
    im=im.crop((max(0,xs.min()-p),max(0,ys.min()-p),min(im.width,xs.max()+p),min(im.height,ys.max()+p)))
    im.save(f'/home/claude/par-de-jarras-site/assets/botao-{f}.webp',quality=86,method=4); print(f,im.size)
