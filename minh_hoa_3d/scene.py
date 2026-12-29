"""Original CPU ray renderer: orthographic camera, analytic spheres/boxes, depth and light."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from pathlib import Path
C={k:np.array(v,dtype=np.float32)/255 for k,v in {
'teal':(22,150,151),'cream':(235,227,196),'dark':(23,52,65),'gold':(253,163,59),
'mint':(114,246,219),'steel':(118,168,169),'base':(45,87,97),'white':(242,246,235),
'shadow':(23,55,65)}.items()}
def unit(v): return v/np.linalg.norm(v)
LIGHT=unit(np.array([-3.,7.,5.]))
FONTS=[Path('/usr/share/fonts/truetype/dejavu'),Path('/usr/share/fonts/dejavu'),Path('/usr/share/fonts/truetype/noto')]
@lru_cache(maxsize=30)
def font(s,bold=True):
    for d in FONTS:
        for name in (['DejaVuSans-Bold.ttf','NotoSans-Bold.ttf'] if bold else ['DejaVuSans.ttf','NotoSans-Regular.ttf']):
            p=d/name
            if p.exists():return ImageFont.truetype(str(p),s)
    raise RuntimeError('Install DejaVu Sans or Noto Sans fonts')

class World:
    def __init__(self,w,h,eye,target,scale):
        self.w,self.h=w,h;self.target=np.array(target);self.z=unit(np.array(eye)-self.target)
        self.x=unit(np.cross([0,1,0],self.z));self.y=np.cross(self.z,self.x)
        self.scale=scale*w/540;self.cx=w*.5;self.cy=h*.46
        self.light=LIGHT
        ix=(np.arange(w,dtype=np.float32)-self.cx)/self.scale
        iy=(self.cy-np.arange(h,dtype=np.float32))/self.scale
        self.X=ix[None,:];self.Y=iy[:,None]
        # Rays parallel to camera back-vector. Floor is the first surface behind scene objects.
        floor_depth=(-self.target[1]-self.x[1]*self.X-self.y[1]*self.Y)/self.z[1]
        wx=self.target[0]+self.x[0]*self.X+self.y[0]*self.Y+self.z[0]*floor_depth
        wz=self.target[2]+self.x[2]*self.X+self.y[2]*self.Y+self.z[2]*floor_depth
        grid=(np.minimum(abs(wx-np.round(wx)),abs(wz-np.round(wz)))<.009)
        fade=np.clip((np.hypot(wx,wz)-4)/8,0,1)
        bg=np.array([18,45,56],np.float32)/255
        floor=C['base']*(1-fade[...,None])+bg*fade[...,None]
        floor+=grid[...,None]*.055*(1-fade[...,None])
        self.pix=np.broadcast_to(floor,(h,w,3)).copy().astype(np.float32)
        self.depth=np.broadcast_to(floor_depth,(h,w)).copy().astype(np.float32)
    def _obj(self,center,scale,color,kind,R=None):
        center=np.asarray(center,dtype=np.float32);scale=np.asarray(scale,dtype=np.float32)
        R=np.eye(3,dtype=np.float32) if R is None else np.asarray(R,dtype=np.float32)
        # Unit local coordinates; scale denotes ellipsoid radii or box half extents.
        A=(R.T/scale[:,None]);right=A@self.x;up=A@self.y;ray=A@self.z
        ext=R*scale[None,:];d=center-self.target
        cx=self.cx+self.scale*np.dot(d,self.x);cy=self.cy-self.scale*np.dot(d,self.y)
        span=lambda v:np.sum(abs(ext.T@v)) if kind=='box' else np.linalg.norm(ext.T@v)
        sx=self.scale*span(self.x);sy=self.scale*span(self.y)
        x0=max(0,int(cx-sx-2));x1=min(self.w,int(cx+sx+3));y0=max(0,int(cy-sy-2));y1=min(self.h,int(cy+sy+3))
        if x1<=x0 or y1<=y0:return
        X=self.X[:,x0:x1];Y=self.Y[y0:y1,:];origin=A@(self.target-center)
        q=origin[:,None,None]+right[:,None,None]*X+up[:,None,None]*Y
        if kind=='sphere':
            a=np.dot(ray,ray);b=np.sum(q*ray[:,None,None],axis=0);c=np.sum(q*q,axis=0)-1
            disc=b*b-a*c;z=(-b+np.sqrt(np.maximum(disc,0)))/a
            inside=disc>=0
            n=q+ray[:,None,None]*z
        else:
            # slab intersection; zeros require a parallel-ray inside check.
            lo=[];hi=[];valid=np.ones(q.shape[1:],bool)
            for k in range(3):
                if abs(ray[k])<1e-9:
                    valid&=abs(q[k])<=1;lo.append(np.full(q.shape[1:],-np.inf));hi.append(np.full(q.shape[1:],np.inf))
                else:
                    aa=(-1-q[k])/ray[k];bb=(1-q[k])/ray[k];lo.append(np.minimum(aa,bb));hi.append(np.maximum(aa,bb))
            z=np.min(hi,axis=0);inside=valid&(z>=np.max(lo,axis=0))
            axis=np.argmin(hi,axis=0);n=np.zeros_like(q)
            for k in range(3):n[k]=(axis==k)*np.sign(ray[k])
        dst=self.depth[y0:y1,x0:x1];mask=inside&(z>dst)
        if not mask.any():return
        n=(A.T@n.reshape(3,-1)).reshape(n.shape);n/=np.maximum(np.sqrt(np.sum(n*n,axis=0)),1e-6)
        diffuse=np.maximum(0,np.einsum('i,ijk->jk',self.light,n));view=np.maximum(0,np.einsum('i,ijk->jk',self.z,n))
        spec=np.maximum(0,np.einsum('i,ijk->jk',unit(self.light+self.z),n))**32
        col=color[None,None,:]*(.61+.47*diffuse[...,None])+np.array([.045,.075,.075])*(1-view[...,None])**3+.16*spec[...,None]
        dst[mask]=z[mask];self.pix[y0:y1,x0:x1][mask]=np.clip(col[mask],0,1)
    def ball(self,p,s,c,R=None):
        self._obj(p,(s,s,s) if np.isscalar(s) else s,C[c],'sphere',R)
    def box(self,p,s,c,angle=0):
        co,si=math.cos(angle),math.sin(angle);R=np.array([[co,-si,0],[si,co,0],[0,0,1]])
        self._obj(p,np.array(s)/2,C[c],'box',R)
    def rod(self,a,b,r,c):
        a,b=np.array(a),np.array(b);d=b-a;y=unit(d);x=unit(np.cross(y,[0,0,1] if abs(y[2])<.9 else [1,0,0]));z=np.cross(x,y)
        self.ball((a+b)/2,(r,np.linalg.norm(d)/2+r*.4,r),c,np.array([x,y,z]).T)
    def shadow(self,x,z,rx,rz):self.ball([x,.014,z],[rx,.012,rz],'shadow')
    def robot(self,x,z,t,wave=False,point=False):
        bob=.035*math.sin(t*5);y=1.1+bob
        self.shadow(x,z,.72,.47)
        for s in (-1,1):
            self.ball([x+s*.29,.20,z+.08],[.26,.20,.37],'dark');self.rod([x+s*.25,.26,z],[x+s*.22,.80,z],.13,'steel');self.ball([x+s*.25,.51,z],.145,'gold')
        self.ball([x,y,z],[.49,.55,.36],'teal');self.ball([x,y+.04,z+.31],[.28,.26,.065],'cream');self.ball([x,y+.04,z+.37],.10,'gold')
        self.ball([x,y+.73,z],[.59,.47,.40],'cream');self.ball([x,y+.73,z+.25],[.48,.31,.23],'dark')
        for s in (-1,1):
            self.ball([x+s*.54,y+.72,z],.13,'teal');self.ball([x+s*.18,y+.76,z+.463],[.085,.10,.035],'mint')
        self.rod([x,y+1.11,z],[x+.07,y+1.35,z],.04,'steel');self.ball([x+.07,y+1.36,z],.09,'gold')
        for s in (-1,1):
            A=[x+s*.43,y+.22,z]
            if s==1 and (wave or point):B=[x+.79,y+.35,z+.02];D=[x+.83+.14*math.sin(t*8),y+.88,z+.12] if wave else [x+.90,y+.44,z+.03]
            else:B=[x+s*.66,y-.13,z+.03];D=[x+s*.63,y-.37,z+.17]
            self.ball(A,.16,'gold');self.rod(A,B,.12,'teal');self.ball(B,.14,'steel');self.rod(B,D,.11,'teal');self.ball(D,.17,'cream')
    def ramp(self,f):
        a=np.array([-.20,1.85,0]);b=np.array([2.38,.32,0]);delta=b-a;angle=math.atan2(delta[1],delta[0]);L=np.linalg.norm(delta);mid=(a+b)/2
        self.shadow(1.05,0,1.62,.50);self.box([a[0],.85,0],[.38,1.70,.84],'steel')
        self.box([b[0]-.10,.105,0],[.32,.21,.68],'steel');self.box(mid,[L,.16,.76],'teal',angle)
        for s in (-1,1):self.box(mid+np.array([0,.13,s*.40]),[L,.07,.07],'mint',angle)
        q=min(1,max(0,(f-.16)/.84));d=q*q;r=.30;p=a+delta*d+np.array([-math.sin(angle),math.cos(angle),0])*(r+.08)
        self.shadow(p[0],0,.34,.28);self.ball(p,r,'gold')
        # Painted spot rotates with the ball and shares its surface.
        theta=L*d/r;mark=p+np.array([.22*math.sin(theta),.22*math.cos(theta),.178])
        self.ball(mark,.074,'cream')
        return {'progress':d,'ballCenter':p.tolist(),'rampTop':a.tolist(),'rampBottom':b.tolist(),'radius':r}
    def pendulum(self,t):
        pivot=np.array([.95,2.65,0]);l=1.64;angle=.65*math.cos(t*2*math.pi/2.6);p=pivot+[l*math.sin(angle),-l*math.cos(angle),0]
        self.shadow(.95,0,1.3,.5);self.box([.95,.10,0],[2.9,.20,1.25],'steel');self.box([.95,1.42,-.42],[.16,2.64,.18],'teal')
        self.rod([.95,2.67,-.42],pivot,.075,'steel');self.ball(pivot,.13,'cream');self.rod(pivot,p,.055,'cream');self.ball(p,.31,'gold')
        self.shadow(float(p[0]),0,.33,.28)
        return {'angle':angle,'ballCenter':p.tolist(),'pivot':pivot.tolist(),'length':l}

def wrap(draw,text,f,maxw):
    out=[];line=''
    for word in text.split():
        new=(line+' '+word).strip()
        if line and draw.textlength(new,font=f)>maxw:out.append(line);line=word
        else:line=new
    if line:out.append(line)
    return out

def frame(job,t):
    w,h=job['width'],job['height'];s=w/540;total=sum(sh['duration'] for sh in job['shots'])
    start=0;fps=job['fps'];k=round(t*fps)
    for i,sh in enumerate(job['shots']):
        if k<start+round(sh['duration']*fps) or i==len(job['shots'])-1:break
        start+=round(sh['duration']*fps)
    local=max(0,t-start/fps);f=min(local/sh['duration'],1)
    if sh['kind']=='intro':
        world=World(w,h,[1.7+f*.6,3.7,8],[0.30,1.23,0],145)
        world.robot(-.15,0,local,True);world.shadow(1.04,0,.4,.35);world.ball([1.04,.40,0],.39,'gold');metrics={}
    else:
        world=World(w,h,[2.4+f*.65,3.45,8.8],[.28,1.25,0],95+6*f)
        world.robot(-1.55,.08,local,point=sh['kind']=='ramp');metrics=world.ramp(f) if sh['kind']=='ramp' else world.pendulum(local)
    # Chart-like framing: soft upper fade, readable typographic hierarchy, caption panel.
    a=np.clip((1-np.linspace(0,1,h)/.31),0,1)**1.6
    top=np.array([16,40,51])/255;world.pix=world.pix*(1-a[:,None,None])+top*a[:,None,None]
    im=Image.fromarray(np.uint8(np.clip(world.pix*255,0,255)),'RGB');D=ImageDraw.Draw(im)
    def xy(x,y):return int(x*s),int(y*s)
    def tx(x,y,text,size,color,b=True):D.text(xy(x,y),text,font=font(round(size*s),b),fill=color,anchor='lt')
    def rounded(x,y,ww,hh,rr,col):D.rounded_rectangle((*xy(x,y),*xy(x+ww,y+hh)),round(rr*s),fill=col)
    tx(27,28,'GIẢI THÍCH 3D',15,'#82ded3');num=f'{i+1:02d} / {len(job["shots"]):02d}'
    D.text(xy(513,28),num,font=font(round(14*s)),fill='#82ded3',anchor='rt')
    tf=font(round(39*s));title=wrap(D,sh['title'],tf,484*s)
    for k,line in enumerate(title):tx(27,70+k*49,line,39,'#f5f5e8')
    if sh['kind']=='ramp':
        d=metrics['progress']
        tx(27,650,'THẾ NĂNG',14,'#b8e8dc');tx(285,650,'ĐỘNG NĂNG',14,'#ffca86')
        rounded(27,677,227,10,5,'#31535e');rounded(285,677,228,10,5,'#31535e')
        if d<1:rounded(27,677,max(1,227*(1-d)),10,5,'#82ded3')
        if d>0:rounded(285,677,max(1,228*d),10,5,'#f5aa50')
        tx(27,701,'Mức năng lượng tương đối',13,'#b9d5d8',False)
    elif sh['kind']=='pendulum':
        tx(27,650,'BIÊN TRÁI',14,'#b8e8dc');tx(415,650,'BIÊN PHẢI',14,'#b8e8dc')
        rounded(27,677,486,6,3,'#63868c');x=270+metrics['angle']/.65*236
        D.ellipse((*xy(x-8,672),*xy(x+8,688)),fill='#f5aa50')
        tx(172,701,'Vị trí cân bằng',14,'#d4e6e4',False)
    rounded(22,752,496,181,20,'#102c3a')
    tx(43,775,{'intro':'CÙNG ROBOT KHÁM PHÁ','ramp':'THÍ NGHIỆM MẶT DỐC','pendulum':'THÍ NGHIỆM CON LẮC'}[sh['kind']],14,'#82ded3')
    cf=font(round(24*s),False);cap=wrap(D,sh['caption'],cf,450*s)
    for k,line in enumerate(cap):tx(43,813+k*32,line,24,'#f5f5e8',False)
    rounded(43,913,454,4,2,'#31535e')
    if t>0:rounded(43,913,max(1,454*t/total),4,2,'#f5aa50')
    # Record actual layout for preflight, along with physics values.
    return im, {'shot':i,'kind':sh['kind'],'time':t,'local':local,'titleLines':len(title),'captionLines':len(cap),'titleFits':all(D.textlength(line,font=tf)<=484*s for line in title),'captionFits':all(D.textlength(line,font=cf)<=450*s for line in cap),**metrics}
