import asyncio,re
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[];ctx=await b.new_context(viewport={'width':390,'height':900})
    async def page(uid,edit,owner):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));pg.on('console',lambda m:print(uid,'console',m.text[:200]) if 'DBG' in m.text else None);await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      m=MOCK.replace("id:async()=>'u1'",f"id:async()=>'{uid}'").replace("canEdit:async()=>true",f"canEdit:async()=>{str(edit).lower()}").replace("isOwner:async()=>true",f"isOwner:async()=>{str(owner).lower()}")
      await pg.add_init_script(m);return pg
    async def unlock(pg):
      for attempt in range(4):
        await pg.wait_for_timeout(600)
        if await pg.is_visible('#pName') or await pg.is_visible('#profCard h3'):
          if not await pg.is_visible('#up'): return
        if await pg.is_visible('#up'):
          await pg.fill('#up',P);await pg.uncheck('#upRem');await pg.click('#upGo');await pg.wait_for_timeout(1500)
          if not await pg.is_visible('#up'): return
        await pg.reload();await pg.wait_for_timeout(800)
      print('unlock gave up')
    A=await page('u1',True,True);await A.goto(U+'#setup');await A.wait_for_timeout(400)
    await A.fill('#np1',P);await A.fill('#np2',P);await A.click('#npSave');await A.wait_for_timeout(1300)
    await A.fill('#pName','Harish');await A.click('#joinBtn');await A.wait_for_timeout(400);await A.click('[data-approve="u1"]');await A.wait_for_timeout(1200)
    await A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))")
    B=await page('u2',False,False);await B.goto(U+'#setup');await B.wait_for_timeout(800);await B.fill('#up',P);await B.uncheck('#upRem');await B.click('#upGo');await B.wait_for_timeout(1500)
    C=await page('u3',False,False);await C.goto(U+'#setup');await C.wait_for_timeout(800);await C.fill('#up',P);await C.uncheck('#upRem');await C.click('#upGo');await C.wait_for_timeout(1500)
    await B.fill('#pName','Amol');await B.click('#joinBtn');await B.wait_for_timeout(500)
    await C.fill('#pName','Sneha');await C.click('#joinBtn');await C.wait_for_timeout(500)
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(900);await A.click('[data-approve="u2"]');await A.wait_for_timeout(600)
    ok('owner labelled Superadmin','Superadmin' in await A.text_content('#cfgForm'))
    await A.select_option('[data-role="u2"]','admin');await A.wait_for_timeout(800)
    # B picks up role, publishes key; A wraps
    await B.goto(U+'#guide');await B.goto(U+'#setup');await B.wait_for_timeout(1500)
    ok('B profile says Admin','Admin' in await B.text_content('#profCard'))
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(2500)
    fk=await A.evaluate("JSON.stringify(window.__SHARED['meetings/2027-01'])");ok('month lock wrapped for facilitator','"fk"' in fk and 'u2' in fk)
    await B.goto(U+'#guide');await B.goto(U+'#meeting');await B.wait_for_timeout(2500)
    ok('facilitator can open check-ins',await B.is_visible('#relNow'))
    # facilitator approves C, cannot appoint facilitator
    await B.goto(U+'#setup');await B.wait_for_timeout(800);await B.click('[data-approve="u3"]');await B.wait_for_timeout(700)
    ok('facilitator approved member (delegated)','"ok":true' in await B.evaluate("JSON.stringify(window.__SHARED['fac/u2/r/u3'])"))
    ok('facilitator not superadmin','"admin":true' not in await B.evaluate("JSON.stringify(window.__SHARED['roster/u2'])"))
    ok('admin cannot grant admin',await B.locator('[data-role="u3"] option[value=admin]').is_disabled() and await B.locator('[data-role="u3"] option[value=facilitator]').count()==0)
    ok('cannot change own role',await B.locator('[data-role="u2"]').is_disabled())
    await C.goto(U+'#guide');await C.goto(U+'#checkin');await C.wait_for_timeout(1500)
    await C.fill('[data-k=business][data-pf=t]','Sales up');await C.click('[data-st=review]');await C.click('#aiBtn');await C.wait_for_timeout(400);await C.click('#subBtn');await C.wait_for_timeout(900)
    await B.goto(U+'#guide');await B.goto(U+'#meeting');await B.wait_for_timeout(1500);await B.click('#relNow');await B.wait_for_timeout(300);await B.wait_for_timeout(1500)
    ok('facilitator released & sees check-in','Sales up' in await B.text_content('#mtCards'))
    await B.goto(U+'#setup');await B.wait_for_timeout(700);await B.select_option('[data-role="u3"]','scribe');await B.wait_for_timeout(700)
    ok('facilitator set role via delegation','scribe' in await A.evaluate("JSON.stringify(window.__SHARED['fac/u2/r/u3'])"))
    await B.fill('#c-name','Puneri Katta TG');await B.click('#cSave');await B.wait_for_timeout(800)
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(900);ok('owner sees facilitator settings change','Puneri Katta TG' in await A.text_content('#tgName'))
    await C.goto(U+'#guide');await C.goto(U+'#discipline');await C.wait_for_timeout(900);await C.click('#dTabs [data-dt="att"]');await C.wait_for_timeout(300);ok('member promoted to scribe by facilitator sees attendance',await C.is_visible('#attSave'))
    ok('facilitator has no platform edit','"admin":true' not in await A.evaluate("JSON.stringify(window.__SHARED['roster/u2'])"))
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(700)
    ok('superadmin row has no remove/deactivate',await A.locator('[data-revoke="u1"],[data-tog="u1"]').count()==0)
    ok('superadmin shown permanent','permanent' in await A.text_content('#cfgForm'))
    for r in res:print(*r)
    print('ERRS',errs);await b.close()
asyncio.run(main())
