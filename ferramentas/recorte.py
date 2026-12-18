import cv2,numpy as np
P={'xicara':'81d4d24e','copo':'d8c69193','jarra':'e3a86c8b','caneca':'08ea61ef'}
for k,f in P.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.webp'); H,W=im.shape[:2]
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    # background model: blur of border-extended... use corners median per row via polynomial fit on border pixels
    bgpix=np.concatenate([lab[:, :60].reshape(-1,3),lab[:, -60:].reshape(-1,3),lab[:60].reshape(-1,3)])
    yy=np.concatenate([np.repeat(np.arange(H),60),np.repeat(np.arange(H),60),np.repeat(np.arange(60),W)]).astype(np.float32)
    bg=np.zeros((H,3),np.float32)
    for c in range(3):
        p=np.polyfit(yy,bgpix[:,c],2); bg[:,c]=np.polyval(p,np.arange(H))
    d=lab-bg[:,None,:]
    chroma=np.hypot(d[...,1],d[...,2]); dl=d[...,0]
    m=((d[...,2]>7)&(d[...,1]>2.5)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
    n,cc,st,_=cv2.connectedComponentsWithStats(m,8); i=1+np.argmax(st[1:,4]); m=(cc==i).astype(np.uint8)
    # fill holes
    ff=m.copy(); h_,w_=ff.shape; mask=np.zeros((h_+2,w_+2),np.uint8); cv2.floodFill(ff,mask,(0,0),1); m=m|(1-ff)
    cv2.imwrite(f'mask_{k}.png',m*255)
    vis=im.copy(); vis[m==0]=(vis[m==0]*0.35).astype(np.uint8)
    cv2.imwrite(f'vis_{k}.jpg',cv2.resize(vis,(400,400)))
    ys,xs=np.nonzero(m); print(k,'bbox',xs.min(),xs.max(),ys.min(),ys.max())

# refine with grabcut
for k,f in P.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.webp'); m=cv2.imread(f'mask_{k}.png',0)>0
    gm=np.full(m.shape,cv2.GC_BGD,np.uint8)
    dil=cv2.dilate(m.astype(np.uint8),np.ones((41,41),np.uint8))>0
    ero=cv2.erode(m.astype(np.uint8),np.ones((41,41),np.uint8))>0
    gm[dil]=cv2.GC_PR_BGD; gm[m]=cv2.GC_PR_FGD; gm[ero]=cv2.GC_FGD
    bgd=np.zeros((1,65),np.float64); fgd=np.zeros((1,65),np.float64)
    cv2.grabCut(im,gm,None,bgd,fgd,6,cv2.GC_INIT_WITH_MASK)
    r=((gm==cv2.GC_FGD)|(gm==cv2.GC_PR_FGD)).astype(np.uint8)
    r=cv2.morphologyEx(r,cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
    n,cc,st,_=cv2.connectedComponentsWithStats(r,8); i=1+np.argmax(st[1:,4]); r=(cc==i).astype(np.uint8)
    ff=r.copy(); mk=np.zeros((r.shape[0]+2,r.shape[1]+2),np.uint8); cv2.floodFill(ff,mk,(0,0),1); 
    holes=(1-ff); r=r|holes
    cv2.imwrite(f'mask_{k}.png',r*255)
    vis=im.copy(); vis[r==0]=(vis[r==0]*0.35).astype(np.uint8); cv2.imwrite(f'vis_{k}.jpg',cv2.resize(vis,(400,400)))
