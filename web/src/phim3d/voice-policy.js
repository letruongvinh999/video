// Independent v4 endpoint policy, checked before dispatching any synthesis job.
const groups={
 bac:{nam:['Hải Đăng','Quốc Tuấn','Phạm Tuyên','Xuân Vĩnh','Thiện Minh','Thanh Bình','Minh Đức','Thiền Tâm Đức','Adam bựa'],nu:['Đoan Trang','Ngọc Huyền','Trúc Ly','Ngọc Linh','Quỳnh Anh','Mai Anh']},
 trung:{nam:['Quang Sơn'],nu:['Ngọc Trân']},
 nam:{nam:['Adam','Thái Sơn','Minh Triết','Đức Trí'],nu:['Thùy Dung','Thục Đoan','Mỹ Duyên','Kim Thanh']}
};
const known=new Map(Object.entries(groups).flatMap(([region,genders])=>Object.entries(genders).flatMap(([gender,names])=>names.map(name=>[name,{region,gender}]))));
const regions=new Set(Object.keys(groups)),ages=new Set(['child','teen','young','middle','elder']);
export function validateVoicePolicy({policy:p,lines}){
 if(!p||p.version!==4||!regions.has(p.region)||!Array.isArray(p.cast)||p.cast.length<1||p.cast.length>30)return 'Thiếu hồ sơ giọng phiên bản 4.';
 const ids=new Map(),reserved=new Set(),assigned=new Set();
 for(const c of p.cast){
  if(!c||typeof c.id!=='string'||ids.has(c.id)||!['main','support'].includes(c.role))return 'Hồ sơ nhân vật không hợp lệ.';
  ids.set(c.id,c);
  if(c.role==='main'&&c.selected)reserved.add(c.selected);
  if(!c.voice)continue;
  if(!regions.has(c.region)||!['nam','nu'].includes(c.gender)||!ages.has(c.age))return 'Nhân vật có giọng nhưng thiếu vùng, giới hoặc tuổi.';
  if(c.region!==p.region&&!(typeof c.reason==='string'&&c.reason.trim()))return 'Thiếu lý do sử dụng giọng khác miền bối cảnh.';
  const v=known.get(c.voice);
  if(v?(v.region!==c.region||v.gender!==c.gender):(!/^clone:[A-Za-z0-9_.-]+\.(wav|mp3|m4a|aac|ogg|webm|mp4)$/i.test(c.voice)||c.voiceRegion!==c.region||c.voiceGender!==c.gender))return 'Giọng không đúng vùng/giới hoặc chưa được xác minh.';
  if(c.mode==='auto'&&c.voiceAge&&c.voiceAge!==c.age)return 'Auto không được lấy giọng đã phân loại sai nhóm tuổi.';
  if(c.mode==='auto'&&['child','elder'].includes(c.age)&&c.voiceAge!==c.age)return 'Auto cần mẫu đã phân loại đúng tuổi trẻ em/cao tuổi.';
  if(c.role==='main'){
   if(assigned.has(c.voice))return 'Hai vai chính không được trùng giọng.';
   assigned.add(c.voice);reserved.add(c.voice);
  }
 }
 for(const c of p.cast)if(c.role==='support'&&c.voice&&reserved.has(c.voice))return 'Vai phụ không được dùng giọng đã dành cho vai chính.';
 for(const l of lines){const c=ids.get(l.castId);if(!c||!c.voice||c.voice!==l.voice)return 'Giọng lời thoại không khớp hồ sơ nhân vật.'}
 return '';
}
