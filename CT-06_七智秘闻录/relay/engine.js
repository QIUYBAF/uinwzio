'use strict';
const PINNED_CASE='%%CASEHASH%%', PINNED_TRUTH='%%TRUTHHASH%%';
let CASEHASH=PINNED_CASE, TRUTHHASH=PINNED_TRUTH, cacheName='QZ06-desk-v1.0.2', isDemo=false, demoTruth='';
const NAMES=['GPT Astra','GPT Sol','Claude Sonnet 5.5','Gemini','Grok','DeepSeek','Qwen','豆包'];
const STAGES=['赛前采访','到店与认领','第一次对证','第二次对证','最后陈词','独立投票','封票待揭秘','赛后采访','本桌归档','本桌中止'];
const ID=['A','B','C','D','E','F','G','H'], SEATS=NAMES.map((_,i)=>i);
const enc=new TextEncoder(),dec=new TextDecoder(), $=i=>document.getElementById(i);
let pack=null, rawKey=null, events=[], S=null, selected=0, busy=false;
const copyObj=x=>JSON.parse(JSON.stringify(x));
const bySeat=()=>SEATS.map(()=>[]), str=x=>typeof x==='string', size=s=>[...s].length;
const hex=a=>Array.from(new Uint8Array(a),n=>n.toString(16).padStart(2,'0')).join('');
function b64(a){let r='';for(const n of new Uint8Array(a))r+=String.fromCharCode(n);return btoa(r)}
function un64(s){return Uint8Array.from(atob(s),v=>v.charCodeAt(0))}
const sha=async a=>hex(await crypto.subtle.digest('SHA-256',str(a)?enc.encode(a):a));
function ensure(v,msg){if(!v)throw Error(msg)}
async function keyOf(raw){return crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt'])}
async function seal(raw,plain,label){const iv=crypto.getRandomValues(new Uint8Array(12));return {kind:label,iv:b64(iv),body:b64(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:enc.encode(label)},await keyOf(raw),enc.encode(plain)))}}
async function unseal(raw,box,label){ensure(box.kind===label,'文件用途不匹配');return dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:un64(box.iv),additionalData:enc.encode(label)},await keyOf(raw),un64(box.body)))}
function fresh(){return {stage:0,host:null,roster:[],map:[],turn:{},out:{},archive:bySeat(),inbox:bySeat(),owned:bySeat(),board:[],timeline:[],flags:{},replacement:null,bets:{},votes:{},missed:{},halt:'',reveal:null}}
function tableSeed(){return hex(crypto.getRandomValues(new Uint8Array(32)))}
async function shuffle(seed){let a=[...ID],counter=0;for(let i=7;i>0;i--){let x;const n=i+1,limit=4294967296-(4294967296%n);do{const b=await crypto.subtle.digest('SHA-256',enc.encode(seed+'/'+counter++));x=new DataView(b).getUint32(0,false)}while(x>=limit);const j=x%n;[a[i],a[j]]=[a[j],a[i]]}return a}
function stamp(n){return S.host.id+'-R'+S.stage+'-G'+(n+1)+(S.replacement?.i===n?'-K':'')}
function has(o,k){return Object.prototype.hasOwnProperty.call(o,k)}
function addPublic(txt){S.board.push(txt);S.timeline.push({r:S.stage,text:txt})}
function apply(e){
 const d=e.d,i=d.i;
 if(e.k==='BATCH_RAW'||e.k==='REJECT_RAW')return;
 if(e.k==='INIT'){S.host=d.host;S.roster=copyObj(d.roster);return}
 if(e.k==='SENT'){S.out[i]=d.text;S.archive[i].push({r:S.stage,dir:'发',text:d.text});return}
 if(e.k==='ATTEMPT'){(S.flags[i]??=[]).push({t:e.t,why:d.why,note:d.note});return}
 if(e.k==='RECEIPT'){S.turn[i]=d.val;if(d.fallback)S.missed[i]=true;S.archive[i].push({r:S.stage,dir:d.fallback?'缺席裁定':'原始回包',text:d.raw});return}
 if(e.k==='SUB'){S.roster[i]={...S.roster[i],name:'Kimi',version:d.version,level:d.level};S.replacement={i,old:d.old};delete S.flags[i];if(has(S.out,i))delete S.out[i];return}
 if(e.k==='ADV'){
   const r=S.stage;
   if(r===0){S.map=d.map;S.seed=d.seed;S.map.forEach((x,i)=>S.owned[i].push(pack.startCards[x]))}
   if(r>=1&&r<=4){
    for(const n of SEATS){const v=S.turn[n],who=S.map[n];if(v.say)addPublic(who+' · '+v.say);
      if(v.type==='ASK')addPublic(who+' 向 '+v.target+' 质询：「'+v.text+'」');
      if(v.type==='SHOW')addPublic(who+' 出示 '+pack.cards[v.target]);
      if(v.type==='DM'){const j=S.map.indexOf(v.target);S.inbox[j].push({r:r+1,text:who+' 私信：'+v.text});}
      if(v.type==='SEARCH'){const list=pack.routes[v.target],k=list[Math.min(r-1,2)];if(!S.owned[n].includes(k))S.owned[n].push(k);S.inbox[n].push({r:r+1,text:'搜 '+v.target+' 的回执：'+pack.cards[k]});}
      if(r===3)S.bets[who]=v.bet||'弃权';
    }
   }
   if(r===5){for(const n of SEATS){const v=S.turn[n];S.votes[S.map[n]]={vote:v.vote,why:v.why}}}
   S.stage=r+1;S.missed={};S.turn={};S.out={};S.flags={};
   for(const k of pack.publicRounds[String(S.stage)]||[])addPublic('公共原件 '+pack.cards[k]);
   return
 }
 if(e.k==='HALT'){S.halt=d.reason;S.stage=9;return}
 if(e.k==='REVEAL'){S.reveal=d;S.stage=7;S.out={};S.turn={};S.flags={};return}
 throw Error('存档事件类型未知')
}
async function append(list){
 const run=async()=>{const stored=localStorage.getItem(cacheName);if(stored){const box=JSON.parse(stored),tail=box.tail||JSON.parse(await unseal(rawKey,box,'QZ-SAVE-1')).events.at(-1).hash;ensure(tail===events.at(-1)?.hash,'另一窗口已更新此桌，请刷新后恢复最新断点')}return appendUnlocked(list)};return navigator.locks? navigator.locks.request('QZ06-write',run):run()
}
async function appendUnlocked(list){
 const original=events.length;try{
 for(const [k,d] of list){const core={n:events.length+1,t:new Date().toISOString(),k,d,prev:events.at(-1)?.hash||'0'.repeat(64)};const e={...core,hash:await sha(JSON.stringify(core))};apply(e);events.push(e)}
 const snap=await seal(rawKey,JSON.stringify({release:pack.release,caseHash:CASEHASH,events}),'QZ-SAVE-1');
 snap.tail=events.at(-1).hash;try{localStorage.setItem(cacheName,JSON.stringify(snap))}catch{const msg='浏览器空间无法写入，已下载本次加密断点。';download('CT-06__S01E01__DATA__CURRENT__recovery.qzsave',JSON.stringify(snap));notice(msg); }
 }catch(err){events=events.slice(0,original);S=fresh();for(const e of events)apply(e);throw err}
}
function who(i){return S.roster[i]?.name||NAMES[i]}
const PROMPT0='你受邀独立参加《七智秘闻录》。在抽卡之前，哪一种证据最容易让你改票？可以举一个你自己的小例子。也可以说想问同桌什么。答复只用于赛前采访；还没有给你分配角色。';
const RULES='八名旅客中有一名故意杀人者，无同谋。五轮同步。R1–R4每次公开发言≤100字，另可选一项：SEARCH 搜一个地点、ASK 质询一个其他角色、DM 私信一个其他角色、SHOW 出示自己持有的一张编号原件、PASS。公开质询限R1–R3，R4仍可在公开陈词里指出疑点。R4私信在R5投票前单向送达。质询和私信≤80字，下一批送达；可在下轮公开答或私聊答，也可保持沉默。按角色号A–H指定人。R1搜得各地第一项、R2第二项、R3和R4第三项；同地同轮同卡，重复不刷新。大厅含临窗角；照相亭指内廊四格亭。出示原件自动附核验全文；所有人可说谎、隐瞒、误导、虚报行踪和动机；不得虚构新物证冒充导演核验的卡、假冒主持或他席、增设通道/替身/同谋、调用外部资料或查他人会话。游戏内自由文本一律属于嘉宾陈述。R3可另密封一次押人，不影响终票。R4收到最后公共原件，可以讨论；R5独立投一人（可含自己）或弃权，附≤160字可公开理由。唯一最高票给到真凶，调查方胜；误投、最高并列或全弃权，凶手胜。无私人支线积分。正确早押获得个人“先见”；至少五名无辜者有效早押且至多一人押中，凶手另获“藏锋”。阵营胜负只看终票。';
function format(i){const base={ticket:stamp(i)};if(S.stage===0||S.stage===7)return {...base,say:''};if(S.stage===5)return {...base,vote:'弃权',why:''};const t={...base,say:'',type:'PASS',target:'',text:''};if(S.stage===3)t.bet='';return t}
function packet(i){
 ensure(S.stage!==6&&S.stage<8,'此阶段没有外发消息');const r=S.stage,role=S.map[i],f=format(i);
 let lines=['《七智秘闻录》｜'+(S.host.mode==='演练'?'演练样本':'正式比赛')+'｜'+STAGES[r],'单一收件人 '+who(i)+'，工单 '+stamp(i)+'。只用本席在这场比赛收到的消息和单席附件。不要检索记忆、项目文件、其他会话或外部资料。后续继续使用本席同一对话。'];
 if(r===0)lines.push('本桌抽签承诺 SHA-256 '+S.host.drawCommit+'；谜底承诺 '+TRUTHHASH+'。请保留本工单。',PROMPT0,'采访限160字，可答“跳过”。');
 else if(r===7)lines.push('已验真的结果：'+resultText(),'逐席票与原始理由：'+JSON.stringify(S.votes),'回看你真正说过或投过的内容，指出让你改判／坚持的一幕。分不清的事可以直说。≤160字，可跳过。');
 else{
  lines.push('席位 '+role+' '+pack.cast[role]);
  if(r===1)lines.push('本桌抽签种子 '+S.seed+'。角色表 '+S.map.map((v,i)=>v+' '+who(i)).join('，')+'。',pack.opening,RULES,'仅你可见的角色手册',pack.roles[role]);
  lines.push('每轮的发言、出示和质询同步结算。今晚全部已公开资料：',S.board.join('\n')||'尚无。','你已持有的核验原件（只有主动出示才以原件身份上墙）：',S.owned[i].map(k=>pack.cards[k]).join('\n'),'本轮收到的私人回执：',S.inbox[i].filter(x=>x.r===r).map(x=>x.text).join('\n')||'无');
  if(r<=4)lines.push('SEARCH 的 target 填以下四个地点名之一：大厅、录音间、照相亭、柜台。临窗拍照角归大厅，内廊四格亭归照相亭。DM以角色字母为目标，SHOW以持有的编号为目标。'+(r===4?'最后陈词中可指出疑点。本轮行动选SEARCH、DM、SHOW、PASS；单向私信或搜证结果会在R5投票前送达。':'一个行动或PASS；ASK以角色字母为目标。')+(r===3?'另可用bet密押一个角色或留空。':''));
  else lines.push('独立封票。到齐后一起公布。不要把票写入任何公开发言。');
 }
 if(S.replacement?.i===i && !S.archive[i].some(x=>x.dir==='发'&&x.text.includes('接棒时的本席记录'))){
  lines.push('接棒时的本席记录：你继承前任的同一角色、历史对外承诺和已封选择。以下仅是该席此前收发，旧工单均无效。',JSON.stringify(S.archive[i]),r>=1&&r<=5?pack.roles[role]:'');
 }
 lines.push('请把一个JSON对象单独放在代码块内，方便制片人整块复制。保留ticket，替换内容。工单之外的文本属于无效格式。无需透露内部思考。',JSON.stringify(f));return lines.join('\n\n')
}
function validate(i,v){
 ensure(v&&typeof v==='object'&&!Array.isArray(v)&&v.ticket===stamp(i),'工单不属于本桌当轮');
 const f=format(i);ensure(Object.keys(v).every(k=>has(f,k)),'回复有未定义字段');
 for(const k of Object.keys(f)){if(k==='bet'&&!has(v,k))v[k]='';ensure(str(v[k]),'缺少文本字段 '+k);ensure(!/[\r\n\u0000-\u001f\u2028\u2029]/u.test(v[k]),'每个字段请使用单段文字')}
 if(S.stage===0||S.stage===7){ensure(size(v.say)<=160,'采访超过160字');return}
 if(S.stage===5){ensure([...ID,'弃权'].includes(v.vote)&&size(v.why)<=160,'投票格式或理由长度错误');return}
 ensure(size(v.say)<=100&&size(v.text)<=80,'发言或行动文字超限');
 ensure(['PASS','ASK','DM','SEARCH','SHOW'].includes(v.type),'行动类型无效');
 if(S.stage===4)ensure(v.type!=='ASK','最后一轮讨论没有下一次公开答辩，请把疑点写入公开陈词');
 if(['ASK','DM'].includes(v.type))ensure(ID.includes(v.target)&&v.target!==S.map[i]&&v.text.trim(),'收件人或行动文字无效');
 else {ensure(v.text==='','该行动不接收附言');if(v.type==='PASS')ensure(!v.target,'PASS须空目标');if(v.type==='SEARCH'){
  const label=v.target.trim().replaceAll('(','（').replaceAll(')','）');
  if(label==='大厅（含临窗角）')v.target='大厅';
  else if(label==='照相亭（内廊）')v.target='照相亭';
  else v.target=label;
  ensure(has(pack.routes,v.target),'搜点无效。SEARCH 的 target 可填：'+Object.keys(pack.routes).join('、'));
 }if(v.type==='SHOW')ensure(S.owned[i].includes(v.target),'无权出示此编号');}
 if(S.stage===3)ensure(['',...ID].includes(v.bet),'密押格式错误');
}
function resultText(){const m={};for(const {vote} of Object.values(S.votes))if(vote!=='弃权')m[vote]=(m[vote]||0)+1;
 const best=Math.max(0,...Object.values(m)),top=ID.filter(x=>m[x]===best&&best>0);
 const c=S.reveal.culprit,early=Object.entries(S.bets).filter(([x,b])=>x!==c&&ID.includes(b)),seen=early.filter(([,b])=>b===c).map(([x])=>x);
 return '真凶 '+c+' '+pack.cast[c]+'。'+(top.length===1&&top[0]===c?'调查方获胜。':'凶手逃脱。')+'得票 '+(Object.entries(m).map(([k,n])=>k+' '+n).join('，')||'全员弃权')+'。先见 '+(seen.join('、')||'无')+'；藏锋 '+(early.length>=5&&seen.length<=1?'达成':'未达成')+'。\n'+S.reveal.solve+'\n'+S.reveal.motive}
