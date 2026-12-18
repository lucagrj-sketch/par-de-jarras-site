# Texturas de cerâmica para os botões (repetem sem emenda).
# gres: pintinhas escuras do grés; barro: grão fino do barro cru.
import numpy as np, cv2
rng=np.random.default_rng(7); T=240
# grés: pintas de vários tamanhos, marrom escuro, com borda macia
a=np.zeros((T*3,T*3),np.float32)
for _ in range(150):
    x,y=rng.integers(0,T,2); r=float(rng.choice([.5,.7,.9,1.1,1.5],p=[.35,.3,.18,.12,.05]))
    for dx in (0,T,2*T):
        for dy in (0,T,2*T):
            cv2.circle(a,(int(x+dx),int(y+dy)),max(1,int(round(r))),float(rng.uniform(.3,.7)),-1,cv2.LINE_AA)
a=cv2.GaussianBlur(a,(0,0),.5)[T:2*T,T:2*T]
img=np.zeros((T,T,4),np.uint8); img[...,0]=48; img[...,1]=32; img[...,2]=26; img[...,3]=(a.clip(0,1)*255).astype(np.uint8)
cv2.imwrite('assets/textura-gres.webp',img,[cv2.IMWRITE_WEBP_QUALITY,90])
# barro: grão claro e escuro bem fino
n=rng.normal(0,1,(T,T)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),.7)
n2=cv2.resize(rng.normal(0,1,(T//8,T//8)).astype(np.float32),(T,T),interpolation=cv2.INTER_CUBIC)
v=n*.8+n2*.18
img=np.zeros((T,T,4),np.uint8)
claro=v>0
img[...,:3]=np.where(claro[...,None],255,40).astype(np.uint8)
img[...,3]=(np.abs(v)*20).clip(0,45).astype(np.uint8)
cv2.imwrite('assets/textura-barro.webp',img,[cv2.IMWRITE_WEBP_QUALITY,82])
print('ok')
