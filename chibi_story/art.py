"""Original 2D art and layered 2.5D locations. No external image dependencies."""
import math,random
from functools import lru_cache
from PIL import Image,ImageDraw
from minh_hoa_3d.scene import font,wrap
from .assets import LOCATIONS
W,H=540,960
PALETTES={
'village':('#f6d6a5','#d7e1ad','#829f7b','#b3bd82'),'bus':('#f2d6a4','#d4e1cf','#91aaa0','#bfae90'),
'city':('#cbdde3','#f9e5c7','#92a6ad','#c8bcb0'),'campus':('#d1e4dd','#f4e2ba','#89a89c','#b8bca1'),
'park':('#f4c5a4','#f7e0af','#9baf84','#b9b782'),'rain':('#abbfcf','#d2d6d4','#718b9c','#a8b5b6'),
'library':('#efd8b6','#d8c7ad','#b49779','#d9c2a4'),'room':('#f0cfab','#ddc3a7','#b19a87','#c6b29b'),
'cafe':('#eed1ac','#eadbc7','#9c7b68','#c8ae92'),'classroom':('#e1e4cd','#ece0c7','#89a399','#c8c1a7')}
def layer():return Image.new('RGBA',(W+100,H),(0,0,0,0))
@lru_cache(maxsize=20)
def layers(loc):
 a,b,c,d=PALETTES[loc];far=layer();mid=layer();fore=layer();D=ImageDraw.Draw(far);rng=random.Random(loc)
 outdoor=loc in ('village','bus','city','campus','park','rain')
 D.rectangle((0,0,W+100,H),fill=a)
 if outdoor:
  D.ellipse((390,90,475,175),fill='#fff1ce' if loc!='rain' else '#cdd8df')
  for i in range(6):
   x=i*130;y=165+rng.randrange(0,130);D.ellipse((x-60,y,x+120,y+55+rng.randrange(0,45)),fill=b)
  D.polygon([(0,430),(100,335),(225,400),(390,300),(640,420),(640,720),(0,720)],fill=c)
  D.rectangle((0,520,640,960),fill=d);D.polygon([(0,710),(640,595),(640,960),(0,960)],fill='#e2cbb0')
  M=ImageDraw.Draw(mid)
  if loc=='village':
   for i in range(4):
    y=570+i*38;M.line((0,y,640,y-85),fill='#78976d',width=4)
   M.rectangle((60,350,285,565),fill='#f6e6c9');M.polygon([(35,355),(170,250),(310,355)],fill='#bc7964');M.rectangle((138,450,201,565),fill='#b48b73')
   for x in (80,220):M.rectangle((x,390,x+44,445),fill='#89a6aa')
  elif loc=='bus':
   M.rounded_rectangle((125,390,550,610),26,fill='#dba568');M.rectangle((140,405,536,480),fill='#f8e1bb')
   for x in range(156,500,83):M.rounded_rectangle((x,415,x+68,480),8,fill='#7c9da8')
   for x in (198,468):M.ellipse((x-37,565,x+37,639),fill='#48535b');M.ellipse((x-18,584,x+18,620),fill='#bfc7c4')
  elif loc in ('city','campus','rain'):
   for i in range(6):
    x=i*112-24;top=240+rng.randrange(0,150);M.rectangle((x,top,x+102,555),fill=['#e7c4ab','#d3d8cb','#b7c9c8'][i%3])
    for y in range(top+26,540,58):
     for u in (x+17,x+57):M.rounded_rectangle((u,y,u+25,y+32),3,fill='#8aa3a9')
   if loc=='campus':
    M.rectangle((195,405,445,555),fill='#eddfc3');M.polygon([(175,410),(320,320),(465,410)],fill='#bd8971');M.rectangle((285,454,355,555),fill='#a79279')
  else:
   M.rounded_rectangle((238,540,450,565),5,fill='#99765f');M.rectangle((255,565,267,625),fill='#826d58');M.rectangle((425,565,437,625),fill='#826d58')
  for x,y in [(10,380),(590,340)]:
   M.rectangle((x-12,y+80,x+12,y+250),fill='#9b7a63')
   for dx,dy in [(-43,0),(35,15),(0,-65)]:M.ellipse((x+dx-65,y+dy-55,x+dx+65,y+dy+70),fill='#89ad81' if loc!='rain' else '#829fa2')
  F=ImageDraw.Draw(fore)
  for x in range(0,641,25):
   if x<85 or x>555:
    y=770+rng.randrange(-20,50); F.ellipse((x-33,y,x+32,y+130),fill='#879d74');F.ellipse((x-18,y+15,x+6,y+39),fill='#f4d5a3')
 else:
  D.rectangle((0,0,640,620),fill=a);D.rectangle((0,620,640,960),fill=d)
  for y in range(670,960,68):D.line((0,y,640,y),fill='#b7a28b',width=2)
  D.rounded_rectangle((360,148,590,437),8,fill='#f8e8ce');D.rectangle((371,160,579,425),fill='#b8d8da')
  D.rectangle((471,160,483,425),fill='#f8e8ce');D.rectangle((371,282,579,294),fill='#f8e8ce')
  M=ImageDraw.Draw(mid)
  if loc=='library':
   for x in (30,244):
    M.rectangle((x,240,x+180,615),fill='#ae8a70')
    for j in range(3):
     y=270+j*105;M.rectangle((x+10,y,x+170,y+82),fill='#e4c8a4')
     for i in range(7):M.rectangle((x+14+i*22,y+12+rng.randrange(0,20),x+32+i*22,y+78),fill=['#8ba6a0','#bd8b7a','#d8b06d','#8496ad'][i%4])
  elif loc=='room':
   M.rounded_rectangle((35,484,278,690),15,fill='#b3947d');M.rounded_rectangle((43,480,268,620),15,fill='#f7e4c9');M.rounded_rectangle((50,540,260,644),12,fill='#8e9bb5');M.rounded_rectangle((55,485,158,535),12,fill='#fff4dc')
  elif loc=='cafe':
   M.rounded_rectangle((50,420,590,595),12,fill='#b18c70');M.rectangle((60,470,580,595),fill='#caab87')
   for x in (120,180,240):M.rounded_rectangle((x,373,x+44,421),8,fill='#f9ead0');M.ellipse((x+4,371,x+40,384),fill='#8c6553')
  elif loc=='classroom':
   M.rectangle((40,220,345,402),fill='#809b8b');M.line((65,290,260,290),fill='#f4e9c8',width=4);M.line((65,335,217,335),fill='#f4e9c8',width=3)
   for x in (65,440):M.rectangle((x,530,x+130,550),fill='#b59577');M.rectangle((x+10,550,x+20,652),fill='#94785f');M.rectangle((x+110,550,x+120,652),fill='#94785f')
  F=ImageDraw.Draw(fore)
  for x in (15,610):
   F.rounded_rectangle((x-35,710,x+35,810),12,fill='#b88169')
   for i in range(5):
    dx=(i-2)*18;F.ellipse((x+dx-18,630-abs(dx),x+dx+18,724),fill='#83a785')
 return far,mid,fore

