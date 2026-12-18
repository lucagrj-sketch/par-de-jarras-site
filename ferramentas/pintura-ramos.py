import cv2,numpy as np,json
import sys
P={'ramos':'/tmp/ramos2.png'}
E=json.load(open('ell.json')); OUT='/home/claude/work/site/assets'; S=800; F=20
meta={}
for k,f in P.items():
    im=cv2.imread(f if f.startswith('/') else f'/mnt/user-data/uploads/{f}-image.webp'); H,W=im.shape[:2]
    ex,ey,ra,rb,ang=E[k]; R=max(ra,rb)*1.003
    # crop square around ellipse center
    x0=int(round(ex-R)); y0=int(round(ey-R)); side=int(round(2*R))
    pad=200; big=cv2.copyMakeBorder(im,pad,pad,pad,pad,cv2.BORDER_REPLICATE)
    crop=big[y0+pad:y0+pad+side, x0+pad:x0+pad+side]
    crop=cv2.resize(crop,(S,S),interpolation=cv2.INTER_AREA)
    sc=S/side; cx=(ex-x0)*sc; cy=(ey-y0)*sc
    # alpha: ellipse with feather
    a=np.zeros((S,S),np.uint8); cv2.ellipse(a,((cx,cy),(ra*2*sc*.996,rb*2*sc*.996),ang),255,-1,cv2.LINE_AA)
    a=cv2.GaussianBlur(a,(0,0),1.2)
    inside=a>250
    lab=cv2.cvtColor(crop,cv2.COLOR_BGR2LAB).astype(np.float32)
    L,A,B=lab[...,0],lab[...,1],lab[...,2]
    sel=inside&(L>np.percentile(L[inside],55))
    a0,b0=np.median(A[sel]),np.median(B[sel])
    d=np.hypot(A-a0,B-b0)
    thr={'rosa':9,'verde':10,'xadrez':9,'ramos':8,'tomate':9}[k]
    hue=np.degrees(np.arctan2(B-b0,A-a0)); wh=np.degrees(np.arctan2(b0-128,a0-128))
    warm=(np.abs(((hue-wh+180)%360)-180)<32)&(d<28)
    paint=((d>thr)&inside&~warm).astype(np.uint8)
    paint=cv2.morphologyEx(paint,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    paint=cv2.morphologyEx(paint,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    paint=cv2.dilate(paint,np.ones((3,3),np.uint8))&inside.astype(np.uint8)
    if k=='ramos':
        yy0,xx0=np.mgrid[0:S,0:S]; paint[np.hypot(xx0-cx,yy0-cy)>S*.43]=0
    # flores: pétalas mais brancas que o barro + o contorno marrom em volta delas
    flor=np.zeros((S,S),np.uint8)
    if k=='ramos':
        # as 4 flores do prato (centro em px de 800), pintadas por último
        for fx,fy in [(178,249),(528,151),(661,501),(276,622)]:
            cv2.circle(flor,(fx,fy),46,1,-1)
        flor=flor&(A>=126).astype(np.uint8)&(1-paint)
    # color layers via kmeans on (A,B)
    pts=np.stack([A[paint>0],B[paint>0]],1).astype(np.float32)
    K={'rosa':2,'verde':1,'xadrez':1,'ramos':1,'tomate':2}[k]
    if K>1:
        _,lbl,cen=cv2.kmeans(pts,K,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.5),4,cv2.KMEANS_PP_CENTERS)
        order=np.argsort(-np.hypot(cen[:,0]-a0,cen[:,1]-b0))[::-1]  # lighter chroma first
        lay=np.zeros((S,S),np.int32)-1; lay[paint>0]=np.argsort(order)[lbl.ravel()]
    else:
        lay=np.where(paint>0,0,-1)
    if flor.any():
        lay[flor>0]=K; K+=1; paint=paint|flor
    comps=[]
    for li in range(K):
        m=(lay==li).astype(np.uint8)
        n,cc,st,ce=cv2.connectedComponentsWithStats(m,8)
        cl=[]
        for i in range(1,n):
            if st[i,4]<60: continue
            cm=(cc==i)
            subs=[cm]
            if st[i,4]>6000:
                ek={"xadrez":19,"rosa":13}.get(k,9); er=cv2.erode(cm.astype(np.uint8),np.ones((ek,ek),np.uint8))
                n2,c2=cv2.connectedComponents(er,8)
                if n2>2:
                    inv=(er==0).astype(np.uint8)
                    _,lab2=cv2.distanceTransformWithLabels(inv,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
                    # map pixel-label to component id
                    zy,zx=np.nonzero(er); lut=np.zeros(lab2.max()+1,np.int32); lut[lab2[zy,zx]]=c2[zy,zx]
                    sub=lut[lab2]; subs=[cm&(sub==j) for j in range(1,n2) if (cm&(sub==j)).sum()>40]
            for sm_ in subs:
                ys_,xs_=np.nonzero(sm_); 
                ang_=np.arctan2(ys_.mean()-cy,xs_.mean()-cx); ang_=(ang_+np.pi/2)%(2*np.pi)
                big_=sm_.sum()>9000 and (np.hypot(xs_-cx,ys_-cy).mean()>S*.3)
                cl.append((ang_,sm_,big_))
        cl.sort(key=lambda t:t[0])
        for _,m_,b_ in cl: comps.append((li,m_,b_))
    N=len(comps); T=np.zeros((S,S),np.float32); Tm=np.zeros((S,S),bool)
    for rank,(li,m,bigring) in enumerate(comps):
        ys,xs=np.nonzero(m); P2=np.stack([xs,ys],1).astype(np.float32); mu=P2.mean(0)
        if bigring:
            u=((np.arctan2(ys-cy,xs-cx)+np.pi/2)%(2*np.pi))/(2*np.pi)
        elif len(P2)>5:
            _,_,vt=np.linalg.svd(P2-mu,full_matrices=False); ax=vt[0]
            u=(P2-mu)@ax; u=(u-u.min())/max(1e-3,u.max()-u.min())
        else: u=np.zeros(len(P2))
        span=(6.0 if bigring else 1.0) if N>30 else 2.2   # componentes grandes levam mais quadros
        T[ys,xs]=rank+u*span; Tm[ys,xs]=True
    T[Tm]=T[Tm]/T[Tm].max()
    # paint pixels not in comps (tiny) -> assign nearest time via dilation fallback
    rest=(paint>0)&~Tm
    T[rest]=1.0; Tm|=rest
    q=np.zeros((S,S),np.uint8); q[Tm]=np.clip(np.ceil(T[Tm]*F),1,F).astype(np.uint8)
    # unpainted: inpaint low-res L,A,B under paint, add detail
    sm=cv2.resize(lab,(S//4,S//4),interpolation=cv2.INTER_AREA); pm=cv2.resize(paint*255,(S//4,S//4))
    pm=cv2.dilate((pm>40).astype(np.uint8)*255,np.ones((3,3),np.uint8))
    base=np.zeros_like(sm)
    for c in range(3):
        ch=np.clip(sm[...,c],0,255).astype(np.uint8); base[...,c]=cv2.inpaint(ch,pm,7,cv2.INPAINT_TELEA)
    base=cv2.resize(cv2.GaussianBlur(base,(0,0),2),(S,S),interpolation=cv2.INTER_CUBIC)
    det=L-cv2.GaussianBlur(L,(0,0),3)
    pmF=cv2.GaussianBlur(paint.astype(np.float32),(0,0),1.5)
    Lu=base[...,0]+det*(1-0.7*pmF)
    un=np.stack([Lu,base[...,1]*(pmF)+A*(1-pmF),base[...,2]*pmF+B*(1-pmF)],-1)
    un=cv2.cvtColor(np.clip(un,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
    # outputs
    def rgba(img): return np.dstack([img,a])
    cv2.imwrite(f'{OUT}/prato-{k}.webp',rgba(crop),[cv2.IMWRITE_WEBP_QUALITY,84])
    cv2.imwrite(f'{OUT}/prato-{k}-cru.webp',rgba(un),[cv2.IMWRITE_WEBP_QUALITY,84])
    cv2.imwrite(f'{OUT}/prato-{k}-ordem.png',q,[cv2.IMWRITE_PNG_COMPRESSION,9])
    brush=[]; cols=[]
    for fr in range(1,F+1):
        ys,xs=np.nonzero(q==fr)
        if len(xs): 
            i=np.argmax(xs*0.3+ys*0.0+np.arange(len(xs))*0)  # 
            brush.append([round(float(np.median(xs))/S,3),round(float(np.median(ys))/S,3)])
            cols.append('#%02x%02x%02x'%tuple(int(v) for v in np.median(crop[ys,xs],0)[::-1]))
        else: brush.append(brush[-1] if brush else [.5,.5]); cols.append(cols[-1] if cols else '#888888')
    meta[k]={'brush':brush,'cor':cols,'n':N}
    cv2.imwrite(f'chk_{k}.jpg',np.hstack([crop,un,cv2.applyColorMap((q*12).astype(np.uint8),cv2.COLORMAP_TURBO)]))
    print(k,'comps',N,'paint%',round(paint[inside].mean()*100,1))
M=json.load(open(f'{OUT}/pratos.json')); M.update(meta); json.dump(M,open(f'{OUT}/pratos.json','w'))
