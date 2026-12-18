import numpy as np, sys
from PIL import Image
for f in sys.argv[1:]:
    im=np.asarray(Image.open(f+'.png')).astype(np.float32); a=im[...,3]
    borda=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]]); base=np.percentile(borda,60)
    a2=np.clip((a-base)/(255-base),0,1)*255
    h,w=a.shape; yy,xx=np.mgrid[0:h,0:w]
    fx=np.clip(np.minimum(xx,w-1-xx)/(w*.05),0,1); fy=np.clip(np.minimum(yy,h-1-yy)/(h*.12),0,1)
    a2=a2*np.minimum(fx,fy)
    out=im.copy(); out[...,3]=np.maximum(a2, np.where(a>250,255,0))
    Image.fromarray(out.astype(np.uint8)).save(f'/home/claude/par-de-jarras-site/assets/botao-{f}.webp',quality=86,method=4)
    print(f,'base',round(base,1))
