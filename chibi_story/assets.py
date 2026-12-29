"""Original modular chibi assets; geometry in meters, facing +Z."""
import math, json, struct
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

def color(h): return np.array([int(h[i:i+2],16) for i in (0,2,4)],np.float32)/255
BASES={
 'adult_male':(1.,'crop','e9b38d','31474a','658eaa','32485e'),
 'adult_female':(.98,'long','f2c1a3','4f3136','f3a7a0','775d8a'),
 'elder_male':(.93,'crop','d4aa8c','a4a5ad','87957f','615c57'),
 'elder_female':(.91,'bun','e4b591','b1a8a2','987a91','535a6d'),
 'boy':(.72,'crop','ebba98','342f30','e6ad4e','497b91'),
 'girl':(.70,'bob','e9b48f','583e34','f2a3ad','6b7299'),
}
# group, hair preset, skin, hair color, top, lower, accessory
CAST={
 'minh':('adult_male','crop','d9a47d','332a2a','75a8bf','394f66','backpack'),
 'linh':('adult_female','long','f1c5ab','533732','f5d09b','738894','ribbon'),
 'mother':('elder_female','bun','d9a17c','625955','ac7663','745e64','none'),
 'father':('elder_male','crop','c99572','6a625d','84966d','5e655b','none'),
 'friend':('adult_male','sweep','e8b58f','513b35','dda367','516f6a','none'),
 'teacher':('adult_female','bob','e0b092','54413d','7b817e','526174','glasses'),
 'owner':('adult_male','crop','d2a17b','463830','b67a55','4c625c','apron'),
}
def part(n,k,c,s,h,R=None):return (n,k,np.array(c,float),np.array(s,float),color(h),np.eye(3) if R is None else R)
def ball(n,c,s,h):return part(n,'sphere',c,(s,s,s) if np.isscalar(s) else s,h)
def box(n,c,s,h):return part(n,'box',c,s,h)
def rod(n,a,b,r,h):
 a,b=np.array(a),np.array(b);v=b-a;y=v/np.linalg.norm(v);x=np.cross(y,[0,0,1] if abs(y[2])<.95 else [1,0,0]);x/=np.linalg.norm(x)
 return part(n,'sphere',(a+b)/2,(r,np.linalg.norm(v)/2+r*.35,r),h,np.array([x,y,np.cross(x,y)]).T)
def transform(parts,pos=(0,0,0),yaw=0,scale=1):
 R=Rotation.from_euler('y',yaw).as_matrix();p=np.array(pos)
 return [(n,k,R@(c*scale)+p,s*scale,h,R@r) for n,k,c,s,h,r in parts]
