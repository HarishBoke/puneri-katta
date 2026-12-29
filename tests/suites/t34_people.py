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
    pm=await A.evaluate("addMonth(nextYm(),-1)");q=await A.evaluate(f"quarter('{pm}-01')")
    # approve bug + avatars in members table
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(800)
    ok('superadmin row has no Approve button',await A.locator('[data-approve="u1"]').count()==0)
    ok('members table shows avatars',await A.locator('#cfgForm .av').count()>=4)
    # photo upload + contact fields
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(800)
    await M.set_input_files('#pPhoto','__ASSETS__/face.png');await M.wait_for_timeout(1500)
    ok('photo saved',await M.locator('#profCard img.av').count()==1)
    await M.fill('#pCo','Founder, ExampleCo');await M.fill('#pPh','+91 98765 43210');await M.fill('#pGe','amol@example.com');await M.click('#pSave');await M.wait_for_timeout(900)
    d=await M.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('MOCKDB'))['members/u5'])");ok('photo and contacts stored encrypted','98765' not in d and 'ExampleCo' not in d and 'sec' in d)
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(800);ok('photo shows in who-is-in chips',await A.locator('#hWho img.av').count()==1)
    ok('header shows own avatar',await A.locator('#who .av').count()==1)
    # directory + about
    await A.goto(U+'#setup');await A.wait_for_timeout(500);await A.fill('#c-about','Founders from Pune who meet monthly.');await A.fill('#c-fd','2023');await A.fill('#c-fm','500');await A.fill('#c-fl','200');await A.fill('#c-fx','1000');await A.fill('#c-flc','300');await A.click('#cSave');await A.wait_for_timeout(900)
    await Sc.goto(U+'#guide');await Sc.goto(U+'#people');await Sc.wait_for_timeout(900);t=await Sc.text_content('#pplMain')
    ok('about the group shown','Founders from Pune' in t and '2023' in t);ok('member card has phone, email, company','+91 98765 43210' in t and 'amol@example.com' in t and 'Founder, ExampleCo' in t)
    ok('members list has roles','Superadmin' in t and 'Finance manager' in t);ok('member photo in directory',await Sc.locator('#pplMain img.av').count()==1)
    ok('unshared contact marked','Contact not shared yet' in t)
    # subnav
    ok('group sub-navigation visible',await Sc.is_visible('#v-people .gsub'));await Sc.click('#v-people .gsub a[href="#goals"]');await Sc.wait_for_timeout(500)
    ok('subnav goes to goals and marks it',await Sc.evaluate('location.hash')=='#goals' and await Sc.locator('#v-goals .gsub a.on').text_content()=='Goals')
    await Sc.click('#v-goals .gsub a[href="#discipline"]');await Sc.wait_for_timeout(500);ok('subnav goes to fund',await Sc.evaluate('location.hash')=='#discipline')
    await Sc.click('#v-discipline .gsub a[href="#exchange"]');await Sc.wait_for_timeout(500);ok('subnav goes to exchange',await Sc.evaluate('location.hash')=='#exchange')
    # attendance grid + dues
    await Sc.goto(U+'#discipline');await Sc.wait_for_timeout(600);await Sc.click('#dTabs [data-dt="att"]');await Sc.wait_for_timeout(300)
    ok('grid has 6 meeting columns',await Sc.locator('.atg thead th').count()==7)
    await Sc.click(f'[data-ac="u1"][data-ym="{pm}"]');await Sc.click(f'[data-ac="u2"][data-ym="{pm}"]');await Sc.click('#attMode [data-am="late"]');await Sc.click(f'[data-ac="u5"][data-ym="{pm}"]')
    await Sc.click('#attMode [data-am="absent"]');await Sc.click(f'[data-ac="u3"][data-ym="{pm}"]');await Sc.click('#attSave');await Sc.wait_for_timeout(900)
    ok('present count row','3' in await Sc.text_content('.atg tr.tot'))
    await F.goto(U+'#guide');await F.goto(U+'#discipline');await F.wait_for_timeout(700);await F.select_option('#lWho','u5');await F.fill('#lAmt','6700');await F.fill('#lDate',f'{pm}-15');await F.click('#lAdd');await F.wait_for_timeout(900)
    await M.evaluate(f"claude.use('db').then(d=>d.doc('checkins/u5/m/{pm}').set({{ym:'{pm}',submittedAt:Date.now(),updatedAt:Date.now(),late:true}}))");await M.wait_for_timeout(600)
    ok('period is 6 months',q.endswith('-H2') or q.endswith('-H1'))
    await M.goto(U+'#guide');await M.goto(U+'#discipline');await M.wait_for_timeout(800);await M.select_option('#dueQ',q);await M.wait_for_timeout(300);t=await M.text_content('#fundMain')
    rows=await M.eval_on_selector_all('.duel .dr','e=>e.map(r=>r.innerText.replace(/\\s+/g," "))');print('DUES',rows)
    am=[r for r in rows if 'Amol' in r][0];sn=[r for r in rows if 'Sneha' in r][0];hr=[r for r in rows if 'Harish' in r][0]
    ok('late check-in fine added: fines 500, owes 300','fines ₹500' in am and '₹300 due' in am);ok('period label shown',('Jul–Dec 2026' in t) or ('Jan–Jun' in t))
    ok('missed member owes contribution + missed fine','₹1,000' in sn and '₹7,000' in sn)
    ok('present member owes contribution + fee','₹6,500' in hr)
    ok('own dues notice shows amount','₹300' in t)
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
