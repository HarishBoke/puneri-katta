# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u5','Amol','member'),('u4','Mentor','viewer')]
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
    M,V=pages['u5'],pages['u4']
    async def outsider(uid,writable=True):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      m=MOCK.replace("canEdit:async()=>true","canEdit:async()=>false").replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'",f"id:async()=>'{uid}'")
      if not writable:m=m.replace("can:async()=>true","can:async()=>false").replace("window.__denied=[];","window.__denied=[];window.__lvl='view';")
      await pg.add_init_script(m);await pg.goto(U+'#home')
      for _t in range(4):
        try:
          await pg.wait_for_selector('#up',timeout=4000);break
        except Exception:
          await pg.reload();await pg.wait_for_timeout(1500)
      await pg.fill('#up',P);await pg.uncheck('#upRem');await pg.click('#upGo');await pg.wait_for_timeout(1500);return pg
    # BUG-02/03/04: unapproved passphrase holder on Home
    X=await outsider('u7');await X.goto(U+'#guide');await X.goto(U+'#home');await X.wait_for_timeout(1200);t=await X.text_content('#v-home')
    ok('unapproved: Home shows Join card',('Join Puneri Katta' in t))
    ok('unapproved: no member names on Home','Amol' not in t and 'Harish' not in t and 'Mentor' not in t)
    ok('unapproved: no group counts or tiles',await X.locator('#hTiles .tile').count()==0 and 'checked in' not in t and 'open need' not in t)
    ok('unapproved: no Paid dues, no fund card','Paid' not in t and 'dues' not in t.lower())
    ok('unapproved: no goals card with Add link',await X.locator('#hGoals a').count()==0)
    # pending after join
    await X.goto(U+'#setup');await X.wait_for_timeout(700);await X.fill('#pName','Darshan');await X.fill('#pEmail','darshan@example.com');await X.click('#joinBtn');await X.wait_for_timeout(900)
    ok('join request sends and confirms',any('Request sent' in x for x in await X.eval_on_selector_all('#toasts .toast','e=>e.map(x=>x.textContent)')))
    await X.goto(U+'#guide');await X.goto(U+'#home');await X.wait_for_timeout(900);t=await X.text_content('#v-home')
    ok('pending: says Waiting for approval (not viewer)','Waiting for approval' in t and 'You are a viewer' not in t)
    ok('pending: still no member names or counts','Amol' not in t and await X.locator('#hTiles .tile').count()==0)
    # BUG-01: view-only share
    Y=await outsider('u8',writable=False);await Y.goto(U+'#guide');await Y.goto(U+'#home');await Y.wait_for_timeout(1000)
    ok('view-only: Home explains view-only access','view-only' in await Y.text_content('#hNext'))
    await Y.goto(U+'#setup');await Y.wait_for_timeout(800);t=await Y.text_content('#profCard')
    ok('view-only: join form explains and button disabled','view-only' in t and await Y.is_disabled('#joinBtn'))
    await Y.evaluate("document.querySelector('#joinBtn').disabled=false");await Y.fill('#pName','Ravi');await Y.click('#joinBtn');await Y.wait_for_timeout(700)
    ok('view-only: failed request explains, never says reload','view-only' in await Y.text_content('#pMsg') and 'Reload' not in await Y.text_content('#pMsg'))
    # viewer dues tile
    await V.goto(U+'#guide');await V.goto(U+'#home');await V.wait_for_timeout(900);t=await V.text_content('#hTiles')
    ok('viewer: dues tile does not claim Paid','Paid' not in t)
    # approved member still sees everything
    await M.goto(U+'#guide');await M.goto(U+'#home');await M.wait_for_timeout(900);ok('approved member sees tiles and names',await M.locator('#hTiles .tile').count()==4 and 'Harish' in await M.text_content('#hWho'))
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