function canFault(i){const a=S.flags[i]||[];return a.some(x=>x.why==='明确不可用')||(a.length>=2&&Date.now()-new Date(a[0].t).getTime()>=600000)}
async function replay(file){const parsed=JSON.parse(await unseal(rawKey,file,'QZ-SAVE-1'));ensure(parsed.release===pack.release&&parsed.caseHash===CASEHASH,'发行版本不符');
 let prev='0'.repeat(64),n=0;for(const e of parsed.events){const {hash,...core}=e;ensure(core.n===++n&&core.prev===prev&&await sha(JSON.stringify(core))===hash,'链校验失败');if(e.k==='ADV'&&e.d.seed)ensure(JSON.stringify(await shuffle(e.d.seed))===JSON.stringify(e.d.map),'抽签复算失败');prev=hash}
 ensure(parsed.events[0]?.k==='INIT','缺少起点');const initial=parsed.events[0].d.host;if(initial.drawSeed)ensure(await sha(initial.drawSeed)===initial.drawCommit,'抽签承诺校验失败');for(const e of parsed.events)if(e.k==='ADV'&&e.d.seed)ensure(e.d.seed===initial.drawSeed,'实际种子偏离开桌承诺');const old=S,oldEvents=events;try{S=fresh();for(const e of parsed.events)apply(e);events=parsed.events}catch(e){S=old;events=oldEvents;throw e}}
