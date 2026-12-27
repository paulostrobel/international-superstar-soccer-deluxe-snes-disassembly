"""original pixel-art footballers: solid shapes -> lit -> cut down to SNES colours"""
import os
os.environ['OMP_NUM_THREADS']=os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image, ImageDraw, ImageFont
N=lambda *v: np.array(v,float)
def unit(v): return v/ (np.linalg.norm(v)+1e-9)
def rot(yaw=0,pitch=0,roll=0):
    y,p,r=np.radians([yaw,pitch,roll]);c,s=np.cos,np.sin
    return np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[1,0,0],[0,c(p),-s(p)],[0,s(p),c(p)]])@np.array([[c(r),-s(r),0],[s(r),c(r),0],[0,0,1]])
def cone(a,b,r1,r2):
    a,b=N(*a),N(*b);ba=b-a;l=ba@ba+1e-9
    def f(p):
        t=np.clip((p-a)@ba/l,0,1);q=p-a-t[:,None]*ba
        return np.sqrt((q*q).sum(1))-(r1+(r2-r1)*t)
    f.c=(a+b)/2;f.r=l**.5/2+max(r1,r2)
    return f
def ell(c,r,R=np.eye(3)):
    c=N(*c);r=N(*r)
    def f(p):
        q=(p-c)@R/r;k=np.sqrt((q*q).sum(1));k2=np.sqrt(((q/r)**2).sum(1))+1e-9
        return k*(k-1)/k2
    f.c=c;f.r=max(r)
    return f
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def ik(a,b,l1,l2,bend):
    a,b=N(*a),N(*b);d=b-a;L=np.linalg.norm(d);u=d/L
    if L>l1+l2-.05: L=l1+l2-.05;b=a+u*L
    x=(l1*l1-l2*l2+L*L)/(2*L);h=np.sqrt(max(l1*l1-x*x,0))
    v=N(*bend);v=unit(v-(v@u)*u);return a+u*x+v*h,b
MATS=['none','skin','hair','shirt','shorts','sock','boot','glove','white','trim','eye','brow','lip','num','band','ball','ballk','iris','sole']
MI={m:i for i,m in enumerate(MATS)}
class Fig:
    def __init__(s): s.g=[]
    def add(s,mat,k,*fs): c=sum(f.c for f in fs)/len(fs);s.g.append((MI[mat],k,fs,c,max(np.linalg.norm(f.c-c)+f.r for f in fs)+k/2))
    def dist(s,p):
        best=np.full(len(p),1e9);m=np.zeros(len(p),int)
        for mi,k,fs,c,r in s.g:
            low=np.sqrt(((p-c)**2).sum(1))-r;w=low>4
            b=w&(low<best);best[b]=low[b];m[b]=mi      # far away: the sphere around it is close enough
            i=np.where(~w&(low<best))[0]
            if not len(i): continue
            q=p[i];d=fs[0](q)
            for f in fs[1:]: d=smin(d,f(q),k) if k else np.minimum(d,f(q))
            w=d<best[i];best[i[w]]=d[w];m[i[w]]=mi
        return best,m
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def glyph(t):
    im=Image.new('L',(240,240));d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,170)
    b=d.textbbox((0,0),t,font=f);d.text((-b[0],-b[1]),t,font=f,fill=255)
    return np.array(im.crop((0,0,b[2]-b[0],b[3]-b[1])).resize((100,100)))>127
