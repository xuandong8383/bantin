// ===== Dữ liệu từ kho GitHub xuandong8383/bantin (không qua Claude) =====
const REF=new URLSearchParams(location.search).get("ref")||"main",OWN="xuandong8383",REPO="bantin",API=`https://api.github.com/repos/${OWN}/${REPO}`;
let PAT=localStorage.getItem("bt_pat")||"",SHA="",TREE={},CACHE={},app={},nick={},bo={},reqs=[];
let batches=[],saved={},pend={},fCh="all";
let pick={bds:{on:true,n:2,t:[],kw:""},phongthuy:{on:true,n:2,t:[],kw:""},oto:{on:true,n:2,t:[],kw:""}},pickLoaded=false;
async function gh(path,opt={}){const h={Accept:"application/vnd.github+json"};if(PAT)h.Authorization="Bearer "+PAT;
 const r=await fetch(API+path,{...opt,cache:"no-store",headers:{...h,...(opt.headers||{})}});if(!r.ok){const e=new Error("HTTP "+r.status);e.status=r.status;throw e}return r.status===204?null:r.json()}
async function raw(path,sha){if(CACHE[sha])return CACHE[sha];const r=await fetch(`https://raw.githubusercontent.com/${OWN}/${REPO}/${SHA}/${path}`);if(!r.ok)throw new Error(path);const j=await r.json();CACHE[sha]=j;return j}
const b64=s=>btoa(unescape(encodeURIComponent(s)));
async function putFile(path,obj,msg){const body={message:msg||("Cập nhật "+path),content:b64(JSON.stringify(obj,null,1)),branch:"main"};
 try{const cur=await gh("/contents/"+path+"?ref=main");body.sha=cur.sha}catch(e){}
 await gh("/contents/"+path,{method:"PUT",body:JSON.stringify(body)});setTimeout(load,1500)}
async function delFile(path){const cur=await gh("/contents/"+path+"?ref=main");await gh("/contents/"+path,{method:"DELETE",body:JSON.stringify({message:"Xoá "+path,sha:cur.sha,branch:"main"})});setTimeout(load,1500)}
async function run(wf,inputs){if(!PAT){toast("Anh cần nhập khoá GitHub ở tab Cài đặt (làm một lần)");openTab("cai");throw new Error("nopat")}
 await gh(`/actions/workflows/${wf}/dispatches`,{method:"POST",body:JSON.stringify({ref:"main",inputs})})}
let loading=false;
async function load(){if(loading)return;loading=true;try{
 const c=await gh("/commits/"+REF);if(c.sha===SHA){loading=false;return}SHA=c.sha;
 const t=await gh(`/git/trees/${c.commit.tree.sha}?recursive=1`);TREE={};for(const x of t.tree)if(x.type==="blob"&&/^data\/.*\.json$/.test(x.path))TREE[x.path]=x.sha;
 const grab=async pre=>{const out={};await Promise.all(Object.keys(TREE).filter(p=>p.startsWith(pre)).map(async p=>{try{out[p.slice(pre.length,-5)]=await raw(p,TREE[p])}catch(e){}}));return out};
 const [B,S,N,O,R]=await Promise.all([grab("data/batches/"),grab("data/saved/"),grab("data/nick/"),grab("data/bo/"),grab("data/req/")]);
 batches=Object.entries(B).map(([id,v])=>({...v,id})).sort((a,b)=>a.id<b.id?1:-1);saved=S;nick=N;bo=O;
 reqs=Object.entries(R).map(([id,v])=>({...v,id})).sort((a,b)=>(b.at||0)-(a.at||0));
 for(const k in pend){if(saved[k]&&(saved[k].at||0)>=pend[k])delete pend[k]}
 if(TREE["data/app.json"])app=await raw("data/app.json",TREE["data/app.json"]);
 if(!pickLoaded&&TREE["data/settings.json"]){const v=await raw("data/settings.json",TREE["data/settings.json"]);pickLoaded=true;for(const c of CHS){const f=(v.channels||[]).find(y=>y.id===c.id);pick[c.id]=f?{on:true,n:f.n||2,t:f.topics||[],kw:f.keyword||""}:{...pick[c.id],on:false}}renderScan()}
 all();renderReqs();renderCai();
}catch(e){if(e.status===403||e.status===429)toast("GitHub đang giới hạn lượt xem, anh nhập khoá ở tab Cài đặt để xem nhanh hơn");else if(e.status===401){toast("Khoá GitHub sai hoặc hết hạn");}}
loading=false}
// GitHub ngắt lượt quét sau 25 phút: quá 30 phút mà chưa báo xong là đã dừng
const ketReq=r=>(r.state==="dang"||r.state==="cho")&&Date.now()-(r.at||0)>18e5;
const busy=()=>Object.keys(pend).length||Object.values(saved).some(s=>s.state==="dang")||reqs.some(r=>(r.state==="dang"||r.state==="cho")&&!ketReq(r));
(function tick(){if(!document.hidden)load();setTimeout(tick,busy()?12000:(PAT?45000:150000))})();
document.addEventListener("visibilitychange",()=>{if(!document.hidden)load()});

