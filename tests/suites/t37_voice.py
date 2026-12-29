# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u5','Amol','member')]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[];ctx=await b.new_context(viewport={'width':390,'height':900})
    MOCKV=MOCK.replace("sample.json=async()=>ai","sample.json=async(p)=>String(p).includes('spoken monthly check-in')?window.__VC:ai").replace("use:async n=>({db,user,sample","use:async n=>({db,user,sample,dictation:window.__DICT,tts:window.__TTS")
    VCJS='''window.__VC={sections:{business:{points:[{t:'Revenue up on new export order',n:'42L',i:1},{t:'Lost a distributor',n:'',i:-1}],pulse:7,feelings:['Happy/Optimistic/Hopeful','Not/A/Feeling'],private:false},personal:{points:[{t:'Sleeping badly, worried about cash',n:'5 h/night',i:-1}],pulse:4,feelings:['Fearful/Anxious/Worried'],private:true},family:{points:[],pulse:null,feelings:[]}},issue:{title:'Hiring a sales head',sev:4,ask:'Who has hired one recently?'},goals:{},questions:['What is your cash runway in months?','How did the family month go?'],summary:'ok'};
(function(){let st=null,fin=null,par=null;window.__DICT={onPartial(f){par=f},onFinal(f){fin=f},onState(f){st=f},async start(){st&&st({state:'listening'});setTimeout(()=>{par&&par({text:'Revenue forty two'});fin&&fin({text:'Revenue 42 lakhs up from 38.'})},200)},async stop(){st&&st({state:'idle',reason:'stopped'})}};window.__TTS={async speak(t){window.__spoke=t},onState(){},stop(){}}})();'''
    async def page(uid,owner):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      m=(VCJS+MOCKV) if owner else (VCJS+MOCKV).replace("canEdit:async()=>true","canEdit:async()=>false").replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'",f"id:async()=>'{uid}'")
      await pg.add_init_script(m);return pg
    A=await page('u1',True);await A.goto(U+'#setup');await A.wait_for_timeout(400)
    await A.fill('#np1',P);await A.fill('#np2',P);await A.click('#npSave');await A.wait_for_timeout(1300)
    await A.fill('#pName','Harish');await A.click('#joinBtn');await A.wait_for_timeout(400);await A.click('[data-approve="u1"]');await A.wait_for_timeout(1200)
    await A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))")
    pages={}
    for uid,nm,_ in ROLES:
      pg=await page(uid,False);await pg.goto(U+'#setup')
      for _t in range(4):
        try:
          await pg.wait_for_selector('#up',timeout=4000);break
        except Exception:
          await pg.reload();await pg.wait_for_timeout(1500)
      await pg.fill('#up',P);await pg.uncheck('#upRem');await pg.click('#upGo');await pg.wait_for_timeout(1300)
      await pg.wait_for_selector('#pName',timeout=8000);await pg.fill('#pName',nm);await pg.click('#joinBtn');await pg.wait_for_timeout(400);pages[uid]=pg
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(900)
    for uid,_,_ in ROLES:await A.click(f'[data-approve="{uid}"]');await A.wait_for_timeout(350)
    await A.wait_for_timeout(500)
    for uid,_,role in ROLES:
      if role!='member':await A.wait_for_selector(f'[data-role="{uid}"]',timeout=8000);await A.select_option(f'[data-role="{uid}"]',role);await A.wait_for_timeout(350)
    await A.wait_for_timeout(800)
    M=pages['u5']
    await M.goto(U+'#guide');await M.goto(U+'#checkin');await M.wait_for_timeout(1200)
    ok('voice card shown on check-in',await M.is_visible('#vcCard'));ok('mic button available',await M.is_visible('#vcMic'))
    await M.click('#vcMic');await M.wait_for_timeout(700);ok('dictation fills the box','Revenue 42 lakhs' in await M.input_value('#vcT'))
    ok('mic shows Stop while listening','Stop' in await M.text_content('#vcMic'));await M.click('#vcMic');await M.wait_for_timeout(300);ok('mic back to Tap to speak','Tap to speak' in await M.text_content('#vcMic'))
    await M.fill('#vcT',(await M.input_value('#vcT'))+' Lost a distributor. Sleeping badly. Need a sales head.');await M.click('#vcGo');await M.wait_for_timeout(1500)
    ok('points filled in business',await M.locator('[data-k="business"][data-pf="t"]').count()>=2)
    ok('Claude follow-up questions shown','cash runway' in await M.text_content('#vcCard'))
    await M.click('#vcSay');await M.wait_for_timeout(200);ok('questions read aloud','runway' in (await M.evaluate('window.__spoke||""')))
    d=await M.evaluate("(()=>{const k=Object.keys(JSON.parse(localStorage.getItem('MOCKDB'))).find(k=>k.includes('/draft-'));return JSON.parse(localStorage.getItem('MOCKDB'))[k]})()")
    ok('draft saved with points and numbers',any(p['t']=='Revenue up on new export order' and p['n']=='42L' and p['i']==1 for p in d['sections']['business']['points']))
    ok('invalid feeling dropped',d['sections']['business']['feelings']==['Happy/Optimistic/Hopeful'])
    ok('private section kept private',d['sections']['personal']['share']==False)
    ok('issue and severity set',d['issue']['title']=='Hiring a sales head' and d['issue']['sev']==4)
    await M.click('#vcGo');await M.wait_for_timeout(1500);d2=await M.evaluate("(()=>{const k=Object.keys(JSON.parse(localStorage.getItem('MOCKDB'))).find(k=>k.includes('/draft-'));return JSON.parse(localStorage.getItem('MOCKDB'))[k]})()")
    ok('update does not duplicate points',len([p for p in d2['sections']['business']['points'] if p['t']])==2)
    # paste route (Claude app)
    await M.click('#vcPasteOpen');await M.wait_for_timeout(200);await M.fill('#vcP','Here you go:\n{"sections":{"family":{"points":[{"t":"Daughter started college","n":"","i":1}],"pulse":8,"feelings":[]}},"issue":{},"goals":{},"questions":[]}\nGood luck!')
    await M.click('#vcApply');await M.wait_for_timeout(2200);ok('pasted Claude answer fills family',any(p['t']=='Daughter started college' for p in (await M.evaluate("(()=>{const k=Object.keys(JSON.parse(localStorage.getItem('MOCKDB'))).find(k=>k.includes('/draft-'));return JSON.parse(localStorage.getItem('MOCKDB'))[k]})()"))['sections']['family']['points']))
    await M.click('#vcPasteOpen');await M.fill('#vcP','not json');await M.click('#vcApply');await M.wait_for_timeout(300);ok('bad paste explained','does not look like' in await M.text_content('#vcCard'))
    A2=await ctx.new_page();await A2.route('**/fonts.googleapis.com/**',lambda r:r.abort());await A2.add_init_script(MOCKV);await A2.goto(U+'#checkin');await A2.wait_for_timeout(1500)
    if await A2.is_visible('#up'):await A2.fill('#up',P);await A2.uncheck('#upRem');await A2.click('#upGo');await A2.wait_for_timeout(1500)
    await A2.goto(U+'#guide');await A2.goto(U+'#checkin');await A2.wait_for_timeout(1200)
    ok('without in-app dictation, button does not claim to record',await A2.is_visible('#vcMic') and 'Tap to speak' not in await A2.text_content('#vcMic') and 'no typing needed' not in await A2.text_content('#vcCard'))
    await A2.click('#vcMic');await A2.wait_for_timeout(300)
    ok('tap shows device voice-typing help',await A2.is_visible('.mich') and ('Windows key + H' in await A2.text_content('.mich') or 'Fn' in await A2.text_content('.mich') or 'voice typing' in await A2.text_content('.mich')))
    ok('cursor placed in the box',await A2.evaluate("document.activeElement?.id")=='vcT')
    await A2.evaluate("window.scrollTo(0,0)");await A2.screenshot(path='/tmp/m_mic.png')
    await M.screenshot(path='/tmp/m_voice.png',full_page=False)
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