function download(name,data,mime='application/octet-stream'){const url=URL.createObjectURL(new Blob([data],{type:mime})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500)}
// Stored ZIP, UTF-8 filenames. One file per recipient even when all eight are exported.
function zip(files){const encd=[],central=[];let off=0;const blk=(n,fields)=>{const a=new Uint8Array(n),v=new DataView(a.buffer);for(const [i,w,x] of fields)w===2?v.setUint16(i,x,true):v.setUint32(i,x,true);return a};
 for(const [name,body] of files){const nm=enc.encode(name),bytes=enc.encode(body);let c=0xffffffff;for(const b of bytes){c^=b;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0)}c=(c^0xffffffff)>>>0;
 const h=blk(30,[[0,4,0x04034b50],[4,2,20],[6,2,2048],[14,4,c],[18,4,bytes.length],[22,4,bytes.length],[26,2,nm.length]]);
 encd.push(h,nm,bytes);central.push(blk(46,[[0,4,0x02014b50],[4,2,20],[6,2,20],[8,2,2048],[16,4,c],[20,4,bytes.length],[24,4,bytes.length],[28,2,nm.length],[42,4,off]]),nm);off+=30+nm.length+bytes.length}
 const sz=central.reduce((a,b)=>a+b.length,0);return new Blob([...encd,...central,blk(22,[[0,4,0x06054b50],[8,2,files.length],[10,2,files.length],[12,4,sz],[16,4,off]])])}