function items(){const out=[];for(const b of batches)(b.stories||[]).forEach((st,i)=>{if(st&&st.slides&&st.slides.length)out.push({key:b.id+"_"+(i+1),b,k:i+1,st})});return out}
const stOf=it=>bo[it.key]?"bo":(saved[it.key]||pend[it.key])?"duyet":"";
function fitThumbs(){document.querySelectorAll(".thumb").forEach(t=>{const c=t.firstElementChild;if(c)c.style.transform=`scale(${t.clientWidth/360})`})}
new ResizeObserver(fitThumbs).observe(document.body);
function openTab(t){document.querySelectorAll(".tabbar button").forEach(x=>x.setAttribute("aria-selected",x.dataset.t===t));document.querySelectorAll(".view").forEach(v=>v.classList.toggle("on",v.id==="v-"+t));fitThumbs()}
// ---- Quét tin
function renderScan(){
 $("chgrid").innerHTML=CHS.map(c=>{const p=pick[c.id];return `<div class="ch ${p.on?"on":"off"}"><div class="chh"><h3>${c.name}</h3><label class="sw"><input type="checkbox" data-on="${c.id}" ${p.on?"checked":""} aria-label="Bật kênh ${c.name}"><span></span></label></div>
 <div class="body" style="display:grid;gap:14px"><div><p class="lab">Số tin</p><div class="seg" role="group" aria-label="Số tin">${[1,2].map(n=>`<button data-n="${c.id}:${n}" aria-pressed="${p.n===n}">${n}</button>`).join("")}</div></div>
 <div><p class="lab">Chủ đề (chọn một hoặc nhiều)</p><div class="chips">${c.topics.map(t=>`<button class="chip" data-tp="${c.id}" data-v="${esc(t)}" aria-pressed="${p.t.includes(t)}">${esc(t)}</button>`).join("")}</div></div>
 <div><p class="lab">Chủ đề riêng (không bắt buộc)</p><input type="text" data-kw="${c.id}" value="${esc(p.kw)}" maxlength="100" placeholder="Ví dụ: ${c.id==="bds"?"giá biệt thự Hạ Long":c.id==="oto"?"Lexus LX 600":"tuổi Ngọ 2027"}"></div></div></div>`}).join("");
 sum()}
function sum(){const on=CHS.filter(c=>pick[c.id].on);const tot=on.reduce((a,c)=>a+pick[c.id].n,0);$("sum").textContent=on.length?`Sẽ quét ${tot} tin: `+on.map(c=>`${c.name} (${pick[c.id].n})`).join(", "):"Chưa bật kênh nào";$("startScan").disabled=!on.length}
$("chgrid").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;
 if(b.dataset.n){const[c,n]=b.dataset.n.split(":");pick[c].n=+n;renderScan()}
 else if(b.dataset.tp){const p=pick[b.dataset.tp],v=b.dataset.v;p.t=p.t.includes(v)?p.t.filter(x=>x!==v):[...p.t,v];b.setAttribute("aria-pressed",p.t.includes(v))}});
$("chgrid").addEventListener("change",e=>{const c=e.target.dataset.on;if(c){pick[c].on=e.target.checked;renderScan()}});
$("chgrid").addEventListener("input",e=>{const c=e.target.dataset.kw;if(c)pick[c].kw=e.target.value});
const payload=()=>({channels:CHS.filter(c=>pick[c.id].on).map(c=>({id:c.id,n:pick[c.id].n,topics:pick[c.id].t,keyword:pick[c.id].kw.trim().slice(0,100)}))});
$("startScan").onclick=async()=>{const rid="r"+Date.now(),pl=payload();$("startScan").disabled=true;
 try{await run("quet.yml",{cfg:JSON.stringify(pl),rid});reqs.unshift({id:rid,state:"cho",cfg:pl,at:Date.now()});renderReqs();toast("Đã bắt đầu quét, khoảng 3–6 phút có bài ở tab Chờ duyệt")}
 catch(e){if(e.message!=="nopat")toast("Chưa gửi được lệnh quét, anh thử lại")}sum()};
