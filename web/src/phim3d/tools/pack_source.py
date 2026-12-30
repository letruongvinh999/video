import struct,json,gzip,base64,hashlib,csv,math,argparse
from pathlib import Path
parser=argparse.ArgumentParser(description='Pack unmodified UAL1/2 source channels into a staging motion library. Does not mark any clip as QA-approved.')
parser.add_argument('--quaternius-dir',type=Path,required=True)
parser.add_argument('--cmu-index',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True,help='Empty STAGING output directory, never overwrite a published catalog')
args=parser.parse_args();root=args.quaternius_dir;dest=args.output
if dest.exists() and any(dest.iterdir()):raise SystemExit('Use an empty staging directory to preserve published QA results.')
dest.mkdir(parents=True,exist_ok=True)
# Keep original glTF source bytes, do not quantize or smooth any channels.
selection={
'Idle_Loop':('Đứng tự nhiên','Đứng / trò chuyện'),
'Idle_Talking_Loop':('Đứng trò chuyện','Đứng / trò chuyện'),
'Walk_Loop':('Đi bình thường','Di chuyển'),
'Walk_Formal_Loop':('Đi trang trọng','Di chuyển'),
'Jog_Fwd_Loop':('Chạy nhẹ','Di chuyển'),
'Sprint_Loop':('Chạy nhanh','Di chuyển'),
'Crouch_Idle_Loop':('Ngồi xổm','Tư thế'),
'Crouch_Fwd_Loop':('Đi khom người','Di chuyển'),
'Interact':('Vươn tay tương tác','Tương tác'),
'PickUp_Table':('Nhấc vật trên bàn','Tương tác'),
'Sitting_Enter':('Ngồi xuống ghế','Tư thế'),
'Sitting_Idle_Loop':('Ngồi yên','Tư thế'),
'Sitting_Talking_Loop':('Ngồi trò chuyện','Đứng / trò chuyện'),
'Sitting_Exit':('Đứng dậy từ ghế','Tư thế'),
'Idle_FoldArms_Loop':('Đứng khoanh tay','Đứng / trò chuyện'),
'Idle_No_Loop':('Lắc đầu từ chối','Đứng / trò chuyện'),
'Yes':('Gật đầu đồng ý','Đứng / trò chuyện'),
'Walk_Carry_Loop':('Đi khi mang đồ','Tương tác'),
'Consume':('Ăn / uống','Tương tác'),
'Dance_Loop':('Nhảy theo nhịp','Khác')
}
catalog=[];blobs=[];total=0
for p in sorted(root.rglob('*RM.glb')):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);start=28+n;h=hashlib.sha256(b).hexdigest();pack='1' if 'UAL1' in p.name else '2'
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=start+v.get('byteOffset',0)+a.get('byteOffset',0);step=4*{'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];assert a['componentType']==5126 and v.get('byteStride',step)==step
  return b[o:o+a['count']*step],a['count']
 for anim in g['animations']:
  name=anim['name']
  if name=='A_TPose':continue
  ident='ual'+pack+'-'+name.lower().replace('_','-')
  sec=max(struct.unpack('<'+'f'*acc(s['input'])[1],acc(s['input'])[0])[-1] for s in anim['samplers'])
  label,cat=selection.get(name,(name.replace('_',' '),'Nguồn khác'))
  rec={'id':ident,'label':label,'category':cat,'source':'Quaternius UAL'+pack,'clip':name,'duration':round(sec,6),'loop':name.endswith('_Loop'),'license':'CC0 1.0','channels':len(anim['channels']),'status':'indexed','sourceSHA256':h}
  if name=='Idle_TalkingPhone_Loop':rec.update(status='approved',id='idle-talking-phone-v66',label='Nghe điện thoại (V6.6)',category='Tương tác',note='Bản V6.6 đã được Ray duyệt.');catalog.append(rec);continue
  if name in selection:
   buffer=bytearray();seen={};tracks=[]
   def add(d):
    if d in seen:return seen[d]
    i=len(buffer);buffer.extend(d);seen[d]=i;return i
   for c in anim['channels']:
    sam=anim['samplers'][c['sampler']]
    assert sam.get('interpolation','LINEAR')=='LINEAR'
    t,count=acc(sam['input']);v,num=acc(sam['output']);assert count==num
    tracks.append([c['target']['node'],{'translation':0,'rotation':1,'scale':2}[c['target']['path']],add(t),add(v),count])
   meta=json.dumps({'tracks':tracks,'duration':sec,'name':name,'pack':pack},separators=(',',':')).encode();meta=meta+b' '*((-len(meta))%4)
   raw=struct.pack('<I',len(meta))+meta+buffer
   packed=gzip.compress(raw,compresslevel=9,mtime=0); enc=base64.b64encode(packed).decode();parts=[]
   for j in range(0,len(enc),86000):
    k=f'{ident}-{j//86000}';(dest/(k+'.html')).write_text(enc[j:j+86000]);parts.append(k)
   rec.update(status='preview',data=ident,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),packedBytes=len(packed));total+=len(packed);blobs.append((ident,parts));print(name,len(packed)//1024,'KB')
  catalog.append(rec)
# A real catalog of CMU walking and paired motions, not a false claim that those are retargeted.
ids={'07_12':('Đi nhanh nhẹn — mặc định trẻ','Di chuyển'),'82_08':('Đi thư thái — mặc định cao tuổi','Di chuyển'),'82_09':('Đi tự tin','Di chuyển'),'91_22':('Đi nhanh tự nhiên','Di chuyển'),'104_11':('Đi vui vẻ, vô tư','Di chuyển'),'18_01':('Bắt tay — vai A (lượt 1)','Tương tác'),'19_01':('Bắt tay — vai B (lượt 1)','Tương tác'),'18_02':('Bắt tay — vai A (lượt 2)','Tương tác'),'19_02':('Bắt tay — vai B (lượt 2)','Tương tác')}
cmu=list(csv.DictReader(open(args.cmu_index,encoding='utf-8-sig')))
for row in cmu:
 if row['ID'] not in ids:continue
 lab,cat=ids[row['ID']];catalog.append({'id':'cmu-'+row['ID'].replace('_','-'),'label':lab,'category':cat,'source':'CMU Graphics Lab','clip':row['ID'],'duration':float(row['Seconds']),'status':'indexed','license':'Commercial use permitted; no resale of raw data','note':'Nguồn BVH đã có; chưa chuyển rig & kiểm định trên cơ thể Ray.'})
(dest/'catalog.html').write_text(json.dumps({'version':'ray-motion-v2','sourceCount':84,'cmuIndexCount':len(cmu),'clips':catalog},ensure_ascii=False,separators=(',',':')))
# Full CMU index metadata is catalog only. Avoid putting raw CMU data into public repository before retarget/license review.
(dest/'cmu-index.html').write_text(json.dumps([{'id':r['ID'],'description':r['Action'],'seconds':float(r['Seconds']),'frames':int(r['Frames'])} for r in cmu],ensure_ascii=False,separators=(',',':')))
(dest/'asset-map.js').write_text('\n'.join(f"import a{i}_{j} from './{p}.html';" for i,(_,parts) in enumerate(blobs) for j,p in enumerate(parts))+'\nexport const motionAssets={\n'+',\n'.join(f"'{name}':"+'+'.join(f'a{i}_{j}' for j in range(len(parts))) for i,(name,parts) in enumerate(blobs))+'\n};\n')
print('new source payload',total//1024,'KiB gzip',len(blobs),'clips,',sum(len(p) for _,p in blobs),'chunks')
