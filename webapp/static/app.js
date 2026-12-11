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
 const board=Array(16).fill(null);
 let drag=null;
 const art={heart:"/static/gifts/heart.svg",bear:"/static/gifts/bear.svg"};
 function draw(){
  grid.innerHTML=board.map((gift,i)=>{
   const img=gift?'<img src="'+art[gift]+'?v=2" alt="'+(gift==="heart"?"Telegram Heart Gift":"Telegram Bear Gift")+'" draggable="false" loading="eager" decoding="async">':"";
   return '<button type="button" class="merge-slot '+(gift?"has-gift "+gift:"empty")+'" data-slot="'+i+'" aria-label="'+(gift?gift+" gift":"Bo‘sh joy")+'">'+img+'</button>';
  }).join("");
  grid.querySelectorAll("img").forEach(img=>img.addEventListener("error",()=>{img.alt="Gift rasmi yuklanmadi";img.classList.add("image-error");}));
  const count=board.filter(Boolean).length;
  $("merge-count").textContent=String(count);
  $("merge-bears").textContent=String(board.filter(x=>x==="bear").length);
  $("merge-add").disabled=count===16;
 }
 function addHeart(){
  const i=board.indexOf(null);
  if(i<0){setStatus("merge-status","Maydon to‘la. Avval ikkita Heart Gift'ni birlashtir.");return;}
  board[i]="heart";draw();
  setStatus("merge-status","Heart Gift qo‘shildi. Uni ikkinchi yurak ustiga sudra.");
 }
 function combine(from,to){
  if(from===to||!board[from]||!board[to])return;
  if(board[from]==="heart"&&board[to]==="heart"){
   board[from]=null;board[to]="bear";draw();
   setStatus("merge-status","Zo‘r! Ikkita Heart Gift bitta Bear Gift bo‘ldi.");
  }else setStatus("merge-status","Faqat ikkita Heart Gift birlashadi.");
 }
 function clearDrag(){
  if(!drag)return;
  const el=grid.querySelector('[data-slot="'+drag.from+'"]');
  if(el){el.classList.remove("dragging");el.style.transform="";el.style.zIndex="";}
  drag=null;
 }
 grid.addEventListener("pointerdown",e=>{
  const tile=e.target.closest("[data-slot]");
  if(!tile||!grid.contains(tile))return;
  const from=Number(tile.dataset.slot);
  if(!board[from])return;
  e.preventDefault();
  drag={from,pointerId:e.pointerId,x:e.clientX,y:e.clientY,moved:false};
  tile.classList.add("dragging");
  try{grid.setPointerCapture(e.pointerId);}catch(_){}
 });
 grid.addEventListener("pointermove",e=>{
  if(!drag||e.pointerId!==drag.pointerId)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;
  const el=grid.querySelector('[data-slot="'+drag.from+'"]');
  if(el&&drag.moved)el.style.transform="translate3d("+dx+"px,"+dy+"px,0) scale(1.08)";
 });
 grid.addEventListener("pointerup",e=>{
  if(!drag||e.pointerId!==drag.pointerId)return;
  const from=drag.from,moved=drag.moved;
  const source=grid.querySelector('[data-slot="'+from+'"]');
  if(source)source.style.pointerEvents="none";
  const target=document.elementFromPoint(e.clientX,e.clientY)?.closest("[data-slot]");
  const to=target&&grid.contains(target)?Number(target.dataset.slot):-1;
  if(source)source.style.pointerEvents="";
  clearDrag();
  if(moved&&to>=0)combine(from,to);
 });
 grid.addEventListener("pointercancel",clearDrag);
 $("merge-add").addEventListener("click",addHeart);
 $("merge-restart").addEventListener("click",()=>{
  clearDrag();board.fill(null);draw();
  setStatus("merge-status","Maydon tozalandi. Gift qo‘shish bilan boshlagin.");
 });
 draw();
}

async function finishGame(kind,score){
 try{const result=await api("/api/games/finish",{method:"POST",body:JSON.stringify({game:kind,score})});updateBalance(result.coins);loadPlayerProgress();}
 catch(e){setStatus(kind==="memory"?"memory-status":"merge-status",e.message,true);}
}
async function loadPlayerProgress(){
 try{const p=await api("/api/player/progress");$("player-level").textContent=p.level;$("player-xp").textContent=p.xp;$("next-xp").textContent=p.next_level_xp;$("xp-fill").style.width=p.xp_percent+"%";$("energy-value").textContent=p.energy+" / "+p.max_energy;$("energy-fill").style.width=(p.energy/p.max_energy*100)+"%";}
 catch(e){console.warn("Progress yuklanmadi:",e.message);}
}
