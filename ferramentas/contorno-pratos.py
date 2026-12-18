import cv2,numpy as np,json
P={'rosa':'eb5b8bcd','verde':'fb6b2bb5','xadrez':'713c9fc1','ramos':'97f2b9c5','tomate':'3032231a'}
out={}
for k,f in P.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.webp'); H,W=im.shape[:2]
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    g=cv2.GaussianBlur(lab[...,0],(0,0),2)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0); gy=cv2.Sobel(g,cv2.CV_32F,0,1)
    # radial scan from approx center for outermost strong edge, fit ellipse
    cx,cy=W/2,H/2; pts=[]
    for a in np.linspace(0,2*np.pi,360,endpoint=False):
        best=None
        for r in range(int(.98*W/2),int(.36*W),-1):
            x=int(cx+r*np.cos(a)); y=int(cy+r*np.sin(a))
            if not(0<=x<W and 0<=y<H): continue
            # radial gradient magnitude
            m=abs(gx[y,x]*np.cos(a)+gy[y,x]*np.sin(a))
            if m>45: best=(x,y); break
        if best: pts.append(best)
    pts=np.array(pts,np.float32)
    # robust: fit ellipse, remove outliers twice
    for it in range(3):
        e=cv2.fitEllipse(pts); (ex,ey),(ma,mb),ang=e
        d=np.hypot(pts[:,0]-ex,pts[:,1]-ey); med=np.median(d)
        pts=pts[np.abs(d-med)<0.03*med]
    out[k]=[ex,ey,ma/2,mb/2,ang]; print(k,[round(v,1) for v in out[k]],len(pts))
    vis=im.copy(); cv2.ellipse(vis,((ex,ey),(ma,mb),ang),(0,0,255),6); cv2.imwrite(f'vis_{k}.jpg',cv2.resize(vis,(352,352)))
json.dump(out,open('ell.json','w'))
