import asyncio,re
from playwright.async_api import async_playwright
src=open('t.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',src,re.S).group(1)
MOCK=MOCK.replace("const store={},subs=[];","const store=JSON.parse(localStorage.getItem('MOCKDB')||'{}'),subs=[];const persist=(p)=>{const cur=JSON.parse(localStorage.getItem('MOCKDB')||'{}');if(p in store)cur[p]=store[p];else delete cur[p];localStorage.setItem('MOCKDB',JSON.stringify(cur))};addEventListener('storage',e=>{if(e.key!=='MOCKDB')return;const n=JSON.parse(e.newValue||'{}');for(const k of Object.keys(store))delete store[k];Object.assign(store,n);notify()});")
MOCK=MOCK.replace("store[p]=JSON.parse(JSON.stringify(d));setTimeout(notify)","store[p]=JSON.parse(JSON.stringify(d));persist(p);setTimeout(notify)").replace("delete store[p];setTimeout(notify)","delete store[p];persist(p);setTimeout(notify)")
MOCK=MOCK.replace("window.__store=store;","window.__store=store;window.__SHARED=store;")
res=[]
def ok(name,cond): res.append(('PASS' if cond else 'FAIL',name))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    ctx=await b.new_context(viewport={'width':390,'height':900});await ctx.grant_permissions(['clipboard-read','clipboard-write'])
    A=await ctx.new_page();A.on('pageerror',lambda e:errs.append('A:'+str(e)))
    await A.route('**/fonts.googleapis.com/**',lambda r:r.abort());await A.add_init_script(MOCK)
    U='file://__KIT__/index.html'
    await A.goto(U+'#guide');await A.wait_for_timeout(500)
    ok('guide opens before passphrase',await A.is_visible('#v-guide') and await A.is_visible('text=Four locks on your check-in'))
    ok('logo shown',await A.is_visible('.brand img'))
    await A.goto(U+'#setup');await A.wait_for_timeout(400)
    await A.fill('#np1','short');await A.fill('#np2','short');await A.click('#npSave');ok('short passphrase rejected','10' in await A.text_content('#npMsg'))
    await A.fill('#np1','test-katta-passphrase-01');await A.fill('#np2','test-katta-passphrase-01');await A.click('#npSave');await A.wait_for_timeout(1500)
    await A.fill('#pName','Coordinator');await A.fill('#pEmail','coord@x.com');await A.click('#joinBtn');await A.wait_for_timeout(400)
    await A.click('[data-approve="u1"]');await A.wait_for_timeout(1500)
    store=lambda pg:pg.evaluate("JSON.stringify(window.__SHARED)")
    raw=await store(A);ok('member name stored encrypted','Coordinator' not in raw)
    ok('month locks created',raw.count('"pub"')>=12)
    ok('email in contacts','coord@x.com' in raw)
    # config save
    await A.fill('#c-name','Puneri Katta');await A.check('#c-jr');await A.click('#cSave');await A.wait_for_timeout(400);ok('group name saved','Puneri Katta' in await A.text_content('#tgName'))
    # journal
    await A.goto(U+'#journal');await A.wait_for_timeout(400)
    await A.fill('#jText','Lost distributor, 38L at risk');await A.click('[data-fp="journal"][data-core="Fearful"]');await A.click('[data-fp="journal"][data-sec="Anxious"]');await A.click('[data-fp="journal"][data-add="Fearful/Anxious/Worried"]')
    await A.click('#jSave');await A.wait_for_timeout(500);ok('journal saved with feeling','Worried' in await A.text_content('#jList'))
    # goals
    await A.goto(U+'#goals');await A.wait_for_timeout(400)
    await A.fill('#gT','Reduce weight');await A.fill('#gS','98');await A.fill('#gG','78');await A.fill('#gU','kg');await A.click('#gAdd');await A.wait_for_timeout(600)
    ok('goal added','Reduce weight' in await A.text_content('#myGoals'))
    # checkin
    await A.goto(U+'#checkin');await A.wait_for_timeout(700)
    await A.click('#jList [data-pull]') if False else None
    await A.fill('[data-k=business][data-pf=t]','Revenue 2.4Cr, up 12%');await A.click('[data-addpt=business]');await A.fill('[data-k=business][data-pi="1"][data-pf=t]','Distributor exit');await A.select_option('[data-k=business][data-pi="1"][data-pf=i]','-1')
    await A.click('[data-st=family]');await A.uncheck('[data-k=family][data-f=share]')
    await A.fill('[data-k=family][data-pf=t]','Private family matter')
    await A.click('[data-st=issue]');await A.fill('#i-title','Co-founder exit');await A.select_option('#i-sev','5');await A.fill('#i-ask','Valuation advice')
    await A.click('[data-st=goals]');gin=A.locator('input[data-g]');ok('goal appears in check-in',await gin.count()==1)
    if await gin.count():await gin.first.fill('95')
    await A.click('[data-st=review]');ok('submit blocked before review',await A.is_disabled('#subBtn'))
    await A.click('#aiBtn');await A.wait_for_timeout(400);ok('AI score shown','7' in await A.text_content('#aiCard'))
    await A.click('#subBtn');await A.wait_for_timeout(1000);ok('submitted & sealed','sealed' in await A.text_content('#subMsg'))
    sh=await A.evaluate("JSON.stringify(Object.fromEntries(Object.entries(window.__SHARED).filter(([k])=>!k.startsWith('data/users/'))))");pv=await A.evaluate("Object.keys(window.__SHARED).filter(k=>k.startsWith('data/users/')).join(',')");ok('group data unreadable (no plaintext outside private vault)','Revenue' not in sh and 'Private family' not in sh);print('private-vault docs:',pv[:200])
    # member B
    await A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))");B=await ctx.new_page();B.on('pageerror',lambda e:errs.append('B:'+str(e)));await B.route('**/fonts.googleapis.com/**',lambda r:r.abort())
    await B.add_init_script(MOCK.replace("canEdit:async()=>true","canEdit:async()=>false").replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'","id:async()=>'u2'"))
    await B.goto(U+'#meeting');await B.wait_for_timeout(600);ok('B sees lock first',await B.is_visible('#up'))
    await B.fill('#up','wrong-pass-123456');await B.click('#upGo');await B.wait_for_timeout(1200);ok('wrong pass rejected','not right' in await B.text_content('#upMsg'))
    await B.fill('#up','test-katta-passphrase-01');await B.click('#upGo');await B.wait_for_timeout(1500)
    ok('unapproved B gated','invite-only' in (await B.text_content('#gate')) or 'waiting' in (await B.text_content('#gate')).lower())
    await B.goto(U+'#setup');await B.wait_for_timeout(500);await B.fill('#pName','Harish');await B.fill('#pEmail','h@x.com');await B.click('#joinBtn');await B.wait_for_timeout(500)
    await A.goto(U+'#setup');await A.wait_for_timeout(800);await A.click('[data-approve="u2"]');await A.wait_for_timeout(600)
    await B.goto(U+'#meeting');await B.wait_for_timeout(900)
    t=await B.text_content('#mtCards');ok('B sees sealed count only','sealed until the meeting' in t and 'Revenue' not in t)
    # exchange
    await B.goto(U+'#exchange');await B.wait_for_timeout(500);await B.fill('#xTitle','Need GST consultant Pune');await B.click('#xPost');await B.wait_for_timeout(700)
    await A.goto(U+'#exchange');await A.wait_for_timeout(800);ok('A sees B need','GST' in await A.text_content('#xList'))
    await A.fill('[data-rin]','I know one');await A.click('[data-rsend]');await A.wait_for_timeout(700)
    await B.goto(U+'#exchange');await B.wait_for_timeout(800);ok('B sees reply','I know one' in await B.text_content('#xList'))
    await B.select_option('[data-byfor]','u1');await B.click('[data-done]');await B.wait_for_timeout(700);ok('need solved by A','Solved' in await B.text_content('#xList'))
    # ledger + attendance
    await A.goto(U+'#discipline');await A.wait_for_timeout(700)
    await A.select_option('#lWho','u2');await A.fill('#lAmt','6000');await A.click('#lAdd');await A.wait_for_timeout(500)
    await A.click('#lKindSeg [data-k="expense"]');await A.fill('#lAmt','1850');await A.fill('#lNote','Cafe');await A.click('#lAdd');await A.wait_for_timeout(600)
    ok('fund balance 4150','4,150' in await A.text_content('#fundMain'))
    await B.goto(U+'#discipline');await B.wait_for_timeout(800);ok('B paid in full','all paid' in await B.text_content('#fundMain'))
    # release
    await A.goto(U+'#meeting');await A.wait_for_timeout(800);await A.click('#relNow');await A.wait_for_timeout(300);await A.wait_for_timeout(1500)
    await B.goto(U+'#guide');await B.goto(U+'#meeting');await B.wait_for_timeout(1500)
    t=await B.text_content('#mtCards');ok('after release B sees check-in','Revenue 2.4Cr' in t);ok('private section hidden','Private family' not in t and 'kept private' in t)
    ok('agenda built','Critical' in await B.text_content('#agenda'))
    await B.click('#briefBtn');await B.wait_for_timeout(500);ok('brief written','Brief text' in await B.text_content('#brief'))
    # analytics
    await A.goto(U+'#goals');await A.wait_for_timeout(700);ok('goal progress 15%','15%' in await A.text_content('#myGoals'))
    await A.goto(U+'#setup');await A.wait_for_timeout(500);await A.click('#sTabs [data-st="me"]');await A.wait_for_timeout(200);await A.click('#pAll');await A.wait_for_timeout(400)
    clip=await A.evaluate("navigator.clipboard.readText()");ok('full record copy includes private','Private family' in clip)
    await A.goto(U+'#home');await A.wait_for_timeout(700);ok('home next step','checked in' in (await A.text_content('#hNext')).lower());ok('home tiles',await A.locator('.tile').count()==4)
    await A.screenshot(path='home.png',full_page=True)
    for wd in (320,360):
      await A.set_viewport_size({'width':wd,'height':900});await A.wait_for_timeout(300);await A.screenshot(path=f'home{wd}.png',full_page=True)
    await A.set_viewport_size({'width':390,'height':900});await A.goto(U+'#checkin');await A.wait_for_timeout(600);await A.click('[data-st=business]');await A.screenshot(path='ci2.png')
    await A.goto(U+'#more');await A.wait_for_timeout(300);await A.screenshot(path='more.png')
    for r in res:print(*r)
    print('ERRS',errs);await b.close()
asyncio.run(main())
