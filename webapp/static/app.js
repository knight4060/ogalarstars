const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const user = tg?.initDataUnsafe?.user;
const initData = tg?.initData || "";
const authHeaders = {"Authorization": "tma " + initData, "Content-Type":"application/json"};
const $ = (id) => document.getElementById(id);
const money = (n) => Number(n || 0).toLocaleString("uz-UZ");
const setStatus = (id, message, error=false) => {
  const el=$(id); if(el){el.textContent=message;el.classList.toggle("error",error);}
};
async function api(path, options={}) {
  const response=await fetch(path,{...options,headers:{...authHeaders,...(options.headers||{})}});
  const data=await response.json().catch(()=>({detail:"Server javobini o'qib bo'lmadi."}));
  if(!response.ok) throw new Error(data.detail || "Xatolik yuz berdi.");
  return data;
}
if (user?.first_name) {
  const small=document.querySelector(".brand-copy small");
  if(small) small.textContent="SALOM, "+user.first_name.toUpperCase();
}
if(user?.photo_url){const avatar=$("avatar");avatar.textContent="";avatar.style.backgroundImage='url("'+user.photo_url+'")';}
const cardHolder=$("card-holder");
if(cardHolder&&user?.first_name) cardHolder.textContent=(user.first_name+(user.last_name?" "+user.last_name:"")).toUpperCase();
const cardNumber=$("card-number");
const cardLast4=new URLSearchParams(window.location.search).get("card_last4");
if(cardNumber&&/^\d{4}$/.test(cardLast4||"")) cardNumber.innerHTML="XXXX XXXX XXXX <b>"+cardLast4+"</b>";
const home=document.querySelector("#home > .hero");
const pages={giveaway:$("page-giveaway"),cases:$("page-cases"),games:$("page-games"),rewards:$("page-rewards"),prizes:$("page-prizes")};
const dockItems=document.querySelectorAll(".dock-item");
function setActiveDock(page){const activePage=page==="prizes"?"games":page;dockItems.forEach(item=>item.classList.toggle("active",item.dataset.page===activePage||(page==="home"&&item.dataset.dock==="home")));}
function showPage(page){
  home.hidden=page!=="home";
  Object.entries(pages).forEach(([key,el])=>el.hidden=key!==page);
  setActiveDock(page);window.scrollTo({top:0,behavior:"smooth"});
  if(page==="giveaway") loadGiveaways();
  if(page==="cases") loadCases();
  if(page==="rewards") loadRewards();
  if(page==="games") loadPlayerProgress();
}
window.ogShowPage = function(page){ if (!pages[page] && page !== "home") return; showPage(page); };
document.querySelectorAll("[data-page]").forEach(button=>button.addEventListener("click",event=>{event.preventDefault();window.ogShowPage(button.dataset.page);}));
document.querySelectorAll('[data-dock="home"],[data-home]').forEach(control=>control.addEventListener("click",event=>{if(control.tagName==="A")event.preventDefault();window.ogShowPage("home");}));
function updateBalance(value){const el=$("balance");if(el)el.textContent=money(value);}
async function loadMe(){
  try{const me=await api("/api/me");updateBalance(me.coins);if(cardHolder&&me.first_name)cardHolder.textContent=(me.first_name+" "+(me.last_name||"")).trim().toUpperCase();if(cardNumber)cardNumber.innerHTML="XXXX XXXX XXXX <b>"+me.card_last4+"</b>";if(me.user_id===7922383397){$("giveaway-admin").hidden=false;$("case-admin").hidden=false;}}
  catch(e){console.warn("Profil yuklanmadi:",e.message);}
}
function renderEmpty(container,message){container.innerHTML='<div class="empty-state"><span class="empty-line"></span><strong>'+message+'</strong></div>';}
async function loadGiveaways(){
 const root=$("giveaway-list");if(root.dataset.loaded==="1")return;
 try{
  const rows=await api("/api/giveaways");root.dataset.loaded="1";
  if(!rows.length){renderEmpty(root,"Hozircha faol giveaway yo'q");return;}
  root.innerHTML=rows.map(g=>'<article class="live-card"><div class="live-card-top"><span class="eyebrow">GIVEAWAY #'+g.id+'</span><span class="live-tag">FAOL</span></div><h3>'+escapeHtml(g.title)+'</h3><p>'+escapeHtml(g.description||"")+'</p><div class="live-meta"><span>Sovrin: '+escapeHtml(g.prize)+'</span><span>'+g.participants+' qatnashchi</span></div><button class="action-button" data-join="'+g.id+'" '+(g.joined?'disabled':'')+'>'+(g.joined?"Qatnashyapsan":"Qatnashish")+'</button></article>').join("");
  root.querySelectorAll("[data-join]").forEach(btn=>btn.addEventListener("click",async()=>{btn.disabled=true;try{await api("/api/giveaways/join",{method:"POST",body:JSON.stringify({giveaway_id:Number(btn.dataset.join)})});btn.textContent="Qatnashyapsan";}catch(e){btn.disabled=false;alert(e.message);}}));
 }catch(e){renderEmpty(root,e.message);}
}
async function loadCases(){
 const root=$("case-list");if(root.dataset.loaded==="1")return;
 try{
  const rows=await api("/api/cases");root.dataset.loaded="1";
  root.innerHTML = rows.map(c => `<article class="live-card"><div class="live-card-top"><span class="eyebrow">OGALAR CASE</span><span class="case-cost">${c.cost} COINS</span></div><h3>${escapeHtml(c.title)}</h3><p>Yutuq oraligi: ${c.reward_min}–${c.reward_max} coin.</p><button class="action-button" data-case="${c.id}">Case ochish</button></article>`).join("");
  root.querySelectorAll("[data-case]").forEach(btn=>btn.addEventListener("click",async()=>{btn.disabled=true;btn.textContent="Ochilyapti...";try{const result=await api("/api/cases/open",{method:"POST",body:JSON.stringify({case_id:Number(btn.dataset.case)})});updateBalance(result.balance);alert("Tabriklaymiz! "+result.prize+" coin yutding.");}catch(e){alert(e.message);}finally{btn.disabled=false;btn.textContent="Case ochish";}}));
 }catch(e){renderEmpty(root,e.message);}
}
async function loadRewards(){
 const root=$("rewards-list");if(root.dataset.loaded==="1")return;
 try{
  const data=await api("/api/rewards");root.dataset.loaded="1";
  const all=[...data.activity.map(x=>({title:x.title,detail:x.details,status:x.status,date:x.created_at})),...data.prize_requests.map(x=>({title:x.gift_name,detail:"Sovrin so'rovi #"+x.id,status:x.status,date:x.created_at}))];
  if(!all.length){renderEmpty(root,"Hozircha yutuqlar yo'q");return;}
  root.innerHTML=all.map(x=>'<article class="reward-row"><div><strong>'+escapeHtml(x.title)+'</strong><small>'+escapeHtml(x.detail||"")+' · '+escapeHtml(x.date||"")+'</small></div><span class="reward-status">'+escapeHtml(x.status)+'</span></article>').join("");
 }catch(e){renderEmpty(root,e.message);}
}
function escapeHtml(value){return String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));}
$("daily-claim")?.addEventListener("click",async()=>{
 const btn=$("daily-claim");btn.disabled=true;
 try{const result=await api("/api/games/daily",{method:"POST"});updateBalance(result.balance);setStatus("game-status","+50 OGALAR COINS qo'shildi. Ertaga yana kel!");}
 catch(e){setStatus("game-status",e.message,true);}
 finally{btn.disabled=false;}
});
loadMe();