INSERTS={
'letter':('GIẤY BÁO TRÚNG TUYỂN','Chúc mừng Minh!','Tân sinh viên','✦'),
'budget':('SỔ CHI TIÊU','Tiền phòng • Ăn uống','Sách vở • Đi lại','₫'),
'phone':('TIN NHẮN','Linh: Cậu về tới nhà chưa?','Minh: Tớ về rồi. Cảm ơn cậu!','♥'),
'call':('CUỘC GỌI TỪ QUÊ','Mẹ','Con cứ yên tâm học nhé.','☎'),
'schedule':('KẾ HOẠCH MỚI','Học buổi sáng','Làm thêm • Nghỉ ngơi','✓'),
'award':('KẾT QUẢ HỌC BỔNG','Chúc mừng Nguyễn Minh!','Học bổng hỗ trợ sinh viên','★')}
def insert_art(key,phase=0):
 title,a,b,symbol=INSERTS[key];im=Image.new('RGBA',(W,H),'#f1dfc3');D=ImageDraw.Draw(im)
 for i in range(11):
  x=(i*139)%600-30;y=(i*173)%900
  D.ellipse((x-36,y-36,x+36,y+36),fill=['#e9c9ab','#d8d9bd','#e5d1b3'][i%3])
 y=180+round(8*math.sin(phase*math.pi));D.rounded_rectangle((63,y+13,487,y+577),25,fill='#c4aa93')
 isphone=key in ('phone','call')
 D.rounded_rectangle((55,y,479,y+560),27,fill='#52666b' if isphone else '#fffaed')
 D.rounded_rectangle((69,y+24,465,y+536),20,fill='#f7f0de')
 D.ellipse((212,y+63,328,y+179),fill='#91b3a2' if key!='call' else '#dfaf85')
 D.text((270,y+122),symbol,font=font(56),fill='#fff9e8',anchor='mm')
 D.text((270,y+223),title,font=font(22),fill='#4e6964',anchor='mm')
 for ix,txt in enumerate([a,b]):
  yy=y+285+ix*83
  if isphone:D.rounded_rectangle((94,yy-26,440,yy+35),14,fill='#d5e0d0' if ix==0 else '#e8cdb1')
  for j,l in enumerate(wrap(D,txt,font(22,False),340)):D.text((270,yy+j*27),l,font=font(22,False),fill='#53605f',anchor='mm')
 D.line((135,y+460,405,y+460),fill='#d0bda4',width=2)
 return im