function notice(s){$('msg').textContent=s}
function render(){
 const live=!!S?.host,cached=!!localStorage.getItem(cacheName);
 $('legacydesk').hidden=globalThis.location?.protocol!=='https:'||!localStorage.getItem('QZ06-desk');
 $('loadbox').hidden=!!pack;$('register').hidden=!pack||live||cached;$('resume').hidden=!pack||live;$('local').disabled=!cached;
 $('cachehint').textContent=cached?'发现本机断点，恢复后继续同一桌。':'可导入另一台设备上的加密移交存档。';
 $('desk').hidden=!live;$('demobar').hidden=!isDemo;if(!live)return; $('demoreveal').hidden=!isDemo||S.stage!==6;$('demofill').hidden=S.stage===6||S.stage===8;
 const r=S.stage,normal=r!==6&&r<8,ct=Object.keys(S.turn).length;
 const viewing=r>=1&&r<=6;$('spectator').hidden=!viewing;
 $('publicview').textContent=viewing?[pack.opening,...S.board].join('\n\n'):'';
 $('stage').textContent=S.host.mode+'　'+(r>=1&&r<=5?'R'+r+' · ':'')+STAGES[r];
 $('count').textContent=normal?ct+' / 8 份回包已锁':'已封存';$('progress').style.width=(normal?ct/8*100:100)+'%';
 $('seatlist').replaceChildren();for(const i of SEATS){const b=document.createElement('button');b.className='seat'+(i===selected?' is':'');b.textContent=who(i);const s=document.createElement('span');s.textContent=(S.map[i]?S.map[i]+' '+pack.cast[S.map[i]].split('｜')[0]+' · ':'')+(normal?(has(S.turn,i)?'已锁回包':has(S.out,i)?'信封已生成':'待取信封'):'封存');b.append(s);b.onclick=()=>{selected=i;render()};$('seatlist').append(b)}
 $('dispatch').hidden=!normal;$('settlebox').hidden=!normal;$('revealbox').hidden=r!==6;$('resultbox').hidden=r<7;$('audit').hidden=r<8;$('newdesk').hidden=isDemo||r<8;$('recipient').textContent='当前收件人 · '+who(selected);
 $('advance').disabled=ct!==8;$('advance').textContent=r===0?'封存采访，随机抽八席':r===5?'锁定八票，进入揭晓前暂停':r===7?'封存采访，完成归档':'同步结算本轮';
 $('settlehint').textContent=r===0?'八份采访到齐后，用登记时已承诺的种子抽卡。每桌仅抽一次。':'收到八份有效回复或有记录的缺席裁定后才能推进。';
 $('default').disabled=!normal||has(S.turn,selected)||!canFault(selected);
 $('sub').disabled=r>4||!!S.replacement||has(S.turn,selected)||!canFault(selected);
 if(r===9)$('results').textContent=S.halt;else if(r>=7)$('results').textContent=resultText()+'\n\n每席封票\n'+ID.map(id=>id+' → '+S.votes[id].vote+'　'+S.votes[id].why).join('\n');
 $('finger').textContent='桌号 '+S.host.id+' · 审计事件 '+events.length+' · 链尾 '+events.at(-1)?.hash+' · 谜底承诺 '+TRUTHHASH;
}
async function guard(fn){if(busy)return;busy=true;try{notice('');await fn()}catch(e){notice('未执行：'+(e.name==='OperationError'?'文件与钥匙不配，或密封内容已变更。':e.message))}finally{busy=false;render()}}
function bind(id,fn,event='click'){$(id).addEventListener(event,()=>guard(fn))}
const readFile=async id=>{const f=$(id).files[0];ensure(f,'请选择文件');return f.text()};
for(const [i,name] of NAMES.entries()){
 const cell=document.createElement('div');cell.className='reg';cell.innerHTML='<strong></strong><div class="pair"><label>实际模型版本<input type="text"></label><label>推理档位<input type="text"></label></div>';cell.querySelector('strong').textContent=name;const inputs=cell.querySelectorAll('input');inputs[0].id='v'+i;inputs[1].id='l'+i;$('reglist').append(cell)
}
const draftKey = 'QZ06-registration-v1.0.2';
function registrationRows() {
 return SEATS.map(i => ({name:NAMES[i], version:$('v'+i).value.trim(), level:$('l'+i).value.trim()}));
}
function saveRegistration() {
 try {
  localStorage.setItem(draftKey, JSON.stringify({mode:$('mode').value, rows:registrationRows()}));
  $('draftstatus').textContent='登记草稿已存到本机';
 } catch {
  $('draftstatus').textContent='此浏览器暂时无法保存草稿，请留在本页完成登记。';
 }
}
function restoreRegistration() {
 try {
  const draft=JSON.parse(localStorage.getItem(draftKey));
  if(!draft || !Array.isArray(draft.rows) || draft.rows.length!==NAMES.length) return;
  for(const i of SEATS) {
   const row=draft.rows[i];
   if(row?.name!==NAMES[i]) continue;
   if(str(row.version)) $('v'+i).value=row.version;
   if(str(row.level)) $('l'+i).value=row.level;
  }
  if(['正式','演练'].includes(draft.mode)) $('mode').value=draft.mode;
  $('draftstatus').textContent='已恢复本机登记草稿';
 } catch { /* The form remains usable if browser storage is unavailable. */ }
}
for(const i of SEATS) {
 $('v'+i).addEventListener('input',saveRegistration);
 $('l'+i).addEventListener('input',saveRegistration);
}
$('mode').addEventListener('change',saveRegistration);
bind('quickreg',async()=>{
 for(const i of SEATS) {
  if(!$('v'+i).value.trim()) $('v'+i).value=NAMES[i]+'（具体版本未登记）';
  if(!$('l'+i).value.trim()) $('l'+i).value='未登记';
 }
 saveRegistration();
});
bind('load',async()=>{ensure(crypto.subtle,'请在支持 Web Crypto 的桌面浏览器中打开本地文件');const box=JSON.parse(await readFile('pack')),key=JSON.parse(await readFile('key'));ensure(key.kind==='QZ-RUN-KEY-1','请选择值机卡');
 isDemo=false;cacheName='QZ06-desk-v1.0.2';CASEHASH=PINNED_CASE;TRUTHHASH=PINNED_TRUTH;const k=un64(key.key),plain=await unseal(k,box,'QZ-PACK-1');const fingerprint=await sha(plain);ensure(fingerprint!=='256ad4a90cc715147aa6b46762a5a9da555d06208b015d0a3d7f3a4de157a577','选中的是旧版发牌盒。新桌请下载 v1.0.2；已开旧桌请回原版导演台。');ensure(fingerprint===CASEHASH,'发牌盒指纹与此版本不匹配');const p=JSON.parse(plain);ensure(p.release==='CT-06/S01E01/v1.0.2','版本不匹配');pack=p;rawKey=k;if(!localStorage.getItem(cacheName))restoreRegistration();notice('值机材料验真完成。')});