def player(o):
    """o: pose and look"""
    F=Fig();g=o.get
    hipc=N(0,79,0)+N(*g('hip',(0,0,0)));lean=N(*g('lean',(0,0,0)))
    ch=hipc+N(0,33,0)+lean;T=rot(*g('torso',(0,0,0)));Hh=rot(*g('pelvis',(0,0,0)))
    sh=[ch+T@N(-13.5*q,8.5,0) for q in(1,-1)];hp=[hipc+Hh@N(-6.8*q,-1,0) for q in(1,-1)]
    ws=(ch+hipc)/2+N(0,-1,0)
    F.add('shirt',7,ell(ch+T@N(0,1,0),(13.6,13.5,8.6),T),ell(ch+T@N(0,-3,2.8),(10,6.5,7),T),ell(ws,(10.6,14,7.6),T),ell(hipc+N(0,7,0),(12.6,7.5,8.8),Hh),
        cone(ch+T@N(-8,9.5,-.5),sh[0],5,5.4),cone(ch+T@N(8,9.5,-.5),sh[1],5,5.4))
    slv=g('sleeve',.62)
    hd=ch+T@N(0,27,1.2)+N(*g('headoff',(0,0,0)));R=rot(*g('head',(0,0,0)))
    H=lambda *v: hd+R@N(*v)
    F.add('trim',0,cone(ch+T@N(0,12.3,.4),ch+T@N(0,14.6,.2),5.6,5))
    F.add('skin',2.5,cone(ch+T@N(0,11,0),H(0,-7,-2),4.4,4.1))
    # head
    F.add('skin',3.2,ell(H(0,1.6,-.6),(8.5,10,9.2),R),ell(H(0,-5.2,1.6),(6.2,6.6,6.6),R),ell(H(0,-9.3,4.4),(2.9,2.2,2.4),R),ell(H(-4.3,-2.6,4),(3,2.6,3),R),ell(H(4.3,-2.6,4),(3,2.6,3),R),)
    F.add('skin',1.6,cone(H(0,.8,7.9),H(0,-2.4,9.8),.8,1.25),ell(H(-1.2,-2.9,8.6),(1,.85,1),R),ell(H(1.2,-2.9,8.6),(1,.85,1),R),ell(H(0,-5.9,7.3),(2.7,1.3,1.4),R))
    for q in(-1,1): F.add('skin',0,ell(H(8.5*q,-.6,-1),(1.3,2.6,1.9),R))
    # hair
    hs=g('hair','pony');F.add('hair',2,ell(H(0,3.1,-2.1),(9.4,10.2,9.5),R))
    if hs in('pony','high'):
        y=8 if hs=='high' else 3;sw=g('sway',1)
        F.add('hair',3,ell(H(0,y,-11),(4,4,3.6),R),cone(H(0,y,-12),H(4*sw,y-4,-15),3,4.4),cone(H(4*sw,y-4,-15),H(9.5*sw,y-15,-12),4.4,3.6),cone(H(9.5*sw,y-15,-12),H(12*sw,y-25,-9),3.6,1))
    if hs=='bun': F.add('hair',2,ell(H(0,11,-6),(5.4,4.8,5.2),R))
    if hs=='braids':
        rs=np.random.RandomState(4)
        for i in range(13):
            a=np.linspace(-1,1,13)[i];x0=9*np.sin(a*1.9);z0=-3-6*np.cos(a*1.6)
            pts=[H(x0*.95,3,z0),H(x0*1.13,-8,z0-.5),H(x0*1.22+rs.uniform(-1,1),-19,z0+1.5),H(x0*1.2+rs.uniform(-1.5,1.5),-27-rs.uniform(0,5),z0+2)]
            F.add('hair',0,*[cone(p,q,1.7,1.5) for p,q in zip(pts,pts[1:])])
    if hs=='locs':   # tied back, falling over one shoulder
        F.add('hair',1,ell(H(0,2,-11),(5,5,4),R))
        for i in range(7):
            b=i-3;F.add('hair',0,cone(H(b*1.0,2,-12),H(6+b*1.5,-9,-10),1.7,1.6),cone(H(6+b*1.5,-9,-10),H(8.5+b*1.6,-25+abs(b)*1.2,-5),1.6,1.2))
    # arms
    for i,q in enumerate((1,-1)):
        a=g('arms')[i];el,wr=ik(sh[i],ch+N(*a[0]),23,21,a[1])
        m=sh[i]+(el-sh[i])*slv
        if g('long'):
            F.add('shirt',2,cone(sh[i],el,5.7,4.6),cone(el,wr,4.6,3.5))
        else:
            F.add('shirt',2,cone(sh[i],m,5.6,5.9));F.add('trim',0,cone(m-(el-sh[i])*.05,m+(el-sh[i])*.03,6.05,6.05))
            F.add('skin',2,cone(sh[i],el,4.4,3.5),cone(el,el+(wr-el)*.35,3.5,3.7),cone(el+(wr-el)*.35,wr,3.7,2.4))
        if g('band')==i: F.add('band',0,cone(sh[i]+(el-sh[i])*.34,sh[i]+(el-sh[i])*.5,6.3,6.3))
        fw=unit(wr-el);kind=a[2];up=N(*(a[3] if len(a)>3 else (0,0,1)));up=unit(up-(up@fw)*fw);sd=np.cross(fw,up)
        gl=g('glove');mt='glove' if gl else 'skin';z=1.45 if gl else 1
        P=lambda x,y,w: wr+fw*x*z+sd*y*z+up*w*z
        if gl: F.add('trim',0,cone(wr-fw*3,wr,3.6,3.9))
        if kind=='fist': F.add(mt,1.2,cone(P(1,0,0),P(4,0,0),2.6,3.1),*[cone(P(5.6,y,.8),P(4.6,y,2.6),1.15,1.1) for y in(-2.2,-.7,.7,2.1)],cone(P(2.5,-2.4,1.5),P(4.6,-.5,3.2),1.1,1))
        elif kind=='point': F.add(mt,1,cone(P(1,0,0),P(4,0,0),2.3,2.8),cone(P(5,1.6*g('ptside',1),0),P(12,1.9*g('ptside',1),0),1.15,.95),*[cone(P(5.4,y,.8),P(4.2,y,2.4),1.1,1) for y in(-1.8,-.4,.6)],cone(P(2.5,-2,1.4),P(5,-.4,2.6),1.1,.9))
        else: F.add(mt,1,cone(P(.5,0,0),P(4.2,0,0),2.3,3),*[cone(P(5,y,0),P(l,y*1.25,.6),1.1,.85) for y,l in((-2.3,9),(-.8,10.4),(.8,10.2),(2.2,8.8))],cone(P(2,-2.4,.6),P(5.4,-4.8,1.4),1.15,.9))
    # legs
    F.add('shorts',2.2,ell(hipc+N(0,-1,0),(12.2,8.6,8.8),Hh),*sum(([cone(hp[i]+N(0,0,0),hp[i]+(ik(hp[i],l[0],36,34,l[1])[0]-hp[i])*.42,8,8.6)] for i,l in enumerate(g('legs'))),[]))
    for i,l in enumerate(g('legs')):
        kn,an=ik(hp[i],l[0],36,34,l[1]);th=kn-hp[i];sn=an-kn;bk=-unit(np.cross(unit(np.cross(th+N(0,-1,.01),N(0,0,1)))if 0 else N(1,0,0),unit(sn)))
        if bk[2]>0: bk=-bk
        F.add('skin',2.5,cone(hp[i],kn,7.6,4.9),ell(kn+N(0,0,.8),(4.8,5.2,4.8)),cone(kn,kn+sn*.3,4.6,4.7))
        F.add('sock',3,cone(kn+sn*.2,kn+sn*.42,4.8,5.1),cone(kn+sn*.42,an,5,3.4),ell(kn+sn*.33+bk*1.6,(4.4,8,4.4)))
        F.add('trim',0,cone(kn+sn*.17,kn+sn*.2,5.35,5.35))
        ft=unit(N(*l[2]));F.add('boot',2,cone(an-ft*2+N(0,-2,0),an+ft*4+N(0,-3,0),3.8,3.6),cone(an+ft*4+N(0,-3,0),an+ft*11+N(0,-4.2,0),3.4,2.5))
    if g('ball'):
        c=N(*g('ball'));F.add('ball',0,ell(c,(10.5,)*3));F.bc=c
    F.hd,F.R,F.ch,F.T,F.o,F.hipc=hd,R,ch,T,o,hipc
    return F
