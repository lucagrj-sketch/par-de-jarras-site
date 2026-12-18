import cv2,numpy as np,json
P={'xicara':('81d4d24e',700,454,755),'copo':('d8c69193',701,539,1185),'jarra':('e3a86c8b',686,548,1180),'caneca':('08ea61ef',675,444,1040)}
def sym(m,x0):
    H,W=m.shape; w=np.zeros(H)
    for y in range(H):
        if not m[y,x0]: continue
        l=x0; r=x0
        while l>0 and m[y,l-1]: l-=1
        while r<W-1 and m[y,r+1]: r+=1
        w[y]=min(x0-l,r-x0)
    return w
out={}
for k,(f,x0,ytop,ybase) in P.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.webp'); m=cv2.imread(f'mask_{k}.png',0)>0
    w=sym(m,x0); w=np.convolve(w,np.ones(9)/9,'same')
    # topo = meio da elipse da boca; base = meio da elipse do pé (vista ~20° de cima)
    ys_=np.nonzero(m[:,x0])[0]; ymt=ys_.min()
    ymb={'xicara':728}.get(k, int(np.nonzero(m[:,x0-5:x0+5].any(1))[0].max()))
    hh=ymb-ymt
    rt=w[ymt:ymt+int(.3*hh)].max()
    ytop=int(ymt+.34*rt) if k!='jarra' else 552
    rb=w[ymb-int(.06*hh)]
    ybase=int(ymb-.30*rb) if k!='xicara' else ymb
    H0=ybase-ytop
    ys=np.linspace(ybase,ytop,40).astype(int)
    prof=[[round(float(w[y]),1),round(float(ybase-y),1)] for y in ys]
    # cor: mediana do corpo (sRGB)
    body=im[ytop+int(H0*.3):ybase-int(H0*.2), x0-int(w[ybase-H0//2]*.5):x0+int(w[ybase-H0//2]*.5)]
    col=np.median(body.reshape(-1,3),0)[::-1]
    # alça / bico: pixels da máscara fora do corpo
    app=[]
    for y in range(ytop-120,ybase):
        xs=np.nonzero(m[y])[0]
        if len(xs)==0: continue
        if xs.max()-x0>w[y]+18: app.append([int(y),int(xs.max())])
    out[k]={'x0':x0,'ytop':int(ytop),'ybase':int(ybase),'perfil':prof,'cor':'#%02x%02x%02x'%tuple(int(c) for c in col),
            'ymin':int(np.nonzero(m.any(1))[0].min()),'direita':app[::12]}
    print(k,out[k]['cor'],'H0',H0,'wmax',round(w[ytop:ybase].max()),'top',out[k]['ymin'])
json.dump(out,open('/home/claude/work/torno/perfis.json','w'))