def character(name,action='idle',t=0,pos=(0,0,0),yaw=0,access=None):
 if name in BASES: size,style,skin,hair,shirt,pants=BASES[name];group=name;acc='none'
 else:
  group,style,skin,hair,shirt,pants,acc=CAST[name];size=BASES[group][0]
 if access is not None:acc=access
 p=[];B=lambda n,c,s,h:p.append(ball(n,c,s,h));X=lambda n,c,s,h:p.append(box(n,c,s,h));L=lambda n,a,b,r,h:p.append(rod(n,a,b,r,h))
 # A consistent large head, soft shapes; skin, hair, garments separate.
 walking=action=='walk'; seated=action in ('sit','read','study','cry')
 bob=.035*math.sin(t*5) if walking else .012*math.sin(t*3)
 low=-.30 if seated else 0; y=low+bob
 B('torso.shirt',(0,1.03+y,0),(.37,.43,.25),shirt)
 B('waist',(0,.77+y,0),(.32,.20,.23),pants)
 B('collar',(0,1.40+y,.02),(.15,.13,.13),skin)
 for s in (-1,1):
  q=.23*math.sin(t*6+s*math.pi/2) if walking else 0
  if seated:
   L('leg.thigh',(s*.17,.70+y,0),(s*.18,.42+y,.27),.145,pants);L('leg.shin',(s*.18,.42+y,.27),(s*.18,.18,.35),.12,pants);B('shoe',(s*.18,.12,.47),(.16,.12,.22),'394451')
  else:
   L('leg',(s*.17,.68+y,0),(s*.19,.19+y,q),.135,pants);B('shoe',(s*.19,.13+y,.09+q),(.16,.13,.23),'394451')
  a=(s*.32,1.28+y,0);e=(s*.47,.99+y,-q)
  hand=(s*.40,.77+y,.10-q)
  if action in ('read','study','hold','work','give'):e=(s*.43,1.02+y,.17);hand=(s*.20,1.03+y,.49)
  if action in ('wave','talk') and s==1:e=(.53,1.39+y,.06);hand=(.60,1.66+y+.09*math.sin(t*5),.16)
  if action=='cry':e=(s*.43,1.04+y,.18);hand=(s*.20,1.66+y,.43)
  if action=='umbrella' and s==1:e=(.45,1.21+y,.15);hand=(.45,1.53+y,.20)
  L('arm.sleeve',a,e,.115,shirt);L('arm.forearm',e,hand,.087,skin);B('hand',hand,.115,skin)
 # Face is unchanged across wardrobe and accessory variants.
 H=1.94+y
 B('hair.back',(0,H+.05,-.10),(.61,.61,.47),hair)
 B('head',(0,H,.045),(.57,.57,.48),skin)
 for s in (-1,1):
  B('ear',(s*.55,H-.06,.02),(.10,.13,.095),skin)
  B('eye.white',(s*.208,H+.025,.477),(.141,.167,.069),'fff9ef')
  blink=(t%4.2)>4.02
  B('eye.iris',(s*.208,H+.020,.536),(.084,.013 if blink else .116,.035),'473a39')
  if not blink:B('eye.spark',(s*.208-.024,H+.064,.565),.029,'ffffff')
  L('brow',(s*.33,H+.22,.42),(s*.12,H+.245,.475),.031,hair)
  B('cheek',(s*.325,H-.15,.435),(.10,.05,.023),'ed9e99')
 B('nose',(0,H-.095,.51),(.065,.075,.063),skin)
 B('mouth',(0,H-.225,.467),(.095,.027+.013*abs(math.sin(t*5)) if action=='talk' else .027,.035),'a95856')
 B('hair.crown',(0,H+.36,-.035),(.59,.30,.44),hair)
 for i,(x,z,dy) in enumerate([(-.32,.27,.30),(-.12,.37,.36),(.12,.37,.38),(.34,.27,.34)]):
  B('hair.fringe.'+str(i),(x,H+dy,z),(.20,.21,.17),hair)
 if style in ('long','bob'):
  for s in (-1,1):B('hair.side',(s*.51,H-(.20 if style=='long' else .05),-.04),(.14,.46 if style=='long' else .29,.22),hair)
 if style=='bun':B('hair.bun',(0,H+.39,-.37),(.25,.25,.25),hair)
 if style=='sweep':B('hair.sweep',(.15,H+.49,.07),(.44,.20,.31),hair)
 if acc=='backpack':
  B('bag.body',(0,1.06+y,-.29),(.31,.38,.19),'9a7456')
  for s in (-1,1):L('bag.strap',(s*.22,1.34+y,.15),(s*.25,.80+y,.19),.045,'987157')
 if acc=='ribbon':
  B('ribbon.left',(-.48,H+.24,.05),(.18,.08,.08),'f0b36b');B('ribbon.right',(-.38,H+.32,.05),(.10,.17,.07),'f0b36b')
 if acc=='glasses':
  for s in (-1,1):B('glasses.frame',(s*.21,H+.02,.52),(.155,.175,.025),'725a50');B('glasses.lens',(s*.21,H+.02,.546),(.125,.143,.018),'eee3d3');B('glasses.eye',(s*.21,H+.02,.568),(.067,.084,.02),'473a39')
  L('glasses.bridge',(-.08,H+.05,.54),(.08,H+.05,.54),.025,'725a50')
 if acc=='apron':B('apron',(0,1.00+y,.235),(.27,.34,.055),'e4c5a1')
 if action in ('read','study','hold','give'):p+=transform(prop('book'),(0,1.03+y,.43),0,.9)
 if action=='work':p+=transform(prop('cup'),(0,1.06+y,.43),0,.85)
 if action=='umbrella':p+=transform(prop('umbrella'),(.45,1.45+y,.20),0,1.10)
 return transform(p,pos,yaw,size)
