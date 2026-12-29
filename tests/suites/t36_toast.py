# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u2','Amey','finance'),('u5','Amol','member'),('u6','Neha','admin')]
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
    F,M,N=pages['u2'],pages['u5'],pages['u6']
    toasts=lambda pg:pg.eval_on_selector_all('#toasts .toast','e=>e.map(x=>x.className+"|"+x.textContent)')
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(700);await M.fill('#pPh','+91 99999 00000');await M.click('#pSave');await M.wait_for_timeout(500)
    t=await toasts(M);print('T1',t);ok('profile save shows Saved toast',any('t-ok' in x and 'Saved' in x for x in t))
    await F.goto(U+'#guide');await F.goto(U+'#discipline');await F.wait_for_timeout(700);await F.click('#lAdd');await F.wait_for_timeout(400)
    t=await toasts(F);ok('validation error shows red toast',any('t-err' in x and 'amount' in x.lower() for x in t))
    await F.fill('#lAmt','1000');await F.click('#lAdd');await F.wait_for_timeout(800);t=await toasts(F);ok('fund add shows Saved toast',any('t-ok' in x and 'Saved' in x for x in t))
    await F.goto(U+'#events');await F.wait_for_timeout(600);await F.fill('#eT','Dinner');await F.fill('#eD','2027-02-01');await F.click('#eSave');await F.wait_for_timeout(800);t=await toasts(F);ok('event add toast',any('Event added' in x for x in t))
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(800)
    await A.select_option('[data-role="u5"]','scribe');await A.wait_for_timeout(700);t=await toasts(A);ok('role change toast',any('Amol is now Scribe' in x for x in t))
    # invites
    ok('invite form for superadmin',await A.is_visible('#iGo'))
    await A.fill('#iNm','Ravi Joshi');await A.fill('#iEm','bad-email');await A.click('#iGo');await A.wait_for_timeout(300);t=await toasts(A);ok('bad invite email rejected',any('t-err' in x and 'valid email' in x for x in t))
    await A.fill('#iEm','ravi@example.com');await A.click('#iGo');await A.wait_for_timeout(600)
    ok('invite explains same link + same account',await A.locator('#iOut textarea').count()==1 and 'never changes' in await A.input_value('#iOut textarea') and 'same email on your phone AND your laptop' in await A.input_value('#iOut textarea'))
    ok('send now prepares invite text + copy',await A.locator('#iOut a[href^="mailto:ravi%40example.com"]').count()==1 and await A.locator('#iOut textarea').count()==1 and 'ravi@example.com' in (await A.locator('#iMsg').inner_text()))
    ok('firebase build: no Claude email queue buttons',await A.locator('#iQ2,#iQ').count()==0)
    
    await A.evaluate("claude.use('db').then(d=>{})")
    await N.goto(U+'#guide');await N.goto(U+'#setup');await N.wait_for_timeout(800);ok('admin sees invite form',await N.is_visible('#iGo'))
    await N.fill('#iNm','Kiran');await N.fill('#iEm','kiran@example.com');await N.click('#iGo');await N.wait_for_timeout(600)
    ok('admin gets mail app invite, no Claude queue button',await N.locator('#iOut a[href^="mailto:"]').count()==1 and await N.locator('#iQ').count()==0)
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(600);ok('member has no invite form',await M.locator('#iGo').count()==0 or not await M.is_visible('#iGo'))
    await M.goto(U+'#people');await M.wait_for_timeout(600);ok('tab renamed to About Puneri Katta','About Puneri Katta' in await M.text_content('#v-people h2') and 'About Puneri Katta' in await M.text_content('#v-people .gsub'))
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