$("saveDef").onclick=async()=>{try{if(!PAT)throw new Error("nopat");await putFile("data/settings.json",payload(),"Lưu mặc định 8h sáng");toast("Đã lưu làm mặc định cho 8h sáng")}catch(e){toast(e.message==="nopat"?"Anh nhập khoá GitHub ở tab Cài đặt trước nhé":"Lưu chưa được")}};
function renderReqs(){$("reqs").innerHTML=reqs.slice(0,5).map(r=>{const s=r.state==="xong"?["p-ok",`Xong ${r.n||""} bài, xem tab Chờ duyệt`]:r.state==="loi"?["p-red","Không có bài: "+(r.note||"lỗi")]:ketReq(r)?["p-red","Lượt này bị ngắt, anh bấm quét lại"]:r.state==="dang"?["p-wait","Đang quét và viết bài"]:["p-wait","Đã gửi lệnh, sắp chạy"];
 const ch=((r.cfg||{}).channels||[]).map(c=>`${CHN[c.id]||""} (${c.n||""})`).join(", ")||"Lượt quét";
 return `<div class="req"><span>${esc(ch)} · ${new Date(r.at||Date.now()).toLocaleString("vi-VN",{hour:"2-digit",minute:"2-digit",day:"2-digit",month:"2-digit"})}</span><span class="pill ${s[0]}">${esc(s[1])}${r.state==="xong"&&r.note?" · "+esc(r.note):""}</span></div>`}).join("")}
// ---- Chờ duyệt
function renderWait(){const all=items().filter(it=>!stOf(it));
 const cnt=id=>all.filter(i=>id==="all"||i.st.channel===id).length;
 $("fWait").innerHTML=[["all","Tất cả"],...CHS.map(c=>[c.id,c.name])].map(([id,n])=>`<button class="chip" data-f="${id}" aria-pressed="${fCh===id}">${n} (${cnt(id)})</button>`).join("");
 const list=all.filter(i=>fCh==="all"||i.st.channel===fCh);
 $("gWait").innerHTML=list.length?list.map(it=>`<div class="tile">${thumb(it)}<div class="tinfo"><span class="meta">${esc(CHN[it.st.channel])} · ${esc(it.b.label||it.b.id)}</span><h4>${esc(it.st.title)}</h4></div>
 <div class="tact"><button class="btn ok" data-dec="${esc(it.key)}" data-v="duyet">Duyệt</button><button class="btn ghost" data-dec="${esc(it.key)}" data-v="bo">Bỏ</button></div></div>`).join(""):`<div class="empty" style="grid-column:1/-1">Không còn bài nào chờ duyệt. Sang tab Quét tin để lấy bài mới.</div>`;
 $("bWait").textContent=all.length;$("sWait").textContent=all.length;fitThumbs()}
$("fWait").onclick=e=>{const b=e.target.closest("[data-f]");if(b){fCh=b.dataset.f;renderWait()}};
// ---- Đã duyệt
const NICKN={bds:"Xuân Đông BĐS",phongthuy:"Chuyện Phong Thuỷ",oto:"Chuyện xe sang"};
function stPill(it){const sv=saved[it.key];if(!sv||pend[it.key])return `<span class="pill p-wait">Đã gửi lệnh, đang chạy (khoảng 2–3 phút)</span>`;
 if(sv.state==="dang")return `<span class="pill p-wait">${esc(sv.step||"Đang làm")}…</span>`;
 if(sv.state==="loi")return `<span class="pill p-red">Chưa vào được TikTok: ${esc(sv.err||"lỗi")}</span><button class="btn ok" data-lai="${esc(it.key)}">Gửi lại</button>`;
 if(sv.tiktok&&sv.tiktok.ok)return `<span class="pill p-ok">Đã vào Hộp thư TikTok nick ${esc(NICKN[it.st.channel]||"")}: mở Hộp thư, bấm thông báo, chọn nhạc rồi đăng</span>`;
 return ""}