PH=(1+5**.5)/2
ICO=np.array([unit(N(*v)) for a in(-1,1) for b in(-PH,PH) for v in((0,a,b),(a,b,0),(b,0,a))])
def shade(F,p,n,m):
    """painted detail: face, number, trims"""
    o=F.o;m=m.copy();q=(p-F.hd)@F.R;x,y,z=q.T;ax=abs(x)
    sk=(m==MI['skin'])
    head=(np.abs(q)<14).all(1)&(z>1)&sk
    # hairline
    hl=o.get('line',6.2);hb=(m==MI['hair'])&(z>0)
    face=hb&(np.sqrt((x/7.9)**2+((y+1.5)/(hl+1.5))**2)<1)&(np.abs(q)<14).all(1);m[face]=1;head|=face
    if o.get('small'): head&=False
    ey=-.1;ex=3.65
    dx=(ax-ex)/2.15;dy=(y-ey-(ax-ex)*.1)
    top=1.15*np.sqrt(np.clip(1-dx*dx,0,1));bot=-.75*np.sqrt(np.clip(1-dx*dx,0,1))
    fr=z>3
    ew=head&fr&(abs(dx)<1)&(dy<top)&(dy>bot);m[ew]=MI['eye']
    m[ew&((ax-ex)**2+(dy-.15)**2<.95**2)]=MI['iris']
    m[head&fr&(abs(dx)<1.12)&(dy>=top-.15)&(dy<top+.42)]=MI['iris']
    bd=(ax-3.9)/2.75;m[head&fr&(abs(bd)<1)&(abs(y-2.55-.55*(1-bd*bd)-(ax-3.9)*.05)<.42-.14*bd)]=MI['brow']
    my=-6;sm=o.get('smile',.5);mo=abs(x)/2.9;c=my+sm*mo*mo
    lip=head&fr&(mo<1)&(y<c+.75*(1-mo**2)+.05)&(y>c-1.15*(1-mo**2));m[lip]=MI['lip']
    if o.get('teeth'): m[lip&(abs(y-c)<.42*np.sqrt(np.clip(1-mo*mo,0,1)))&(mo<.85)]=MI['eye']
    else: m[lip&(abs(y-c)<.16)]=MI['brow']
    # shirt number and side trim
    t=(p-F.ch)@F.T;tn=n@F.T;sh=m==MI['shirt']
    if o.get('num'):
        gl=glyph(o['num']);w=(9.5 if len(o['num'])>1 else 5.6);h=8.6
        u=(t[:,0]+w/2)/w;v=(-1.0-t[:,1])/h+.0
        ok=sh&(tn[:,2]>.2)&(u>=0)&(u<1)&(v>=0)&(v<1);iu=(np.clip(u,0,.999)*100).astype(int);iv=(np.clip(v,0,.999)*100).astype(int)
        m[ok&gl[iv,iu]]=MI['num']
    m[sh&(np.abs(n@F.T)[:,0]>.93)&(t[:,1]<3)&(abs(t[:,0])<16)]=MI['trim']
    so=(m==MI['shorts'])&(abs(n[:,0])>.9);m[so]=MI['white']
    b=m==MI['ball']
    if b.any():
        d=((p[b]-F.bc)/10.5)@rot(20,25,10);dots=np.sort(d@ICO.T,1);i=np.where(b)[0]
        m[i[(dots[:,-1]>.93)|((dots[:,-1]-dots[:,-2]<.035)&(dots[:,-1]<.93))]]=MI['ballk']
    return m