def prop(name):
 p=[];B=lambda n,c,s,h:p.append(ball(n,c,s,h));X=lambda n,c,s,h:p.append(box(n,c,s,h));L=lambda n,a,b,r,h:p.append(rod(n,a,b,r,h))
 if name=='book':
  X('cover',(0,.045,0),(.24,.04,.17),'658f8e');X('pages',(0,.085,0),(.22,.023,.15),'ffedc8');X('spine',(-.24,.065,0),(.025,.05,.17),'466d70')
 elif name in ('backpack','suitcase'):
  B('body',(0,.3,0),(.27,.30,.17),'a27e5f');X('front pocket',(0,.24,.15),(.19,.14,.035),'c59e75');L('handle',(-.12,.59,0),(.12,.59,0),.045,'6f5749')
 elif name=='cup':
  B('cup',(0,.12,0),(.11,.14,.105),'f0e1c7');B('coffee',(0,.23,0),(.086,.018,.085),'775342');B('handle',(.125,.13,0),(.054,.066,.026),'dcbda0')
 elif name=='phone':X('case',(0,.09,0),(.08,.14,.024),'46545e');X('screen',(0,.09,.025),(.065,.12,.009),'c1dddb')
 elif name=='umbrella':
  L('shaft',(0,0,0),(0,1.16,0),.035,'655858');B('canopy',(0,1.13,0),(.93,.30,.93),'e8a95e');B('cap',(0,1.43,0),.055,'92644a')
 elif name in ('table','desk'):
  X('top',(0,.75,0),(.69,.07,.36),'a98469')
  for s in (-1,1):
   for z in (-1,1):X('leg',(s*.59,.34,z*.26),(.055,.34,.055),'866a58')
 elif name=='chair':
  X('seat',(0,.42,0),(.26,.06,.26),'c39d77');X('back',(0,.76,-.22),(.25,.31,.055),'c39d77')
  for s in (-1,1):
   for z in (-1,1):X('leg',(s*.19,.20,z*.19),(.035,.20,.035),'816857')
 elif name=='tree':
  L('trunk',(0,0,0),(0,1.9,0),.15,'93705a')
  for x,y,z in [(-.37,1.9,0),(.37,2.1,-.08),(0,2.5,0)]:B('leaves',(x,y,z),(.65,.60,.58),'82a67a')
 elif name=='bus':
  X('bus.body',(0,.74,0),(1.5,.58,.55),'ddaa64');X('roof',(0,1.32,0),(1.44,.08,.56),'f2d9a9')
  for x in (-1.06,-.36,.36,1.06):X('window',(x,.98,.56),(.28,.26,.025),'829da4')
  for x in (-.95,.95):
   for z in (-.53,.53):B('wheel',(x,.26,z),(.26,.26,.12),'46525a');B('hub',(x,.26,z*1.14),(.13,.13,.04),'c1bfb4')
 elif name=='lamp':
  L('pole',(0,0,0),(0,1.4,0),.045,'6d7774');B('shade',(0,1.38,0),(.27,.20,.25),'e9c38c')
 elif name=='plant':
  B('pot',(0,.14,0),(.18,.18,.17),'cb896b')
  for x,y in [(-.15,.47),(.12,.52),(0,.65)]:L('stem',(0,.18,0),(x,y,0),.036,'6d9d70');B('leaf',(x,y,0),(.12,.10,.065),'86ad76')
 elif name=='bed':
  X('frame',(0,.23,0),(.56,.18,1.0),'95745b');X('mattress',(0,.48,0),(.53,.11,.95),'f1e7cf');B('pillow',(0,.65,-.66),(.42,.14,.26),'fff6e4');X('blanket',(0,.64,.25),(.52,.08,.60),'8d9cb8')
 elif name=='shelf':
  X('back',(0,1.1,-.26),(.72,1.1,.05),'ae947b')
  for y in (.08,.75,1.40,2.12):
   X('shelf',(0,y,0),(.74,.045,.31),'b89b80')
   if y<2:
    for i in range(8):X('book',(i*.17-.59,y+.26,0),(.065,.22,.19),('c98470','6e9c99','dcb879','8596ad')[i%4])
 elif name=='house':
  X('walls',(0,1.05,0),(1.5,1.05,.8),'eed9b4')
  R=Rotation.from_euler('z',.50).as_matrix();p.append(part('roof.left','box',(-.76,2.16,0),(.88,.10,.94),'b27762',R))
  p.append(part('roof.right','box',(.76,2.16,0),(.88,.10,.94),'b27762',R.T));X('door',(0,.55,.81),(.28,.55,.04),'9f8066')
  for s in (-1,1):X('window',(s*.85,1.18,.81),(.34,.31,.04),'9cb4b3')
 else:raise KeyError(name)
 return p