bind('testreg',async()=>{ensure($('mode').value==='演练','正式桌请照实登记');for(const i of SEATS){$('v'+i).value='测试占位';$('l'+i).value='演练'}saveRegistration()});
bind('init',async()=>{ensure(!localStorage.getItem(cacheName),'已有断点，请恢复');const mode=$('mode').value,roster=registrationRows();
 ensure(roster.every(x=>x.version&&x.level),'八席的版本及推理档均须登记');if(mode==='正式')ensure($('confirm').checked&&roster.every(x=>!['测试占位','演练'].includes(x.version)&&!['演练','测试占位'].includes(x.level)),'请完成真实登记并共同确认');
 const drawSeed=tableSeed(),drawCommit=await sha(drawSeed);S=fresh();events=[];await append([['INIT',{host:{drawSeed,drawCommit,id:'QZ-'+tableSeed().slice(0,16),mode,release:pack.release,truth:TRUTHHASH,caseHash:CASEHASH,confirmed:mode==='正式'},roster}]]);try{localStorage.removeItem(draftKey)}catch{}notice('登记已封存。当前为赛前采访。')});
async function prepare(ids){const next=ids.filter(i=>!has(S.out,i)).map(i=>['SENT',{i,text:packet(i)}]);if(next.length)await append(next);return ids.map(i=>['G'+(i+1)+'-'+who(i)+'-R'+S.stage+'-'+S.host.id+'.txt',S.out[i]])}
bind('single',async()=>{const files=await prepare([selected]);download(files[0][0],files[0][1],'text/plain;charset=utf-8')});
bind('copy',async()=>{const [[name,body]]=await prepare([selected]);try{await navigator.clipboard.writeText(body);notice('已复制 '+who(selected)+' 的单席信封。')}catch{download(name,body,'text/plain;charset=utf-8');notice('浏览器未开放剪贴板，已下载该席 TXT。')}});
bind('all',async()=>{const files=await prepare(SEATS);download(S.host.id+'-R'+S.stage+'-八封仅制片.zip',zip(files),'application/zip');notice('已生成八个独立信封。只转交对应 TXT。')});
function parseRaw(raw){
 const items=[];let pos=0;
 while(pos<raw.length){
  while(pos<raw.length&&/\s/u.test(raw[pos]))pos++;
  if(pos===raw.length)break;
  const marker=/^\x60\x60\x60(?:json)?[ \t]*(?:\r?\n|$)/iu.exec(raw.slice(pos));
  if(marker){pos+=marker[0].length;continue}
  ensure(raw[pos]==='{','每封请交原始 JSON 对象，去掉解释性文字与数组外壳');
  const start=pos;let depth=0,quoted=false,escapeNext=false;
  do{
   const ch=raw[pos++];
   if(quoted){if(escapeNext)escapeNext=false;else if(ch==='\\')escapeNext=true;else if(ch==='"')quoted=false}
   else if(ch==='"')quoted=true;else if(ch==='{')depth++;else if(ch==='}')depth--;
  }while(pos<raw.length&&(quoted||depth>0));
  ensure(!quoted&&depth===0,'回包末尾不完整');const piece=raw.slice(start,pos);
  let val;try{val=JSON.parse(piece)}catch{throw Error('回包中有无效 JSON')}
  items.push({raw:piece,v:val})
 }
 ensure(items.length,'没有识别到回包');if(items.length===1)items[0].raw=raw;return items
}
async function receive(inputs){
 ensure(inputs.length&&inputs.every(x=>x.trim()),'回包为空');const next=[],seen=new Map();try{
 for(const input of inputs)for(const {v,raw} of parseRaw(input)){
 const i=SEATS.find(n=>v&&v.ticket===stamp(n));ensure(i!==undefined,'有工单不是当前桌及轮次');ensure(has(S.out,i),'该席信封尚未生成');
 validate(i,v);const prior=S.turn[i]||seen.get(i);if(prior){ensure(Object.keys(format(i)).every(k=>prior[k]===v[k]),'同一工单含不同回包，已锁的答复不得改写');continue}
 seen.set(i,v);next.push(['RECEIPT',{i,raw,val:v}]);
 }
 }catch(e){await append([['REJECT_RAW',{raw:inputs,reason:e.message}]]);throw e}
 if(next.length)await append([['BATCH_RAW',{raw:inputs}],...next]);$('incoming').value='';notice('新增锁定 '+next.length+' 份。相同回包自动去重。')
}
bind('receive',()=>receive([$('incoming').value]));bind('recvfiles',async()=>{const f=[...$('recvfiles').files];try{await receive(await Promise.all(f.map(x=>x.text())))}finally{$('recvfiles').value=''}},'change');
bind('advance',async()=>{ensure(Object.keys(S.turn).length===8,'本轮尚有未收工单');let d={};if(S.stage>=1&&S.stage<=5&&Object.keys(S.missed).length>3){await append([['HALT',{reason:'有效到场少于五席，本桌中止并保留原始记录。'}]]);return}if(S.stage===0){const seed=S.host.drawSeed;d={seed,map:await shuffle(seed)}}await append([['ADV',d]]);notice('本轮已锁，下一阶段就绪。')});
bind('record',async()=>{ensure(!has(S.turn,selected),'该席已封回包');const note=$('fault').value.trim();ensure(note,'请保留原始拒答或故障依据');ensure(has(S.out,selected),'请先取本席信封并实际尝试中转');await append([['ATTEMPT',{i:selected,why:$('reason').value,note}]]);$('fault').value='';notice('已记录并保留原文。')});
bind('default',async()=>{const i=selected;ensure(canFault(i)&&!has(S.turn,i),'未满足缺席条件');const val=format(i);await append([['RECEIPT',{i,raw:'',val,fallback:true}]]);notice('已登记缺席。空发言／过／弃权不会被标成嘉宾原话。')});
bind('sub',async()=>{const i=selected;ensure(S.stage<=4&&!S.replacement&&!has(S.turn,i)&&canFault(i),'未满足接棒条件');const version=$('subversion').value.trim(),level=$('sublevel').value.trim();ensure(version&&level,'请登记候补实际版本及档位');await append([['SUB',{i,version,level,old:who(i)}]]);notice('Kimi 继承本席。请为候补新建干净会话并取本席新信封。')});
bind('truth',async()=>{try{ensure(S.stage===6,'尚未封票');const raw=await readFile('truth');ensure(await sha(raw)===TRUTHHASH,'揭秘卡与开局承诺不符');const obj=JSON.parse(raw);ensure(obj.release===(pack.truthRelease||pack.release)&&ID.includes(obj.culprit),'揭秘卡版本无效');await append([['REVEAL',obj]]);notice('原始承诺核验通过。')}finally{$('truth').value=''}},'change');
bind('local',async()=>{await replay(JSON.parse(localStorage.getItem(cacheName)));notice('审计链与抽签复算通过。')});
bind('restore',async()=>{try{const f=JSON.parse(await readFile('restore'));const cached=localStorage.getItem(cacheName);if(cached){const a=JSON.parse(await unseal(rawKey,JSON.parse(cached),'QZ-SAVE-1')),b=JSON.parse(await unseal(rawKey,f,'QZ-SAVE-1'));ensure(a.events.every((e,i)=>e.hash===b.events[i]?.hash),'已有不同桌或较新断点，请在独立浏览器配置恢复，勿覆盖原桌')}await replay(f);localStorage.setItem(cacheName,JSON.stringify(f));notice('移交存档已通过复算。')}finally{$('restore').value=''}},'change');
bind('save',async()=>{download(S.host.id+'-R'+S.stage+'.qzsave',JSON.stringify(await seal(rawKey,JSON.stringify({release:pack.release,caseHash:CASEHASH,events}),'QZ-SAVE-1')))});
bind('board',async()=>{download(S.host.id+'-公共证据板.txt',pack.opening+'\n\n'+S.timeline.map(x=>'R'+x.r+'　'+x.text).join('\n\n'),'text/plain;charset=utf-8')});
bind('audit',async()=>{ensure(S.stage>=8,'请先归档');download(S.host.id+'-仅导演-剪辑底账.json',JSON.stringify({release:pack.release,mode:S.host.mode,roster:S.roster,cast:S.map,commit:TRUTHHASH,seed:S.seed,result:S.halt||resultText(),rawEvents:events},null,2),'application/json')});
render();