function renderDone(){const ok=items().filter(it=>stOf(it)==="duyet").sort((a,b)=>((saved[b.key]||{}).at||pend[b.key]||0)-((saved[a.key]||{}).at||pend[a.key]||0));$("sOk").textContent=ok.length;
 const run=ok.filter(it=>pend[it.key]||(saved[it.key]||{}).state==="dang").length;$("sPost").textContent=run;
 $("rDone").innerHTML=ok.length?ok.slice(0,40).map(it=>{const sv=saved[it.key]||{};
  return `<div class="row">${thumb(it)}<div><h4>${esc(it.st.title)}</h4><div class="sub">${esc(CHN[it.st.channel])} · ${esc(it.b.label||it.b.id)}</div>
  <div class="ract">${stPill(it)}${sv.files&&sv.files.length?`<button class="btn primary" data-dl="${esc(it.key)}">Tải về máy</button>`:""}</div></div></div>`}).join(""):`<div class="empty">Chưa có bài nào được duyệt.</div>`;fitThumbs()}
// ---- Cài đặt
const PATURL="https://github.com/settings/personal-access-tokens/new?"+new URLSearchParams({name:"Ban tin tu dong",description:"Trang tool ban tin: duyet, quet, luu khoa",target_name:OWN,expires_in:"none",contents:"write",actions:"write",secrets:"write"});
const KEYS=[["GEMINI_KEY","Khoá Gemini (quét và viết bài)","https://aistudio.google.com/apikey"],["PIXABAY_KEY","Khoá Pixabay (ảnh thật)","https://pixabay.com/api/docs/#api_search_images"],["TIKTOK_CLIENT_KEY","TikTok Client key","https://developers.tiktok.com/apps/"],["TIKTOK_CLIENT_SECRET","TikTok Client secret","https://developers.tiktok.com/apps/"]];
let have=null;
async function loadHave(){if(!PAT)return;try{const r=await gh("/actions/secrets?per_page=100");have=new Set(r.secrets.map(x=>x.name))}catch(e){have=null}renderCai()}
function loadSodium(){return window.sealedBox?Promise.resolve():new Promise((ok,no)=>{const a=document.createElement("script");a.src="vendor/nacl-fast.min.js";a.onload=()=>{const b=document.createElement("script");b.src="vendor/sealedbox.web.js";b.onload=ok;b.onerror=no;document.head.appendChild(b)};a.onerror=no;document.head.appendChild(a)})}
async function saveSecret(name,val){await loadSodium();const k=await gh("/actions/secrets/public-key");const pk=Uint8Array.from(atob(k.key),c=>c.charCodeAt(0));
 const enc=window.sealedBox.seal(new TextEncoder().encode(val),pk);let bin="";enc.forEach(x=>bin+=String.fromCharCode(x));
 await gh("/actions/secrets/"+name,{method:"PUT",body:JSON.stringify({encrypted_value:btoa(bin),key_id:k.key_id})})}