L1=unit(N(-.55,.7,.75));L2=unit(N(.9,.15,.1))
def render(F,box,scale,ss=3):
    """box=(x0,y0,x1,y1) in figure units (y up). returns material, light 0..1, depth"""
    x0,y0,x1,y1=box;W=int(round((x1-x0)*scale));H=int(round((y1-y0)*scale))
    X,Y=np.meshgrid(x0+(np.arange(W*ss)+.5)/scale/ss,y1-(np.arange(H*ss)+.5)/scale/ss)
    p=np.stack([X.ravel(),Y.ravel(),np.full(X.size,45.)],1);act=np.arange(len(p));mat=np.zeros(len(p),int)
    for _ in range(70):
        d,m=F.dist(p[act]);hit=d<.06;mat[act[hit]]=m[hit];p[act,2]-=np.maximum(d,.03)*.92*(~hit)
        act=act[(~hit)&(p[act,2]>-45)]
        if not len(act):break
    hi=np.where(mat>0)[0];ph=p[hi];n=np.zeros_like(ph);e=.25
    for k in range(3):
        a=ph.copy();a[:,k]+=e;b=ph.copy();b[:,k]-=e;n[:,k]=F.dist(a)[0]-F.dist(b)[0]
    n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    mm=mat[hi];cl=np.isin(mm,[MI['shirt'],MI['shorts']]);nn=n.copy()
    t=ph-F.ch;fold=np.sin(t[:,1]*.55+t[:,0]*.35+1.7*np.sin(t[:,0]*.23+t[:,1]*.12))
    nn[cl,0]+=.20*fold[cl];nn[cl,1]+=.22*fold[cl]*np.sign(t[cl,0]+.1)
    hr=mm==MI['hair'];q=(ph-F.hd)@F.R;nn[hr,0]+=.3*np.sin(q[hr,0]*3+q[hr,1]*.7)
    nn/=np.linalg.norm(nn,axis=1)[:,None]
    # contact shadow
    occ=np.zeros(len(ph))
    for s,w in((2.5,.5),(6,.35)): occ+=w*np.clip((s-F.dist(ph+n*s*.35+L1*s*.65)[0])/s,0,1)
    li=.30+.74*np.clip(nn@L1,0,1)+.22*np.clip(nn@L2,0,1)**2-.55*np.clip(occ-.18,0,1)
    fc=(mm==1)&(np.abs(q)<14).all(1);li[fc]=li[fc]*.72+.25
    mm=shade(F,ph,n,mm);mat[hi]=mm
    lit=np.zeros(len(p));lit[hi]=li;dep=np.full(len(p),-99.);dep[hi]=ph[:,2]
    f=lambda a:a.reshape(H,ss,W,ss).transpose(0,2,1,3).reshape(H,W,ss*ss)
    M,Li,D=f(mat),f(lit),f(dep);cnt=np.stack([(M==k).sum(2) for k in range(len(MATS))],2).astype(float)
    cov=cnt[...,0]<ss*ss*.5
    for k,w in(('iris',1.6),('eye',1.35),('brow',1.4),('lip',1.25)): cnt[...,MI[k]]*=w
    cnt[...,0]=0;om=cnt.argmax(2)*cov;sel=M==om[...,None]
    ol=(Li*sel).sum(2)/np.maximum(sel.sum(2),1);od=np.where(cov,np.where(M>0,D,-99).max(2),-99)
    return om,ol,od