$("create-giveaway")?.addEventListener("click",async()=>{
 const btn=$("create-giveaway");btn.disabled=true;
 try{await api("/api/admin/giveaways",{method:"POST",body:JSON.stringify({title:$("new-giveaway-title").value,prize:$("new-giveaway-prize").value,description:$("new-giveaway-description").value})});$("giveaway-list").dataset.loaded="";setStatus("giveaway-admin-status","Giveaway yaratildi.");await loadGiveaways();}
 catch(e){setStatus("giveaway-admin-status",e.message,true);}
 finally{btn.disabled=false;}
});
$("create-case")?.addEventListener("click",async()=>{
 const btn=$("create-case");btn.disabled=true;
 try{await api("/api/admin/cases",{method:"POST",body:JSON.stringify({title:$("new-case-title").value,cost:Number($("new-case-cost").value),reward_min:Number($("new-case-min").value),reward_max:Number($("new-case-max").value)})});$("case-list").dataset.loaded="";setStatus("case-admin-status","Case yaratildi.");await loadCases();}
 catch(e){setStatus("case-admin-status",e.message,true);}
 finally{btn.disabled=false;}
});

window.ogLoadGiveaways = loadGiveaways;
window.ogLoadCases = loadCases;
window.ogLoadRewards = loadRewards;



