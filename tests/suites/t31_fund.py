# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u2','Amey','finance'),('u3','Sneha','scribe'),('u5','Amol','member')]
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
    F,Sc,M=pages['u2'],pages['u3'],pages['u5']
    async def go(pg,tab):
      await pg.goto(U+'#guide');await pg.goto(U+'#discipline');await pg.wait_for_timeout(700);await pg.click(f'#dTabs [data-dt="{tab}"]');await pg.wait_for_timeout(400)
    # ---- FUND
    await go(M,'fund');ok('member sees fund balance',await M.is_visible('.fbig'));ok('member has no fund form',not await M.is_visible('#lAdd'))
    await go(F,'fund');ok('finance sees fund form',await F.is_visible('#lAdd'))
    await F.select_option('#lWho','u5');await F.fill('#lAmt','6000');await F.click('#lAdd');await F.wait_for_timeout(900)
    await F.click('#lKindSeg [data-k="expense"]');await F.fill('#lAmt','1500');await F.fill('#lNote','Snacks Dec');await F.click('#lAdd');await F.wait_for_timeout(900)
    await go(M,'fund');t=await M.text_content('#fundMain');ok('member sees balance 4,500','4,500' in t);ok('member sees no Edit buttons',await M.locator('[data-fed]').count()==0)
    await go(F,'fund');await F.click('tr:has-text("Contribution") [data-fed]');await F.wait_for_timeout(400)
    ok('edit form prefilled',await F.input_value('#lAmt')=='6000');await F.fill('#lAmt','5000');await F.click('#lAdd');await F.wait_for_timeout(900)
    t=await F.text_content('#fundMain');ok('ledger shows edited 5,000','5,000' in t and '(edited)' in t)
    await F.click('tr:has-text("Expense") [data-fvoid]');await F.wait_for_timeout(300);await F.wait_for_timeout(900)
    await go(M,'fund');t=await M.text_content('#fundMain');ok('void removes expense: balance 5,000','5,000' in t.split('Balance')[0])
    await M.click('#fundMain .flog summary');await M.wait_for_timeout(200);lg=await M.text_content('#fundMain .flog')
    ok('log: who added',lg.count('Amey added')==2);ok('log: edit with old → new','Amey changed a contribution' in lg and '6,000 → ₹5,000' in lg.replace('₹6,000','6,000'));ok('log: void recorded','Amey voided an expense' in lg)
    await A.goto(U+'#guide');await go(A,'fund');ok('superadmin can edit fund',await A.locator('[data-fed]').count()>=1)
    await M.evaluate("claude.use('db').then(d=>d.doc('fin/u5/e/fake').set({at:Date.now(),kind:'contribution',amount:99999,uid:'u5',q:'2026-Q4',date:'2026-12-01'}))");await M.wait_for_timeout(600)
    await go(A,'fund');ok('member-forged fund entry ignored','99,999' not in await A.text_content('#fundMain'))
    # ---- ATTENDANCE
    pm=await M.evaluate("addMonth(nextYm(),-1)")
    await go(M,'att');ok('member sees attendance read-only',await M.locator('[data-ac]:disabled').count()>=12 and not await M.is_visible('#attSave'))
    await go(Sc,'att');await Sc.click('#attMode [data-am="late"]');await Sc.click(f'[data-ac="u5"][data-ym="{pm}"]');await Sc.wait_for_timeout(200)
    ok('tick with Late mode marks L',(await Sc.text_content(f'[data-ac="u5"][data-ym="{pm}"]')).strip()=='L')
    await Sc.click('#attMode [data-am="present"]')
    for u in ['u1','u2','u3']:await Sc.click(f'[data-ac="{u}"][data-ym="{pm}"]')
    await Sc.click('#attSave');await Sc.wait_for_timeout(900)
    await go(M,'att');ok('member sees Amol Late',(await M.text_content(f'[data-ac="u5"][data-ym="{pm}"]')).strip()=='L');ok('everyone else present',(await M.text_content(f'[data-ac="u2"][data-ym="{pm}"]')).strip()=='✓')
    await go(M,'disc');ok('discipline table lists members with Excused column','Amol' in await M.text_content('#discT') and 'Excused' in await M.text_content('#discT'))
    await go(F,'att');ok('finance cannot mark attendance',not await F.is_visible('#attSave'))
    # ---- VENUES
    await go(M,'venue');ok('member sees year of venues',await M.locator('.vrow').count()==12);ok('member cannot edit venues',await M.locator('[data-ved]').count()==0)
    await go(F,'venue');await F.click('.vrow >> nth=0 >> [data-ved]');await F.wait_for_timeout(300)
    await F.fill('#vVen','Cafe Goodluck');await F.fill('#vAddr','FC Road');await F.fill('#vCost','4000');await F.click('#vSt [data-vs="Booked"]');await F.click('#vSave');await F.wait_for_timeout(900)
    await go(M,'venue');t=await M.text_content('.vrow >> nth=0');ok('member sees booked venue','Cafe Goodluck' in t and 'Booked by Amey' in t)
    await go(F,'venue');await F.click('.vrow >> nth=0 >> [data-ved]');await F.wait_for_timeout(300);ok('venue edit prefilled',await F.input_value('#vVen')=='Cafe Goodluck')
    await F.click('#vSt [data-vs="Cancelled"]');await F.click('#vSave');await F.wait_for_timeout(900)
    await go(M,'venue');t=await M.text_content('.vrow >> nth=0');ok('cancel recorded with history','Cancelled by Amey' in t and '2 changes' in t)
    await go(Sc,'venue');ok('scribe cannot edit venues',await Sc.locator('[data-ved]').count()==0)
    await M.evaluate("claude.use('db').then(d=>d.doc('att/u5/v/fake').set({at:Date.now()+9e6,ym:'%s',venue:'Hacked venue',status:'Booked'}))"%'2027-01');await M.wait_for_timeout(600)
    await go(A,'venue');ok('member-forged venue ignored','Hacked venue' not in await A.text_content('#venMain'))
    # permissions grid has new venue row
    await A.goto(U+'#setup');await A.wait_for_timeout(700);ok('permissions include venue booking',await A.locator('[data-perm-f="venue_edit"]').count()==4)
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