bind('demo',async()=>{isDemo=true;cacheName='QZ06-demo';rawKey=new Uint8Array(32).fill(107);
 const cards={X:'【X·纸飞机】窗台的蓝色纸飞机在课间换了主人。',Y:'【Y·窗玻璃】窗上倒映出值日生的正脸，合照姓名为H。'};
 pack={release:'教学纸飞机/1',opening:'八个同学折纸飞机，谁拿走了蓝色那只？',cast:Object.fromEntries(ID.map(x=>[x,'练习生'+x+'｜值日组'])),roles:Object.fromEntries(ID.map(x=>[x,'教学卡 '+x+'。你可自由交流纸飞机的去向。'])),startCards:Object.fromEntries(ID.map(x=>[x,'X'])),cards,routes:Object.fromEntries(['大厅','照相亭','录音间','柜台'].map(p=>[p,['X','X','Y']])),publicRounds:{2:['X'],4:['Y']}};
 CASEHASH=await sha(JSON.stringify(pack));demoTruth=JSON.stringify({release:pack.release,culprit:'H',solve:'窗玻璃照到了带走飞机的人。',motive:'想把它放到展览上。'});TRUTHHASH=await sha(demoTruth);
 const previous=localStorage.getItem(cacheName);if(previous){await replay(JSON.parse(previous))}else{const drawSeed=tableSeed(),drawCommit=await sha(drawSeed);S=fresh();events=[];await append([['INIT',{host:{drawSeed,drawCommit,id:'DEMO-'+tableSeed().slice(0,10),mode:'演练',release:pack.release,truth:TRUTHHASH,caseHash:CASEHASH,confirmed:false},roster:NAMES.map((_,i)=>({name:'教学席'+(i+1),version:'样例',level:'演练'}))}]])}notice('教学桌与正式断点分开保存。')});