BAY=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
def paint(M,Li,D,ramps,dith=.05,edge=5.):
    """-> index image into the figure's own palette (0 = clear)"""
    H,W=M.shape;pal=[(0,0,0),ramps['line']];ix={}
    def ci(c):
        c=tuple(int(round(v/255*31)*255//31) for v in c)
        if c not in pal: pal.append(c)
        return pal.index(c)
    pal[1]=tuple(int(round(v/255*31)*255//31) for v in ramps['line'])
    out=np.zeros((H,W),int);b=np.tile(BAY,(H//4+1,W//4+1))[:H,:W]
    pd=np.pad(D,1,constant_values=-99);inn=np.zeros((H,W),bool)
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)): inn|=(pd[1+dy:H+1+dy,1+dx:W+1+dx]-D>edge)
    for k in range(1,len(MATS)):
        s=M==k
        if not s.any(): continue
        r=ramps[MATS[k]];l=Li+b*dith;l=l-inn*.28;n=len(r)
        th=np.linspace(.36,.88,n-1) if n>2 else [.52]
        lv=sum((l>t).astype(int) for t in(th if n>1 else []))+np.zeros((H,W),int)
        for i,c in enumerate(r):
            t=s&(lv==i)
            if t.any(): out[t]=ci(c)
    for (y,x),mt in ramps.get('dots',{}).items():
        if M[y,x]: out[y,x]=ci(ramps[mt][0])
    a=np.pad(M>0,1);e=(M>0)&~(a[:-2,1:-1]&a[2:,1:-1]&a[1:-1,:-2]&a[1:-1,2:]);
    a2=np.pad(M>0,1,mode='edge');e=(M>0)&~(a2[:-2,1:-1]&a2[2:,1:-1]&a2[1:-1,:-2]&a2[1:-1,2:])
    out[e]=1
    return out,pal
