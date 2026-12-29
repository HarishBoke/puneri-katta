import asyncio,re
from playwright.async_api import async_playwright
src=open('t7.py').read()
MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[];ctx=await b.new_context(viewport={'width':390,'height':900})
    async def page(uid,admin):
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+':'+str(e)));await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
      m=MOCK if admin else MOCK.replace("canEdit:async()=>true","canEdit:async()=>false").replace("isOwner:async()=>true","isOwner:async()=>false").replace("id:async()=>'u1'",f"id:async()=>'{uid}'")
      await pg.add_init_script(m);return pg
    A=await page('u1',True);await A.goto(U+'#setup');await A.wait_for_timeout(400)
    await A.fill('#np1',P);await A.fill('#np2',P);await A.click('#npSave');await A.wait_for_timeout(1300)
    await A.fill('#pName','Harish');await A.click('#joinBtn');await A.wait_for_timeout(400);await A.click('[data-approve="u1"]');await A.wait_for_timeout(1200)
    await A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))")
    pages={}
    for uid,nm in [('u2','Amol'),('u3','Sneha'),('u4','Mentor')]:
      pg=await page(uid,False);await pg.goto(U+'#setup');await pg.wait_for_timeout(1500);print(uid,'state',await pg.evaluate("[getComputedStyle(document.querySelector('#lock')).display,getComputedStyle(document.querySelector('#skel')).display,document.querySelector('#lock').textContent.slice(0,40),document.querySelector('#profCard').textContent.slice(0,40),document.querySelector('#gate').textContent.slice(0,50)]"));
      for _t in range(4):
        try:
          await pg.wait_for_selector('#up',timeout=4000);break
        except Exception:
          await pg.reload();await pg.wait_for_timeout(1500)
      await pg.fill('#up',P);await pg.uncheck('#upRem');await pg.click('#upGo');await pg.wait_for_timeout(1300)
      await pg.wait_for_selector('#pName',timeout=8000);await pg.fill('#pName',nm);await pg.click('#joinBtn');await pg.wait_for_timeout(500);pages[uid]=pg
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(900)
    for uid in ['u2','u3','u4']:await A.click(f'[data-approve="{uid}"]');await A.wait_for_timeout(400)
    await A.wait_for_timeout(600)
    print('members',await A.evaluate("Object.keys(window.__SHARED).filter(k=>k.startsWith('members/')||k.startsWith('roster/')).join(',')"));print('table',(await A.text_content('#cfgForm'))[-300:])
    for uid,role in [('u2','finance'),('u3','scribe'),('u4','viewer')]:await A.wait_for_selector(f'[data-role="{uid}"]',timeout=8000);await A.select_option(f'[data-role="{uid}"]',role);await A.wait_for_timeout(400)
    ok('admin flag on self','"admin":true' in await A.evaluate("JSON.stringify(window.__SHARED['roster/u1'])"))
    B,C,D=pages['u2'],pages['u3'],pages['u4']
    # finance
    await B.goto(U+'#guide');await B.goto(U+'#discipline');await B.wait_for_timeout(900)
    ok('finance sees ledger form',await B.is_visible('#lAdd'));await B.click('#dTabs [data-dt="att"]');await B.wait_for_timeout(300);ok('finance no attendance form',not await B.is_visible('#attSave'));await B.click('#dTabs [data-dt="fund"]');await B.wait_for_timeout(300)
    await B.select_option('#lWho','u3');await B.fill('#lAmt','6000');await B.click('#lAdd');await B.wait_for_timeout(700)
    await A.goto(U+'#guide');await A.goto(U+'#discipline');await A.wait_for_timeout(900);ok('admin sees finance entry','6,000' in await A.text_content('#fundMain'))
    # scribe
    await C.goto(U+'#guide');await C.goto(U+'#discipline');await C.wait_for_timeout(900)
    await C.click('#dTabs [data-dt="att"]');await C.wait_for_timeout(300);ok('scribe sees attendance',await C.is_visible('#attSave'));await C.click('#dTabs [data-dt="fund"]');await C.wait_for_timeout(300);ok('scribe no ledger form',not await C.is_visible('#lAdd'));await C.click('#dTabs [data-dt="att"]');await C.wait_for_timeout(300);
    ok('scribe cannot change meeting date',not await C.is_visible('#attDate'))
    pm=await C.evaluate("addMonth(nextYm(),-1)");await C.click('#attMode [data-am="late"]');await C.click(f'[data-ac="u2"][data-ym="{pm}"]');await C.click('#attSave');await C.wait_for_timeout(700)
    await C.goto(U+'#meeting');await C.wait_for_timeout(700);await C.select_option('#mtYm','2026-12');await C.wait_for_timeout(300)
    ok('scribe can add notes',await C.is_visible('#nOpen'))
    await C.click('#nOpen');await C.fill('#nRaw','Amol to share hiring plan by Jan 5.');await C.click('#nExtract');await C.wait_for_timeout(600)
    ok('scribe extract shown',await C.is_visible('#nSave'))
    if await C.is_visible('#nSave'):await C.click('#nSave');await C.wait_for_timeout(800)
    await A.goto(U+'#meeting');await A.wait_for_timeout(700);await A.select_option('#mtYm','2026-12');await A.wait_for_timeout(400)
    ok('admin sees scribe notes','Notes from the Plaud summary' in await A.text_content('#notesCard') or 'From the Plaud summary' in await A.text_content('#notesCard'))
    # viewer
    await D.goto(U+'#guide');await D.goto(U+'#checkin');await D.wait_for_timeout(800);ok('viewer cannot check in','Viewer' in await D.text_content('#ciForm'))
    await D.goto(U+'#exchange');await D.wait_for_timeout(600);ok('viewer cannot post',not await D.is_visible('#xPost'))
    await D.goto(U+'#discipline');await D.wait_for_timeout(600);ok('viewer no forms',not await D.is_visible('#lAdd') and not await D.is_visible('#attSave'))
    await D.goto(U+'#meeting');await D.wait_for_timeout(500);ok('viewer no add notes',not await D.is_visible('#nOpen'))
    # forged entry by viewer ignored
    await D.evaluate("window.__SHARED['fin/u4/e/x']={at:1,sec:null,kind:'contribution',amount:99999};localStorage.setItem('MOCKDB',JSON.stringify(window.__SHARED))")
    await A.goto(U+'#guide');await A.goto(U+'#discipline');await A.wait_for_timeout(1000);ok('forged entry ignored','99,999' not in await A.text_content('#fundMain'))
    # who's in excludes viewer
    await A.goto(U+'#home');await A.wait_for_timeout(700);ok('viewer not counted','Mentor' not in await A.text_content('#hWho'))
    # permissions grid
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(800)
    ok('grid visible to admin',await A.locator('[data-perm-f]').count()==56)
    await A.uncheck('[data-perm-f=board_view][data-perm-r=viewer]');await A.uncheck('[data-perm-f=fund_view][data-perm-r=viewer]');await A.check('[data-perm-f=fund_edit][data-perm-r=scribe]')
    await A.click('#permSave');await A.wait_for_timeout(800);ok('perms saved','Saved' in await A.text_content('#permMsg'))
    await D.goto(U+'#guide');await D.goto(U+'#meeting');await D.wait_for_timeout(800);ok('viewer board hidden after change','not part of your role' in await D.text_content('#mtCards'))
    await D.goto(U+'#discipline');await D.wait_for_timeout(700);ok('viewer ledger hidden','not part of your role' in await D.text_content('#fundMain'));ok('viewer balance hidden',not await D.is_visible('.fbig'))
    await C.goto(U+'#guide');await C.goto(U+'#discipline');await C.wait_for_timeout(800);await C.click('#dTabs [data-dt="fund"]');await C.wait_for_timeout(300);ok('scribe now can record fund',await C.is_visible('#lAdd'))
    await B.goto(U+'#guide');await B.goto(U+'#setup');await B.wait_for_timeout(700);ok('member does not see roles grid',not await B.is_visible('#permCard'))
    await B.screenshot(path='perm_ro.png',full_page=True);await A.screenshot(path='perm_admin.png',full_page=True)
    for r in res:print(*r)
    print('ERRS',errs);await b.close()
asyncio.run(main())
