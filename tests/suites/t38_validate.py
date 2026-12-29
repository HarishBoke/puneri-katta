# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u2','Amey','finance'),('u5','Amol','member')]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[];ctx=await b.new_context(viewport={'width':390,'height':900})
    async def page(uid,owner):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      m=MOCK if owner else MOCK.replace("canEdit:async()=>true","canEdit:async()=>false").replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'",f"id:async()=>'{uid}'")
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
    F,M=pages['u2'],pages['u5']
    async def err(pg,sel):
      return await pg.evaluate(f"(()=>{{const e=document.querySelector('{sel}');return e&&e.classList.contains('inv')?(e.nextElementSibling?.textContent||''):null}})()")
    reds=lambda pg:pg.eval_on_selector_all('#toasts .t-err','e=>e.map(x=>x.textContent)')
    # profile
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(700)
    await M.fill('#pName','');await M.click('#pSave');await M.wait_for_timeout(200);e=await err(M,'#pName');ok('profile: empty name flagged on the field',bool(e) and 'name' in e.lower())
    ok('profile: red notification too',any('name' in x.lower() for x in await reds(M)))
    await M.fill('#pName','Amol');ok('error clears when typing',await err(M,'#pName') is None)
    await M.fill('#pPh','123');await M.click('#pSave');await M.wait_for_timeout(200);ok('profile: short phone flagged','10 digits' in (await err(M,'#pPh') or ''))
    await M.fill('#pPh','');await M.fill('#pEmail','amol@');await M.click('#pSave');await M.wait_for_timeout(200);ok('profile: bad email flagged','valid email' in (await err(M,'#pEmail') or ''))
    await M.fill('#pEmail','amol@example.com');await M.click('#pSave');await M.wait_for_timeout(600);ok('profile: valid save shows Saved',any('Saved' in x for x in await M.eval_on_selector_all('#toasts .t-ok','e=>e.map(x=>x.textContent)')))
    # group settings
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(700)
    await A.fill('#c-min','11');await A.click('#cSave');await A.wait_for_timeout(200);ok('settings: min score out of range flagged','between 1 and 10' in (await err(A,'#c-min') or ''))
    await A.fill('#c-min','6');await A.fill('#c-name','');await A.click('#cSave');await A.wait_for_timeout(200);ok('settings: group name required',bool(await err(A,'#c-name')))
    await A.fill('#c-name','Puneri Katta');await A.fill('#c-url','http://example.com');await A.click('#cSave');await A.wait_for_timeout(200);ok('firebase build: no claude.ai link rule',not (await err(A,'#c-url')))
    await A.fill('#c-url','');await A.click('#cSave');await A.wait_for_timeout(600)
    # invite duplicate + bad
    await A.fill('#iEm','amol@example.com');await A.click('#iGo');await A.wait_for_timeout(300);ok('invite: existing member flagged','already a member' in (await err(A,'#iEm') or ''))
    # fund
    await F.goto(U+'#guide');await F.goto(U+'#discipline');await F.wait_for_timeout(700)
    await F.click('#lAdd');await F.wait_for_timeout(200);ok('fund: zero amount flagged','above zero' in (await err(F,'#lAmt') or ''))
    await F.fill('#lAmt','500');await F.fill('#lDate','2099-01-01');await F.click('#lAdd');await F.wait_for_timeout(200);ok('fund: future date flagged','future' in (await err(F,'#lDate') or ''))
    await F.fill('#lDate','2026-12-01');await F.click('#lKindSeg [data-k="expense"]');await F.click('#lAdd');await F.wait_for_timeout(200);ok('fund: expense needs a reason','what the expense' in (await err(F,'#lNote') or ''))
    await F.fill('#lNote','Snacks');await F.click('#lAdd');await F.wait_for_timeout(900);ok('fund: valid expense saved','Snacks' in await F.text_content('#fundMain'))
    # confirmation dialog: cancel then confirm
    await F.evaluate('window.__autoYes=false');await F.click('[data-fvoid]');await F.wait_for_timeout(200)
    ok('void asks for confirmation with amount',await F.is_visible('.mdl') and '500' in await F.text_content('.mdl'))
    await F.click('.mdl [data-m="0"]');await F.wait_for_timeout(500);ok('cancel keeps the entry','Snacks' in await F.text_content('#fundMain'))
    await F.click('[data-fvoid]');await F.wait_for_timeout(200);await F.keyboard.press('Escape');await F.wait_for_timeout(300);ok('Escape closes the dialog',not await F.is_visible('.mdl'))
    await F.click('[data-fvoid]');await F.wait_for_timeout(200);await F.click('.mdl [data-m="1"]');await F.wait_for_timeout(900);ok('confirm voids it','Snacks' not in (await F.text_content('#fundMain')).split('Change log')[0])
    await F.evaluate('window.__autoYes=true')
    # venue + event + goal
    await F.click('#dTabs [data-dt="venue"]');await F.wait_for_timeout(300);await F.click('.vrow >> nth=0 >> [data-ved]');await F.click('#vSt [data-vs="Booked"]');await F.click('#vSave');await F.wait_for_timeout(200)
    ok('venue: booked needs a venue name','Add the venue' in (await err(F,'#vVen') or ''))
    await F.goto(U+'#events');await F.wait_for_timeout(600);await F.fill('#eT','Dinner');await F.fill('#eD','2027-02-01');await F.fill('#eS','20:00');await F.fill('#eE','19:00');await F.click('#eSave');await F.wait_for_timeout(200)
    ok('event: end before start flagged','after the start' in (await err(F,'#eE') or ''))
    await F.fill('#eD','2020-01-01');await F.fill('#eE','22:00');await F.click('#eSave');await F.wait_for_timeout(200);ok('event: past date flagged','already passed' in (await err(F,'#eD') or ''))
    await M.goto(U+'#goals');await M.wait_for_timeout(600);await M.fill('#gT','Weight');await M.fill('#gS','80');await M.fill('#gG','80');await M.click('#gAdd');await M.wait_for_timeout(200)
    ok('goal: target equal to start flagged','different' in (await err(M,'#gG') or ''))
    # voice empty + submit with nothing
    await M.goto(U+'#checkin');await M.wait_for_timeout(1200)
    if await M.is_visible('#vcGo'):
      await M.click('#vcGo');await M.wait_for_timeout(200);ok('voice: empty box flagged','month first' in (await err(M,'#vcT') or ''))
    await M.click('[data-st=review]');await M.wait_for_timeout(300);await M.click('#aiBtn');await M.wait_for_timeout(400)
    await M.evaluate('window.__autoYes=false');await M.click('#subBtn');await M.wait_for_timeout(300);ok('submit with no points blocked',not await M.is_visible('.mdl') and any('at least one point' in x for x in await reds(M)))
    await M.evaluate('window.__autoYes=true')
    await M.goto(U+'#guide');await M.goto(U+'#checkin');await M.wait_for_timeout(1000);await M.click('[data-st=business]');await M.wait_for_timeout(300);await M.fill('[data-k=business][data-pf=t]','Revenue up');await M.click('[data-st=review]');await M.click('#aiBtn');await M.wait_for_timeout(400)
    await M.evaluate('window.__autoYes=false');await M.click('#subBtn');await M.wait_for_timeout(300);ok('submit asks for confirmation','sealed until the meeting' in await M.text_content('.mdl'))
    await M.click('.mdl [data-m="1"]');await M.wait_for_timeout(1200);ok('confirmed submit is sealed','sealed' in await M.text_content('#subMsg'))
    # purge cancel
    await A.evaluate('window.__autoYes=false');await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(700);await A.click('[data-purge="u5"]');await A.wait_for_timeout(200)
    ok('remove & delete asks with name and cannot-undo','Amol' in await A.text_content('.mdl') and 'cannot be undone' in await A.text_content('.mdl'))
    await A.click('.mdl [data-m="0"]');await A.wait_for_timeout(600);ok('cancel keeps the member',await A.is_visible('[data-purge="u5"]'))
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
