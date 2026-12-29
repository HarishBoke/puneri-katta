# Members shared as claude.ai Editors: roles come only from the app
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
    async def page(uid,owner):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      # non-owners are Editors on claude.ai: canEdit true, db level admin, but not owner
      m=MOCK if owner else MOCK.replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'",f"id:async()=>'{uid}'").replace("me:async()=>({name:'Asha'})",f"me:async()=>({{name:'X',email:'{uid}@guest.com'}})")
      await pg.add_init_script(m);return pg
    async def unlock(pg,nm):
      await pg.goto(U+'#setup')
      for _t in range(4):
        try:
          await pg.wait_for_selector('#up',timeout=4000);break
        except Exception:
          await pg.reload();await pg.wait_for_timeout(1500)
      await pg.fill('#up',P);await pg.uncheck('#upRem');await pg.click('#upGo');await pg.wait_for_timeout(1300)
      await pg.wait_for_selector('#pName',timeout=8000);await pg.fill('#pName',nm);await pg.click('#joinBtn');await pg.wait_for_timeout(600)
    A=await page('u1',True);await A.goto(U+'#setup');await A.wait_for_timeout(400)
    await A.fill('#np1',P);await A.fill('#np2',P);await A.click('#npSave');await A.wait_for_timeout(1300)
    await A.fill('#pName','Harish');await A.click('#joinBtn');await A.wait_for_timeout(400);await A.click('[data-approve="u1"]');await A.wait_for_timeout(1200)
    await A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))")
    B=await page('u2',False);await unlock(B,'Darshan')
    ok('editor invitee: join request saved',await A.evaluate("!!JSON.parse(localStorage.getItem('MOCKDB'))['members/u2']"))
    ok('join saves signed-in email automatically',await A.evaluate("(JSON.parse(localStorage.getItem('MOCKDB'))['contacts/u2']||{}).email")=='u2@guest.com')
    ok('profile shows signed-in account',await B.locator('text=Signed in as').count()>0 and 'u2@guest.com' in await B.inner_text('#profCard'))
    ok('editor invitee: no error shown',(await B.inner_text('#pMsg')).strip()=='')
    ok('editor invitee: shown as waiting, not admin',not await B.is_visible('#sTabs') and not await B.is_visible('#grpCol'))
    await B.goto(U+'#home');await B.wait_for_timeout(600);ok('editor invitee: home says waiting for approval','approval' in (await B.inner_text('#v-home')).lower())
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(1200)
    if await A.is_visible('#sTabs'):await A.click('#sTabs [data-st="grp"]');await A.wait_for_timeout(200)
    await A.wait_for_selector('[data-approve="u2"]',timeout=8000);await A.click('[data-approve="u2"]');await A.wait_for_timeout(1500)
    await B.goto(U+'#guide');await B.goto(U+'#setup');await B.wait_for_timeout(1500)
    ok('admin table shows the email',await A.locator('text=u2@guest.com').count()>0)
    ok('approved editor member: no roles grid',not await B.is_visible('#permCard'))
    ok('approved editor member: no group settings',not await B.is_visible('#grpCol') and await B.locator('[data-role],#cSave,#permSave,[data-approve]').count()==0)
    await B.goto(U+'#checkin');await B.wait_for_timeout(800);ok('approved editor member: can open check-in',await B.locator('[data-k=business][data-pf=t]').count()>0)
    # owner makes u2 an admin in the app
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(1200)
    if await A.is_visible('#sTabs'):await A.click('#sTabs [data-st="grp"]');await A.wait_for_timeout(200)
    await A.wait_for_selector('[data-role="u2"]',timeout=8000);await A.select_option('[data-role="u2"]','admin');await A.wait_for_timeout(1500)
    await B.goto(U+'#guide');await B.goto(U+'#setup');await B.wait_for_timeout(1800)
    if await B.is_visible('#sTabs'):await B.click('#sTabs [data-st="grp"]');await B.wait_for_timeout(300)
    ok('app admin: sees group settings',await B.is_visible('#grpCol'))
    ok('app admin: sees roles & permissions',await B.locator('[data-role],#permCard').count()>0)
    ok('app admin: cannot change superadmin',await B.locator('[data-role="u1"]').count()==0 or await B.is_disabled('[data-role="u1"]'))
    for s,n in res:print(s,n)
    print('TOTAL',sum(1 for s,_ in res if s=='PASS'),'/',len(res));print('ERRS',errs[:5]);await b.close()
asyncio.run(main())
