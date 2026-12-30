import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
const ctx=vm.createContext({crypto:webcrypto});
vm.runInContext(readFileSync(new URL('../voice-cast.js.html',import.meta.url),'utf8'),ctx);
const V=ctx.RayVoice;
const policySource=readFileSync(new URL('../voice-policy.js',import.meta.url),'utf8');
const {validateVoicePolicy}=await import('data:text/javascript;base64,'+Buffer.from(policySource).toString('base64'));
const p={voiceRegion:'bac',cast:[],scenes:[]};
function cast(name,role,gender,age,voice='',region='inherit',reason=''){
 const c=V.newCast(name,'chef-v66',role,gender,age);Object.assign(c,{voiceMode:voice?'manual':'auto',voiceChoice:voice,region,regionReason:reason});p.cast.push(c);return c;
}
const a=cast('A','main','nam','young','Hải Đăng'),b=cast('B','main','nam','young','Quốc Tuấn'),c=cast('C','main','nu','young','Ngọc Huyền'),d=cast('D','support','nam','young'),e=cast('E','support','nu','young'),f=cast('F','support','nu','young','','nam','Từ miền Nam ra miền Bắc');
V.resolveAll(p,V.PRESETS);assert.equal(d.resolvedVoice,'Thiện Minh');assert.equal(e.resolvedVoice,'Trúc Ly');assert.equal(f.resolvedVoice,'Thùy Dung');assert.equal(V.meta('nữ, 30 tuổi, giọng miền Nam, từ miền Nam ra miền Bắc').region,'nam');
const req=()=>({policy:{version:4,region:p.voiceRegion,cast:p.cast.map(c=>{const v=V.PRESETS.find(v=>v.id===c.resolvedVoice)||{};return {id:c.id,role:c.role,age:c.age,gender:c.gender,region:V.regionOf(p,c),reason:c.regionReason,voice:c.resolvedVoice,mode:c.voiceMode,selected:c.voiceChoice,voiceAge:v.age,voiceGender:v.gender,voiceRegion:v.region}})},lines:[{castId:a.id,voice:a.resolvedVoice}]});
assert.equal(validateVoicePolicy(req()),'');
let r=req();r.policy.cast[3].voice=a.resolvedVoice;assert.match(validateVoicePolicy(r),/Vai phụ/);
r=req();r.policy.cast[3].voice='Adam';assert.match(validateVoicePolicy(r),/vùng/);
r=req();r.policy.cast[5].reason='';assert.match(validateVoicePolicy(r),/lý do/);
r=req();r.lines[0].voice='Adam';assert.match(validateVoicePolicy(r),/khớp/);
f.regionReason='';V.resolveAll(p,V.PRESETS);assert.equal(f.resolvedVoice,'');
const g=cast('G','support','nam','child');V.resolveAll(p,V.PRESETS);assert.equal(g.resolvedVoice,'');
p.voiceRegion='trung';V.resolveAll(p,V.PRESETS);assert.equal(a.resolvedVoice,'');assert.equal(e.resolvedVoice,'Ngọc Trân');
console.log('PASS: main reservations, northern & central filters, southern exception, no child fallback, server rejection');