const inp='font:16px Montserrat,sans-serif;padding:11px 14px;border-radius:12px;border:2px solid var(--line);background:transparent;color:var(--ink);width:100%';
function renderCai(){const ck=app.client_key;
 $("cai").innerHTML=`<div class="conn"><b>1. Khoá GitHub ${PAT?'<span class="pill p-ok">Đã có</span>':'<span class="pill p-red">Chưa có</span>'}</b>
 <p class="muted" style="margin:0">Làm một lần trên mỗi điện thoại/máy tính. Bấm “Tạo khoá”, ở mục Repository access chọn <b>Only select repositories → bantin</b>, kéo xuống bấm <b>Generate token</b>, chép khoá rồi dán vào ô dưới.</p>
 <a class="btn ghost" href="${esc(PATURL)}" target="_blank" rel="noopener" style="justify-self:start;text-decoration:none">Tạo khoá GitHub</a>
 <input id="patIn" type="password" placeholder="Dán khoá github_pat_..." style="${inp}">
 <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn primary" id="patSave">Lưu khoá</button>${PAT?'<button class="btn ghost" id="patDel">Xoá khoá khỏi máy này</button>':""}</div></div>
 <div class="conn"><b>2. Khoá dịch vụ (dán một lần, lưu kín trên GitHub)</b><p class="muted" style="margin:0">Ô nào đã có thì bỏ trống. Khoá được mã hoá ngay trên máy anh trước khi gửi, sau này không ai xem lại được, kể cả trang này.</p>
 ${KEYS.map(([n,l,u])=>`<label style="display:grid;gap:6px"><span><b>${esc(l)}</b> ${have?(have.has(n)?'<span class="pill p-ok">Đã có</span>':'<span class="pill p-red">Chưa có</span>'):""} · <a href="${esc(u)}" target="_blank" rel="noopener">mở trang lấy khoá</a></span><input type="password" data-sec="${n}" placeholder="Dán ${esc(l)}" style="${inp}"></label>`).join("")}
 <button class="btn primary" id="secSave" style="justify-self:start" ${PAT?"":"disabled"}>Lưu các khoá</button></div>
 <div class="conn"><b>3. Nick TikTok nhận bài</b><p class="muted" style="margin:0">Bấm Nối, đăng nhập đúng nick rồi bấm Cho phép. Sau khoảng 30 giây trang hiện tên nick.</p>
 ${CHS.map(c=>{const n=nick[c.id]||{};return `<div class="req"><span><b>${esc(c.name)}</b> → ${esc(NICKN[c.id])}${n.ok?` · đã nối: <b>${esc(n.name||"")}</b>`:n.err?` · <span style="color:var(--red)">${esc(n.err)}</span>`:" · chưa nối"}</span><button class="btn ${n.ok?"ghost":"ok"}" data-noi="${c.id}" ${ck?"":"disabled"}>${n.ok?"Nối lại":"Nối nick"}</button></div>`}).join("")}
 ${ck?"":'<p class="muted" style="margin:0">Lưu TikTok Client key ở mục 2 trước.</p>'}</div>`;
 const ps=$("patSave");if(ps)ps.onclick=async()=>{const v=$("patIn").value.trim();if(!v)return;PAT=v;try{const r=await gh("");if(!r.permissions||!r.permissions.push)throw 0;localStorage.setItem("bt_pat",v);toast("Đã lưu khoá");SHA="";load();loadHave()}catch(e){PAT=localStorage.getItem("bt_pat")||"";toast("Khoá chưa đúng, anh kiểm tra lại")}renderCai()};
 const pd=$("patDel");if(pd)pd.onclick=()=>{localStorage.removeItem("bt_pat");PAT="";renderCai()};
 const ss=$("secSave");if(ss)ss.onclick=async()=>{const L=[...document.querySelectorAll("[data-sec]")].map(i=>[i.dataset.sec,i.value.trim()]).filter(x=>x[1]);if(!L.length)return toast("Anh chưa dán khoá nào");ss.disabled=true;
  try{for(const [n,v] of L){await saveSecret(n,v);if(n==="TIKTOK_CLIENT_KEY")await putFile("data/app.json",{...app,client_key:v,redirect_uri:app.redirect_uri||"https://"+OWN+".github.io/"+REPO+"/callback.html"},"Lưu client key TikTok")}
   toast("Đã lưu "+L.length+" khoá");loadHave()}catch(e){toast(e.status===403?"Khoá GitHub thiếu quyền Secrets, anh tạo lại khoá bằng nút Tạo khoá":"Lưu chưa được, anh thử lại")}ss.disabled=false}}
// ---- xem bài
function openStory(key){const it=items().find(i=>i.key===key);if(!it)return;const st=it.st,n=st.slides.length,d=stOf(it);
 const src=(st.sources||[]).filter(([,u])=>okUrl(u)).map(([x,u])=>`<a href="${esc(u)}">${esc(x)}</a>`).join(" · ");
 $("dTitle").textContent=st.title;
 $("dContent").innerHTML=`<div class="strip" tabindex="0">${st.slides.map((s,i)=>card(st,s,i,n)).join("")}</div><div class="dbody"><p class="lab">Lời đọc</p><ol>${st.slides.map((s,i)=>`<li><b>${i+1}/${n}</b> ${esc(s.v)}</li>`).join("")}</ol><p style="white-space:pre-line"><b>Caption:</b>
${esc(st.caption)}
${esc((st.hashtags||[]).join(" "))}</p><p><b>Nguồn:</b> ${src||"Nội dung kiến thức, không trích báo"}</p></div>
 ${d?"":`<div class="dfoot"><button class="btn ok" data-dec="${esc(key)}" data-v="duyet">Duyệt bài này</button><button class="btn ghost" data-dec="${esc(key)}" data-v="bo">Bỏ</button></div>`}`;
 $("dlg").showModal()}