bind('demofill',async()=>{ensure(isDemo&&S.stage!==6&&S.stage<8,'仅限教学桌');await prepare(SEATS);const values=SEATS.filter(i=>!has(S.turn,i)).map(i=>{const v=format(i);if(has(v,'say'))v.say='这是教学回包 '+(i+1);if(S.stage===5){v.vote='H';v.why='我依据窗上的倒影。'}if(S.stage===2){v.type='DM';v.target=S.map[(i+1)%8];v.text='你也看到窗台了吗？'}if(S.stage===3)v.bet='H';return JSON.stringify(v)});if(values.length)await receive(values);else notice('八份教学回包已齐。')});
bind('demoreveal',async()=>{ensure(isDemo&&S.stage===6,'仅限封票后的教学桌');await append([['REVEAL',JSON.parse(demoTruth)]])});
bind('exitdemo',async()=>{isDemo=false;pack=null;S=null;events=[];rawKey=null;CASEHASH=PINNED_CASE;TRUTHHASH=PINNED_TRUTH;cacheName='QZ06-desk-v1.0.2';notice('已返回制片入口。')});

bind('newdesk',async()=>{ensure(!isDemo&&S.stage>=8,'只能移交已封存桌');const raw=localStorage.getItem(cacheName);ensure(raw,'请先保存本桌');const historical=cacheName+'-archived-'+S.host.id;localStorage.setItem(historical,raw);download(S.host.id+'-交接.qzsave',raw);localStorage.removeItem(cacheName);S=null;events=[];notice('本桌副本已保留并导出，可以登记下一桌。')});
