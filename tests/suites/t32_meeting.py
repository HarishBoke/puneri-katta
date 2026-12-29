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
    async def mt(pg,ym=None):
      await pg.goto(U+'#guide');await pg.goto(U+'#meeting');await pg.wait_for_timeout(900)
      if ym:await pg.select_option('#mtYm',ym);await pg.wait_for_timeout(400)
    ym=await A.evaluate('nextYm()');nx=await A.evaluate('addMonth(nextYm(),1)') if False else None
    await mt(M);heads=await M.eval_on_selector_all('#v-meeting .mh','e=>e.map(x=>x.textContent)')
    ok('meeting sections in order',heads==['Agenda','Check-ins','Goals to discuss','Last meeting',"This meeting's notes"])
    ag=await M.text_content('#agenda');print('AGENDA',ag[:400])
    ok('default agenda: 6 items',await M.locator('#agenda .agi').count()==6)
    ok('Centering first, 10 min',(await M.text_content('#agenda .agi >> nth=0')).find('Centering')>=0 and '10 min' in await M.text_content('#agenda .agi >> nth=0'))
    times=await M.eval_on_selector_all('#agenda .agt','e=>e.map(x=>x.textContent)');print('TIMES',times)
    ok('timings follow on',times==['10:00 am','10:10 am','12:10 pm','12:25 pm','1:25 pm','1:40 pm'] or times==['10:00','10:10','12:10','12:25','13:25','13:40'])
    ok('ends 1:55','1:55' in ag or '13:55' in ag)
    ok('member cannot edit agenda',await M.locator('#aeOpen').count()==0)
    await mt(N);ok('admin can edit agenda',await N.is_visible('#aeOpen'))
    await N.click('#aeOpen');await N.wait_for_timeout(200);await N.fill('[data-ae="3"][data-f="m"]','45');await N.click('#aeSave1');await N.wait_for_timeout(900)
    await mt(M);t=await M.text_content('#agenda');ok('custom agenda for this month','45 min' in t and 'custom agenda' in t)
    other=await M.evaluate('addMonth(nextYm(),-1)');await M.select_option('#mtYm',other);await M.wait_for_timeout(500);ok('other months keep standard agenda','60 min' in await M.text_content('#agenda'))
    await mt(A);await A.click('#aeOpen');await A.wait_for_timeout(200);await A.click('[data-arm="5"]');await A.click('#aeSaveT');await A.wait_for_timeout(900)
    await M.select_option('#mtYm',other);await M.wait_for_timeout(600);ok('default template applies to other months',await M.locator('#agenda .agi').count()==5)
    # venue in header
    await A.goto(U+'#discipline');await A.wait_for_timeout(600);await A.click('#dTabs [data-dt="venue"]');await A.wait_for_timeout(300);await A.click('.vrow >> nth=0 >> [data-ved]');await A.fill('#vVen','Vaishali Hall');await A.click('#vSt [data-vs="Booked"]');await A.click('#vSave');await A.wait_for_timeout(800)
    await mt(M,ym);h=await M.text_content('#mtHead');ok('meeting header shows booked venue','Vaishali Hall' in h);ok('header lists who is in','not in yet' in h and 'Amol' in h)
    # goals
    await M.goto(U+'#goals');await M.wait_for_timeout(700);await M.click('[data-gex="0"]');await M.fill('#gS','90');await M.fill('#gG','75');await M.click('#gAdd');await M.wait_for_timeout(900)
    ok('goal added from example','Lose weight' in await M.text_content('#myGoals'))
    gid=await M.get_attribute('[data-gup]','data-gup');await M.fill(f'#gv-{gid}','87');await M.click(f'[data-gup="{gid}"]');await M.wait_for_timeout(900)
    t=await M.text_content('#myGoals');ok('progress after update: 20%','20%' in t and 'Latest 87' in t)
    await A.goto(U+'#guide');await A.goto(U+'#goals');await A.wait_for_timeout(900);t=await A.text_content('#tgGoals');ok('others see goal with name','Amol' in t and 'Lose weight' in t and '20%' in t)
    ok('others cannot edit someone else goal',await A.locator(f'#tgGoals [data-ged],#tgGoals [data-gup]').count()==0)
    await M.click(f'[data-ged="{gid}"]');await M.wait_for_timeout(300);ok('edit prefilled',await M.input_value('#gT')=='Lose weight');await M.fill('#gG','70');await M.click('#gAdd');await M.wait_for_timeout(900)
    await A.goto(U+'#guide');await A.goto(U+'#goals');await A.wait_for_timeout(900);ok('edit visible to group','90 → 70' in await A.text_content('#tgGoals'))
    await mt(A);ok('goals to discuss on meeting','Lose weight' in await A.text_content('#mtGoals'))
    await A.goto(U+'#home');await A.wait_for_timeout(700);ok('home shows group goals','Amol: Lose weight' in await A.text_content('#hGoals'))
    await mt(A);ok('last meeting section','No notes were saved' in await A.text_content('#mtLast') or 'Decisions' in await A.text_content('#mtLast'))
    await M.screenshot(path='/tmp/s_goals.png',full_page=True);await mt(M);await M.screenshot(path='/tmp/s_meet.png',full_page=True)
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