PROPS='book backpack suitcase cup phone umbrella table desk chair tree bus lamp plant bed shelf house'.split()
def set_parts(loc):
 p=[]
 def add(n,pos,scale=1,yaw=0):p.extend(transform(prop(n),pos,yaw,scale))
 def X(n,c,s,h):p.append(box(n,c,s,h))
 outdoor=loc in ('village','bus','city','campus','park','rain')
 if outdoor:
  if loc=='village':add('house',(-1.7,0,-2.2),1.15);add('tree',(2.25,0,-1.9),1.3)
  elif loc=='bus':add('bus',(0,0,-1.7),1.1);add('tree',(-2.5,0,-2.5),1.1)
  elif loc in ('city','campus','rain'):
   for i in range(5):
    x=(i-2)*1.55;h=1.2+(i%3)*.45
    X('building',(x,h,-3.0),(0.68,h,.65),('c6b6a2','c3d4cd','d9bb9e')[i%3])
    for j in range(2):
     for k in range(2):X('window',(x+(j-.5)*.6,.72+k*.78,-2.33),(.18,.25,.025),'78959c')
   add('tree',(-2.2,0,-1.55),.85);add('tree',(2.3,0,-1.45),.9)
  else:
   add('tree',(-2.15,0,-1.8),1.2);add('tree',(2.1,0,-1.8),1.1);add('lamp',(0,0,-2),1.4)
 else:
  X('wall',(0,1.8,-2.6),(4,1.8,.12),'e6d4be')
  X('window',(1.65,2.05,-2.45),(.95,.85,.06),'9bbec9')
  X('window mullion',(1.65,2.05,-2.35),(.045,.85,.035),'f6e9d5')
  if loc=='library':add('shelf',(-1.65,0,-1.8),1.2);add('shelf',(.05,0,-2),1.15)
  elif loc=='room':add('bed',(-1.7,0,-1.1),.95);add('lamp',(1.8,0,-.9))
  elif loc=='cafe':add('table',(0,0,-1.35),1.5);add('cup',(-.45,1.22,-1.3));add('plant',(1.8,0,-1.65),1.5)
  elif loc=='classroom':add('desk',(-1.8,0,-1.5));add('desk',(1.7,0,-1.7));X('board',(0,2.1,-2.4),(1.3,.65,.06),'718c80')
  add('plant',(-2.25,0,-1.1))
 return p
LOCATIONS='village bus city campus park rain library room cafe classroom'.split()
def draw_parts(world,parts):
 for n,k,c,s,h,R in parts:world._obj(c,s,h,k,R)
def export_glb(parts,path):
 # Standard glTF 2.0 mesh geometry; named modular static nodes, no skinned rig.
 verts=[];norm=[];idx=[]
 for i in range(13):
  th=math.pi*i/12
  for j in range(17):
   ph=2*math.pi*j/16;v=(math.sin(th)*math.cos(ph),math.cos(th),math.sin(th)*math.sin(ph));verts.append(v);norm.append(v)
 for i in range(12):
  for j in range(16):
   a=i*17+j;b=a+17;idx += [a,b,a+1,a+1,b,b+1]
 # Outward sphere winding.
 idx=np.array(idx,np.uint16).reshape(-1,3)[:,::-1].copy().ravel()
 cube=[];cn=[];ci=[]
 for axis in range(3):
  for s in (-1,1):
   a=(axis+1)%3;b=(axis+2)%3;start=len(cube)
   for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    x=[0]*3;x[axis]=s;x[a]=u;x[b]=v;cube.append(x);n=[0]*3;n[axis]=s;cn.append(n)
   ci += [start,start+1,start+2,start,start+2,start+3] if s==1 else [start,start+2,start+1,start,start+3,start+2]
 data=bytearray();views=[];accessors=[]
 def buffer(a,typ,ctype,target):
  a=np.asarray(a,dtype='<f4' if ctype==5126 else '<u2');offset=len(data);data.extend(a.tobytes())
  while len(data)%4:data.append(0)
  v=len(views);views.append({'buffer':0,'byteOffset':offset,'byteLength':a.nbytes,'target':target})
  acc={'bufferView':v,'componentType':ctype,'count':len(a),'type':typ}
  if typ=='VEC3':acc.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
  accessors.append(acc);return len(accessors)-1
 geom={}
 for k,v,n,i in [('sphere',verts,norm,idx),('box',cube,cn,ci)]:
  geom[k]=(buffer(v,'VEC3',5126,34962),buffer(n,'VEC3',5126,34962),buffer(i,'SCALAR',5123,34963))
 materials=[];meshes=[];nodes=[];cache={}
 for n,k,c,s,h,R in parts:
  key=(k,tuple(h))
  if key not in cache:
   m=len(materials);materials.append({'pbrMetallicRoughness':{'baseColorFactor':[float(x) for x in h]+[1],'metallicFactor':0,'roughnessFactor':.85}})
   a,b,i=geom[k];cache[key]=len(meshes);meshes.append({'primitives':[{'attributes':{'POSITION':a,'NORMAL':b},'indices':i,'material':m}]})
  nodes.append({'name':n,'mesh':cache[key],'translation':c.tolist(),'scale':s.tolist(),'rotation':Rotation.from_matrix(R).as_quat().tolist()})
 obj={'asset':{'version':'2.0','generator':'Chibi Story original modular assets'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':meshes,'materials':materials,'accessors':accessors,'bufferViews':views,'buffers':[{'byteLength':len(data)}]}
 j=json.dumps(obj,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data)
