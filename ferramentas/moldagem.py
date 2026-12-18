import cv2,numpy as np,json
P={'xicara':('81d4d24e',700,454,755),'copo':('d8c69193',701,539,1185),'jarra':('e3a86c8b',686,548,1180),'caneca':('08ea61ef',675,444,1040)}
OUT='/home/claude/work/site/assets'; S=720
FR=[(.34,0,1.25,.55),(.58,0,.92,.6),(.40,0,1.22,.62),(.47,.3,1.12,1),(.63,.55,1.06,1),(.79,.75,1.02,1),(.91,.9,1,1),(1,1,1,1)]
def sym(m,x0):
    H,W=m.shape; out=np.zeros_like(m); w=np.zeros(H)
    for y in range(H):
        xs=np.nonzero(m[y])[0]
        if len(xs)==0: continue
        # contiguous run containing x0
        if not m[y,x0]: continue
        l=x0; r=x0
        while l>0 and m[y,l-1]: l-=1
        while r<W-1 and m[y,r+1]: r+=1
        hw=min(x0-l,r-x0); w[y]=hw; out[y,x0-hw:x0+hw+1]=1
    return out,w
info={}
for k,(f,x0,ytop,ybase) in P.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.webp').astype(np.float32); H,W=im.shape[:2]
    m=(cv2.imread(f'mask_{k}.png',0)>0).astype(np.uint8)
    m=cv2.erode(m,np.ones((3,3),np.uint8))
    sm,w=sym(m,x0)
    ys_all=np.nonzero(m.any(1))[0]; ybot=ys_all.max()
    H0=ybase-ytop
    app=(m>0)&(sm==0); app[int(ybase-0.25*H0):,:]=False
    if k in('xicara','copo'): app[:]=False
    labI=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2LAB).astype(np.float32)
    bgish=(labI[...,2]<147)&(labI[...,0]>185)
    app=app&~bgish
    app=cv2.morphologyEx(app.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))>0
    final=((sm>0)|app).astype(np.uint8)
    # smooth width profile for body rows
    wb=w.copy(); wb[:ytop]=0
    wp=cv2.GaussianBlur(wb.reshape(-1,1).astype(np.float32),(1,0),3).ravel() if False else np.convolve(wb,np.ones(7)/7,'same')
    meanw=np.median(wp[ytop:ybase][wp[ytop:ybase]>0])
    # static layer (xicara saucer)
    static=np.zeros((H,W),np.uint8)
    if k=='xicara': static[ybase:]=final[ybase:]
    # crop box from final
    yy,xx=np.nonzero(final); 
    cxb=x0; side=int(max(xx.max()-xx.min(), (ybot-yy.min()))*1.18)
    bx0=int(cxb-side/2); by0=int(ybot+side*0.08-side)
    def crop(img):
        pad=side; big=cv2.copyMakeBorder(img,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=0)
        c=big[by0+pad:by0+pad+side,bx0+pad:bx0+pad+side]; return cv2.resize(c,(S,S),interpolation=cv2.INTER_AREA)
    def shadow(cx,cy,rx,ry,alpha=.42):
        sh=np.zeros((H,W),np.float32); cv2.ellipse(sh,((float(cx),float(cy)),(float(rx*2),float(ry*2)),0.0),1.0,-1); 
        return cv2.GaussianBlur(sh,(0,0),max(8,rx*.12))*alpha
    def write(rgb,alpha,shad,name):
        # composite piece over shadow (shadow color warm dark)
        sc=np.array([40,52,70],np.float32)  # BGR
        a_p=alpha; a_s=shad*(1-a_p)
        a=np.clip(a_p+a_s,0,1); col=(rgb*a_p[...,None]+sc*a_s[...,None])/np.maximum(a,1e-4)[...,None]
        rgba=np.dstack([np.clip(col,0,255),a*255]).astype(np.uint8)
        cv2.imwrite(f'{OUT}/{name}',crop(rgba),[cv2.IMWRITE_WEBP_QUALITY,82])
    names=[]
    yb=np.arange(H,dtype=np.float32)
    for i,(s,b,Wl,c) in enumerate(FR):
        mapx=np.full((H,W),-1,np.float32); mapy=np.full((H,W),-1,np.float32); alpha=np.zeros((H,W),np.float32)
        Ht=s*H0; widest=0; wbase=[0]
        for y in range(int(ybase-Ht)-2,ybase+1):
            hp=ybase-y; u=np.clip(hp/Ht,0,1)
            cc_=c*{'xicara':.55,'caneca':.72}.get(k,1.0) if c<1 else 1.0
            hs=.14*H0+u*(cc_*H0-.14*H0); ys=ybase-hs
            wsrc=np.interp(ys,np.arange(H),wp)
            wf=np.interp(ybase-max(u*H0,.02*H0),np.arange(H),wp)
            wl=Wl*meanw*np.sqrt(max(0,1-u**2.4))*(1-0.25*u)
            wt=(1-b)*wl+b*wf
            if wt<1 or wsrc<1: continue
            widest=max(widest,wt)
            if abs(y-(ybase-int(.05*Ht)))<1: wbase[0]=wt
            xs=np.arange(int(x0-wt-2),int(x0+wt+3))
            dx=xs-x0
            mapx[y,xs]=x0+dx*(wsrc*.97/wt); mapy[y,xs]=ys
            alpha[y,xs]=np.clip(wt-np.abs(dx)+.5,0,1)
        body=cv2.remap(im,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        mk=cv2.remap(cv2.erode(sm,np.ones((5,5),np.uint8)).astype(np.float32),mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
        alpha=alpha*np.clip(mk*1.2,0,1)
        # base elíptica (perspectiva de cima)
        wb_=wbase[0] if k!='xicara' else 0; e=max(4,.13*wb_)
        labb=cv2.cvtColor(np.clip(body,0,255).astype(np.uint8),cv2.COLOR_BGR2LAB)[...,2].astype(np.float32)
        low=np.zeros((H,W),bool); low[int(ybase-.3*Ht):ybase+3]=True
        pass
        for y in range(int(ybase-e),ybase+2):
            if wb_==0: break
            t=(y-(ybase-e))/e; hw=wb_*np.sqrt(max(0,1-min(1,t)**2)) if t>0 else 1e9
            xs_=np.arange(W); alpha[y,np.abs(xs_-x0)>hw]=0
        # top edge soft
        alpha=cv2.GaussianBlur(alpha,(0,0),.8)
        if static.any():
            st=static.astype(np.float32); body=body*alpha[...,None]+im*(1-alpha[...,None]); alpha=np.maximum(alpha,st)
            # draw static saucer under body: body over static
            rgb=np.where((alpha>0)[...,None],body,im)
        else: rgb=body
        shw=widest if not static.any() else meanw*1.6
        sh=shadow(x0-0.12*shw, ybot if static.any() else ybase-2, shw*1.12, shw*0.16)
        nm=f'molde-{k}-{i}.webp'; write(rgb,alpha,sh,nm); names.append(nm)
    a=cv2.GaussianBlur(final.astype(np.float32),(0,0),.9)
    shw=(meanw*1.6 if static.any() else wp[ybase-5])
    sh=shadow(x0-0.12*shw, ybot if static.any() else ybase-2, shw*1.12, shw*0.16)
    nm=f'molde-{k}-{len(FR)}.webp'; write(im,a,sh,nm); names.append(nm)
    info[k]=len(names)
    # contact sheet
    imgs=[cv2.imread(f'{OUT}/{n}',cv2.IMREAD_UNCHANGED) for n in names]
    row=[]
    for g in imgs:
        bg=np.full((S,S,3),(214,226,236),np.float32); al=g[...,3:4]/255.; row.append((g[...,:3]*al+bg*(1-al)).astype(np.uint8))
    cv2.imwrite(f'sheet_{k}.jpg',cv2.resize(np.hstack(row),(9*200,200)))
print(info)
