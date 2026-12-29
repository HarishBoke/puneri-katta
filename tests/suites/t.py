import asyncio,sys
from playwright.async_api import async_playwright
MOCK=r"""
window.__autoYes=true;addEventListener("DOMContentLoaded",()=>{new MutationObserver(()=>{if(!window.__autoYes)return;const b=document.querySelector(".mdl [data-m=\"1\"]");if(b&&!b.dataset.ac){b.dataset.ac=1;setTimeout(()=>b.click(),40)}}).observe(document.body,{childList:true,subtree:true})});

(()=>{const store={},subs=[];
const notify=()=>subs.forEach(s=>s());
const snap=(p)=>({exists:p in store,id:p.split('/').pop(),data:()=>JSON.parse(JSON.stringify(store[p]||{}))});
const coll=(p)=>({metadata:{fromCache:false},docs:Object.keys(store).filter(k=>k.startsWith(p+'/')&&k.split('/').length===p.split('/').length+1).map(snap)});
const RULES=[["config","view","admin"],["roster","view","admin"],["contacts","admin","self"],["contacts/{self}","view","interact"],["members","view","admin"],["members/{self}","view","interact"],["checkins","view","admin"],["checkins/{self}","view","interact"],["xch","view","admin"],["xch/{self}","view","interact"],["fin","view","admin"],["fin/{self}","view","interact"],["notes","view","admin"],["notes/{self}","view","interact"],["att","view","admin"],["att/{self}","view","interact"],["fac","view","admin"],["fac/{self}","view","interact"],["meetings","view","admin"],["ledger","view","admin"]];
const LV={none:0,view:1,interact:2,admin:3};
const who=async()=>{const id=await user.id();const lvl=(await user.isOwner()||await user.canEdit())?'admin':(window.__lvl||'interact');return{id,lvl}};
const allowed=(p,mode,id,lvl)=>{const sg=p.split('/');if(sg[0]==='data'&&sg[1]==='users')return sg[2]===id&&LV[lvl]>=(mode==='w'?2:1);let best=null,bl=-1;for(const r of RULES){const rs=r[0].split('/');if(rs.length>sg.length)continue;if(rs.every((x,i)=>x==='{self}'?sg[i]===id:x===sg[i])&&rs.length>bl){best=r;bl=rs.length}}if(!best)return lvl==='admin';const need=mode==='w'?best[2]:best[1];if(need==='self')return sg[1]===id&&LV[lvl]>=2;return LV[lvl]>=LV[need]};
const deny=p=>{const e=new Error('permission-denied: '+p);e.code='permission-denied';return e};
window.__denied=[];
const segs=p=>p.split('/').filter(Boolean).length;
const db={doc:p=>{if(segs(p)%2){const e=new Error('Invalid document path: '+p);return{get:async()=>{throw e},set:async()=>{throw e},delete:async()=>{throw e},onSnapshot:(f,er)=>{setTimeout(()=>er&&er(e))}}}return({get:async()=>snap(p),set:async d=>{const w=await who();if(!allowed(p,'w',w.id,w.lvl)){window.__denied.push(p);throw deny(p)}store[p]=JSON.parse(JSON.stringify(d));setTimeout(notify)},delete:async()=>{const w=await who();if(!allowed(p,'w',w.id,w.lvl)){window.__denied.push(p);throw deny(p)}delete store[p];setTimeout(notify)},onSnapshot:(f)=>{const s=()=>f(snap(p));subs.push(s);setTimeout(s)}})},
 collection:p=>segs(p)%2==0?({onSnapshot:(f,er)=>{setTimeout(()=>er&&er(new Error('Invalid collection path: '+p)))}}):({onSnapshot:(f)=>{const s=()=>f(coll(p));subs.push(s);setTimeout(s)}})};
window.__store=store;
const user={id:async()=>'u1',canEdit:async()=>true,can:async()=>true,isOwner:async()=>true,me:async()=>({name:'Asha'}),profiles:async ids=>Object.fromEntries(ids.map(i=>[i,{name:'Asha',email:'a@x.com'}]))};
const ai={overall:7,sections:{business:{score:7,missing:['cash runway'],rewrite:'Better text'},personal:{score:6,missing:[]},family:{score:5,missing:[]},issue:{score:8,missing:[]}},tips:['Add runway']};
const sample=async(i,o)=>{o?.onText?.({text:'Brief text'});return{text:'Brief text'}};sample.json=async()=>ai;
window.FB={invite:async()=>{},uninvite:async()=>{},listInvites:async()=>[],importOld:async()=>({written:0,skipped:[]}),signOut:async()=>{},email:'',ownerEmail:'harish.ivision@gmail.com'};window.claude={use:async n=>({db,user,sample}[n]??null)};})();
"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':390,'height':800})
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.add_init_script(MOCK)
    await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
    await pg.goto('file://__KIT__/index.html#setup');await pg.wait_for_timeout(500)
    await pg.fill('#np1','correct horse battery');await pg.fill('#np2','correct horse battery');await pg.click('#npSave');await pg.wait_for_timeout(1500)
    await pg.fill('#pName','Asha Rao');await pg.click('#joinBtn');await pg.wait_for_timeout(300)
    await pg.click('[data-approve="u1"]');await pg.wait_for_timeout(300)
    await pg.goto('file://__KIT__/index.html#checkin');await pg.wait_for_timeout(600)
    await pg.fill("[data-k=business][data-pf=t]","Revenue grew");await pg.click("[data-addpt=business]");await pg.fill("[data-k=business][data-pi=\"1\"][data-pf=n]","Rev 2Cr");await pg.click('[data-fp="business"][data-core="Fearful"]');await pg.click('[data-fp="business"][data-sec="Anxious"]');await pg.click('[data-fp="business"][data-add="Fearful/Anxious/Worried"]')
    await pg.select_option('[data-k=business][data-pi="1"][data-pf=i]','-1');await pg.click('#aiBtn');await pg.wait_for_timeout(300);await pg.click('#subBtn');await pg.wait_for_timeout(500)
    print('sub:',await pg.text_content('#subMsg'))
    for v in ['journal','exchange','meeting','goals','discipline','setup']:
      await pg.goto('file://__KIT__/index.html#'+v);await pg.wait_for_timeout(500)
      if v=='exchange':
        await pg.fill('#xTitle','Need a CA');await pg.click('#xPost');await pg.wait_for_timeout(300);print('posts:',await pg.locator('.xc').count())
      if v=='meeting':print('cards:',await pg.locator('.ci').count(),await pg.text_content('#agenda'))
      if v=='journal':
        await pg.fill('#jText','x');await pg.click('[data-fp="journal"][data-core="Sad"]');await pg.click('#jSave');await pg.wait_for_timeout(300);print('j:',await pg.locator('#jList .card').count())
    await pg.goto('file://__KIT__/index.html#goals');await pg.wait_for_timeout(400);await pg.screenshot(path='__ASSETS__/goals.png',full_page=False)
    await pg.goto('file://__KIT__/index.html#checkin');await pg.wait_for_timeout(600);await pg.evaluate("document.querySelector('#pts-business').scrollIntoView()");await pg.screenshot(path='__ASSETS__/ci.png');await pg.goto('file://__KIT__/index.html#meeting');await pg.wait_for_timeout(500);await pg.click('.ci summary');await pg.screenshot(path='__ASSETS__/mt.png',full_page=True)
    print('STORE',await pg.evaluate("JSON.stringify(Object.keys(window.__store))"));print('SAMPLE',await pg.evaluate("JSON.stringify(window.__store[Object.keys(window.__store).find(k=>k.includes('/m/')&&k.startsWith('checkins'))]).slice(0,200)"));print('ERRS',errs);await b.close()
asyncio.run(main())
