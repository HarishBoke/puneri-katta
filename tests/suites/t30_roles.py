# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u2','Amey','finance'),('u3','Sneha','scribe'),('u4','Mentor','viewer'),('u5','Amol','member'),('u6','Neha','admin')]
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
    # navigation
    nav=await A.text_content('#tabs');ok('nav: Home, Check-in, Meeting, Group, Settings',all(x in nav for x in ['Home','Check-in','Meeting','Group','Settings']) and 'More' not in nav and 'Exchange' not in nav)
    await A.click('.helpb');await A.wait_for_timeout(300);ok('help button opens How it works',await A.evaluate('location.hash')=='#guide')
    g=await A.text_content('#v-guide');ok('guide: Sheet, not Doc','Google Sheet' in g and 'Google Doc' not in g);ok('guide: who sees what','Who sees what?' in g)
    allp={'u1':A,**pages}
    for uid,pg in allp.items():
      role='superadmin' if uid=='u1' else dict((u,r) for u,_,r in ROLES)[uid]
      await pg.goto(U+'#guide');await pg.goto(U+'#setup');await pg.wait_for_timeout(900)
      grp=await pg.is_visible('#grpCol');m=role in('superadmin','admin')
      ok(f'{role}: group settings {"visible" if m else "hidden"}',grp==m)
      if m:
        ok(f'{role}: two tabs, Group open by default',await pg.is_visible('#sTabs') and 'Group' in await pg.text_content('#sTabs button.on'))
        await pg.click('#sTabs [data-st="me"]');await pg.wait_for_timeout(200);ok(f'{role}: My profile tab hides group settings',not await pg.is_visible('#grpCol'))
      else:
        ok(f'{role}: no tabs, profile only',not await pg.is_visible('#sTabs'))
      ok(f'{role}: sees own profile with visibility labels',await pg.is_visible('#pName') and 'The group' in await pg.text_content('#profCard') and 'Superadmin' in await pg.text_content('#profCard'))
      if not m:
        ok(f'{role}: no role/permission/save controls',await pg.locator('[data-role],[data-perm-f],#cSave,#permSave,[data-approve],[data-revoke]').count()==0 or not await pg.is_visible('#grpCol'))
      ok(f'{role}: no Leave the group',await pg.locator('#lvGo').count()==0)
      await pg.goto(U+'#more');await pg.wait_for_timeout(400)
      ok(f'{role}: journal hidden',not await pg.is_visible('#v-more a[href="#journal"]'))
      await pg.goto(U+'#journal');await pg.wait_for_timeout(500);ok(f'{role}: #journal redirects home',await pg.evaluate('location.hash')=='#home')
    # admin (facilitator) can use group settings
    N=pages['u6'];await N.goto(U+'#guide');await N.goto(U+'#setup');await N.wait_for_timeout(900)
    await N.click('#sTabs [data-st="grp"]');await N.wait_for_timeout(200);ok('admin: has Save settings',await N.is_visible('#cSave'))
    # forged writes by a member must not take effect
    M=pages['u5']
    await M.evaluate("claude.use('db').then(d=>{d.doc('fac/u5/r/u5').set({ok:true,role:'admin',active:true,at:Date.now()+9e6});d.doc('fac/u5/c/cfg').set({cfg:{name:'Hacked TG',lockHours:1},at:Date.now()+9e6});d.doc('fac/u5/r/u3').set({ok:false,active:false,at:Date.now()+9e6})})")
    await M.wait_for_timeout(800)
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(1200);await A.click('#sTabs [data-st="grp"]');await A.wait_for_timeout(200)
    ok('forged: group name unchanged',await A.text_content('#tgName')=='Puneri Katta')
    ok('forged: member did not become admin',await A.input_value('[data-role="u5"]')=='member')
    ok('forged: member could not remove scribe',await A.is_visible('[data-revoke="u3"]'))
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(900)
    ok('forged: member still sees no group settings',not await M.is_visible('#grpCol'))
    # finance: fund form yes; member: no
    F=pages['u2'];await F.goto(U+'#guide');await F.goto(U+'#discipline');await F.wait_for_timeout(900);ok('finance: can add fund entry',await F.is_visible('#lAdd'))
    await M.goto(U+'#discipline');await M.wait_for_timeout(700);ok('member: cannot edit fund',not await M.is_visible('#lAdd'));ok('member: cannot mark attendance',not await M.is_visible('#attSave'))
    # journal toggle by superadmin
    await A.goto(U+'#setup');await A.wait_for_timeout(500);await A.click('#sTabs [data-st="grp"]');await A.wait_for_timeout(200);await A.check('#c-jr');await A.click('#cSave');await A.wait_for_timeout(900)
    await M.goto(U+'#guide');await M.goto(U+'#more');await M.wait_for_timeout(900);ok('journal shows when admin turns it on',await M.is_visible('#v-more a[href="#journal"]'))
    # superadmin remove & delete
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(800)
    await A.click('[data-purge="u4"]');await A.wait_for_timeout(300);await A.wait_for_timeout(2500)
    ok('superadmin: remove & delete data',not json.loads(await A.evaluate("JSON.stringify(window.__SHARED['roster/u4']||{})")).get('ok',True))
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