/* Mini games: initialize only when a game row is opened */
let memoryInitialized=false, mergeInitialized=false;
function openMiniGame(name){
  document.querySelectorAll(".game-play").forEach(el=>el.hidden=el.id!=="game-"+name);
  document.querySelectorAll("[data-open-game]").forEach(el=>el.classList.toggle("selected",el.dataset.openGame===name));
  if(name==="memory"&&!memoryInitialized){initMemory();memoryInitialized=true;}
  if(name==="merge"&&!mergeInitialized){initGiftMerge();mergeInitialized=true;}
}
document.querySelectorAll("[data-open-game]").forEach(row=>row.addEventListener("click",()=>openMiniGame(row.dataset.openGame)));
$("open-prizes")?.addEventListener("click",()=>window.ogShowPage("prizes"));
$("back-to-games")?.addEventListener("click",()=>window.ogShowPage("games"));

function initMemory(){
 const grid=$("memory-grid"); if(!grid)return;
 const gifts=["gift-bear","gift-rose","gift-cake","gift-star","gift-diamond","gift-box","gift-secret","gift-premium"];
 let deck=[],open=[],matched=[],moves=0,lock=false;
 function start(){
  deck=[...gifts,...gifts].sort(()=>Math.random()-.5);open=[];matched=[];moves=0;lock=false;
  $("memory-moves").textContent="0";$("memory-pairs").textContent="0/8";
  setStatus("memory-status","Gift juftlarini top.");
  grid.innerHTML=deck.map((gift,i)=>'<button class="memory-tile" type="button" data-memory="'+i+'"><span>?</span><svg viewBox="0 0 64 64"><use href="/static/gifts.svg#'+gift+'"/></svg></button>').join("");
  grid.querySelectorAll("[data-memory]").forEach(btn=>btn.addEventListener("click",()=>flip(Number(btn.dataset.memory),btn)));
 }
 function flip(i,btn){
  if(lock||matched.includes(i)||open.includes(i))return;
  btn.classList.add("revealed");btn.querySelector("span").textContent="";open.push(i);
  if(open.length!==2)return;
  moves++;$("memory-moves").textContent=String(moves);
  const [a,b]=open;
  if(deck[a]===deck[b]){
   matched.push(a,b);open=[];$("memory-pairs").textContent=(matched.length/2)+"/8";
   [a,b].forEach(n=>grid.querySelector('[data-memory="'+n+'"]').classList.add("matched"));
   if(matched.length===16){setStatus("memory-status","Barcha gift juftlarini "+moves+" urinishda topding!");finishGame("memory",moves);}
  }else{
   lock=true;setTimeout(()=>{[a,b].forEach(n=>{const el=grid.querySelector('[data-memory="'+n+'"]');if(el){el.querySelector("span").textContent="?";el.classList.remove("revealed");}});open=[];lock=false;},700);
  }
 }
 $("memory-start").addEventListener("click",start);start();
}
function initGiftMerge(){
 const grid=$("merge-grid");if(!grid)return;
 const gifts=["gift-bear","gift-rose","gift-cake","gift-star","gift-diamond","gift-box","gift-secret","gift-premium"];
 let board=[],score=0,best=2,finishSent=false;
 function giftFor(v){return gifts[Math.min(7,Math.max(0,Math.round(Math.log2(v))-1))];}
 function spawn(){const empty=[];board.forEach((v,i)=>{if(!v)empty.push(i);});if(empty.length){const i=empty[Math.floor(Math.random()*empty.length)];board[i]=Math.random()<.9?2:4;}}
 function draw(){
  grid.innerHTML=board.map(v=>{
   const index=v?Math.min(8,Math.max(0,Math.round(Math.log2(v))-1)):-1;
   const pos=index<0?"":("background-position:"+((index%3)*50)+"% "+(Math.floor(index/3)*50)+"%;");
   return '<div class="merge-tile '+(v?'v'+Math.min(v,2048):'empty')+'" '+(v?'style="background-image:url(https://static.content.images.frontend.dropstab.com/what_are_telegram_gifts_2_6ed9416b7a.webp);'+pos+'" aria-label="Telegram gift"':'aria-hidden="true"')+'></div>';
  }).join("");
  $("merge-score").textContent=String(score);$("merge-best").textContent=String(best);
 }
 function reset(){board=Array(16).fill(0);score=0;best=2;spawn();spawn();draw();setStatus("merge-status","Bir xil Telegram giftlarini qo‘shib, keyingi giftni och.");}
 function canMove(){for(let r=0;r<4;r++)for(let c=0;c<4;c++){const v=board[r*4+c];if(!v)return true;if(c<3&&v===board[r*4+c+1])return true;if(r<3&&v===board[(r+1)*4+c])return true;}return false;}
 function move(dir){
  const before=board.join(",");
  for(let line=0;line<4;line++){
   const ids=[];for(let k=0;k<4;k++){let row,col;if(dir==="left"){row=line;col=k;}else if(dir==="right"){row=line;col=3-k;}else if(dir==="up"){row=k;col=line;}else{row=3-k;col=line;}ids.push(row*4+col);}
   const vals=ids.map(i=>board[i]).filter(Boolean),out=[];
   for(let j=0;j<vals.length;j++){if(vals[j]===vals[j+1]){out.push(vals[j]*2);score+=vals[j]*2;j++;}else out.push(vals[j]);}
   while(out.length<4)out.push(0);ids.forEach((id,k)=>board[id]=out[k]);
  }
  if(before===board.join(","))return;
  spawn();best=Math.max(best,...board);draw();if(best>=2048&&!finishSent){finishSent=true;finishGame("merge",score);}
  if(!canMove())setStatus("merge-status","Joy qolmadi. Yangi o‘yin boshlashing mumkin.");
 }
 document.querySelectorAll("[data-merge]").forEach(btn=>btn.addEventListener("click",()=>move(btn.dataset.merge)));
 document.addEventListener("keydown",e=>{if(!$("game-merge").hidden){const map={ArrowUp:"up",ArrowDown:"down",ArrowLeft:"left",ArrowRight:"right"};if(map[e.key]){e.preventDefault();move(map[e.key]);}}});
 let dragStart=null;
 grid.addEventListener("pointerdown",e=>{dragStart={x:e.clientX,y:e.clientY};grid.setPointerCapture(e.pointerId);});
 grid.addEventListener("pointerup",e=>{
  if(!dragStart)return;
  const dx=e.clientX-dragStart.x,dy=e.clientY-dragStart.y;dragStart=null;
  if(Math.max(Math.abs(dx),Math.abs(dy))<24)return;
  move(Math.abs(dx)>Math.abs(dy)?(dx>0?"right":"left"):(dy>0?"down":"up"));
 });
 grid.addEventListener("pointercancel",()=>{dragStart=null;});
 $("merge-restart").addEventListener("click",reset);reset();
}
async function finishGame(kind,score){
 try{const result=await api("/api/games/finish",{method:"POST",body:JSON.stringify({game:kind,score})});updateBalance(result.coins);loadPlayerProgress();}
 catch(e){setStatus(kind==="memory"?"memory-status":"merge-status",e.message,true);}
}
async function loadPlayerProgress(){
 try{const p=await api("/api/player/progress");$("player-level").textContent=p.level;$("player-xp").textContent=p.xp;$("next-xp").textContent=p.next_level_xp;$("xp-fill").style.width=p.xp_percent+"%";$("energy-value").textContent=p.energy+" / "+p.max_energy;$("energy-fill").style.width=(p.energy/p.max_energy*100)+"%";}
 catch(e){console.warn("Progress yuklanmadi:",e.message);}
}