$("dClose").onclick=()=>$("dlg").close();
document.addEventListener("click",async e=>{const t=e.target.closest("[data-open],[data-dec],[data-dl],[data-lai],[data-noi]");if(!t)return;
 if(t.dataset.open)return openStory(t.dataset.open);
 if(t.dataset.dl)return downloadZip(t.dataset.dl,t);
 if(t.dataset.noi){if(!PAT)return toast("Anh lưu khoá GitHub ở mục 1 trước nhé");const q=new URLSearchParams({client_key:app.client_key,scope:"user.info.basic,video.upload",response_type:"code",redirect_uri:app.redirect_uri||location.origin+"/bantin/callback.html",state:t.dataset.noi});location.href="https://www.tiktok.com/v2/auth/authorize/?"+q;return}
 try{if(t.dataset.dec){const key=t.dataset.dec;if($("dlg").open)$("dlg").close();
   if(t.dataset.v==="duyet"){await run("duyet.yml",{key,lai:"0"});pend[key]=Date.now();all();toast("Đã duyệt. Bài đang vào Hộp thư TikTok, khoảng 2–3 phút")}
   else{if(!PAT)throw new Error("nopat");bo[key]={at:Date.now()};all();await putFile("data/bo/"+key+".json",{at:Date.now()},"Bỏ "+key);toast("Đã bỏ bài")}}
  else if(t.dataset.lai){const key=t.dataset.lai;await run("duyet.yml",{key,lai:"1"});pend[key]=Date.now();all();toast("Đang gửi lại vào Hộp thư TikTok")}}
 catch(err){if(err.message==="nopat"){toast("Anh cần nhập khoá GitHub ở tab Cài đặt (làm một lần)");openTab("cai")}else toast("Chưa gửi được, anh thử lại")}});
// ---- tải zip
const CRC=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
function crc32(u){let c=0xFFFFFFFF;for(let i=0;i<u.length;i++)c=CRC[(c^u[i])&255]^(c>>>8);return(c^0xFFFFFFFF)>>>0}
function makeZip(files){const enc=new TextEncoder(),parts=[],cen=[];let off=0;
 for(const f of files){const name=enc.encode(f.name),d=f.data,crc=crc32(d);
  const h=new DataView(new ArrayBuffer(30));h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x0800,true);h.setUint32(14,crc,true);h.setUint32(18,d.length,true);h.setUint32(22,d.length,true);h.setUint16(26,name.length,true);
  parts.push(new Uint8Array(h.buffer),name,d);
  const c=new DataView(new ArrayBuffer(46));c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x0800,true);c.setUint32(16,crc,true);c.setUint32(20,d.length,true);c.setUint32(24,d.length,true);c.setUint16(28,name.length,true);c.setUint32(42,off,true);
  cen.push(new Uint8Array(c.buffer),name);off+=30+name.length+d.length}
 const cs=cen.reduce((a,b)=>a+b.length,0),e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,cs,true);e.setUint32(16,off,true);
 const all=[...parts,...cen,new Uint8Array(e.buffer)],out=new Uint8Array(all.reduce((a,b)=>a+b.length,0));let p=0;for(const a of all){out.set(a,p);p+=a.length}return out}
async function downloadZip(key,btn){const sv=saved[key];if(!sv||!sv.files)return;btn.disabled=true;const old=btn.textContent;btn.textContent="Đang chuẩn bị…";
 try{const folder=key.replace(/_(\d+)$/,"-tin-$1");const files=[];for(const f of sv.files){const r=await fetch("../"+f);if(!r.ok)throw new Error(f);files.push({name:folder+"/"+f.split("/").pop().replace(/-[0-9a-f]{6}\.jpg$/,".jpg"),data:new Uint8Array(await r.arrayBuffer())})}
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([makeZip(files)],{type:"application/zip"}));a.download=folder+".zip";document.body.appendChild(a);a.click();a.remove();
  toast("Đã tải "+folder+".zip, anh giải nén là có ảnh và caption")}
 catch(err){toast("Chưa tải được, anh thử lại")}finally{btn.disabled=false;btn.textContent=old}}
// ---- tabs
document.querySelector(".tabbar").onclick=e=>{const b=e.target.closest("[data-t]");if(b)openTab(b.dataset.t)};
const all=()=>{renderWait();renderDone()};
renderScan();all();renderCai();load();loadHave();
}
