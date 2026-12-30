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
    P_={'u1':A,**pages};F,Sc,V,M,N=pages['u2'],pages['u3'],pages['u4'],pages['u5'],pages['u6']
    async def go(pg,h,wait=800):
      await pg.goto(U+'#guide');await pg.goto(U+'#'+h);await pg.wait_for_timeout(wait)
    ym=await A.evaluate('nextYm()');pm=await A.evaluate('addMonth(nextYm(),-1)')
    # 1. everyone signed in, roles right
    for uid,role in [('u1','Superadmin'),('u2','Finance manager'),('u3','Scribe'),('u4','Viewer'),('u5','Member'),('u6','Admin (Facilitator)')]:
      await go(P_[uid],'people');ok(f'1 {role}: sees About page with all 6 members',(await P_[uid].locator('.pcard').count())==6)
    # 2. check-ins: member, finance, scribe submit; viewer cannot
    for uid,txt in [('u5','Amol revenue up 20%'),('u2','Amey closed a 2 Cr deal'),('u3','Sneha hired a CFO')]:
      pg=P_[uid];await go(pg,'checkin',1300);await pg.fill('[data-k=business][data-pf=t]',txt);await pg.click('[data-st=review]');await pg.click('#aiBtn');await pg.wait_for_timeout(400);await pg.click('#subBtn');await pg.wait_for_timeout(1100)
      ok(f'2 {uid}: check-in submitted and sealed','sealed' in await pg.text_content('#subMsg'))
    await go(V,'checkin');ok('2 viewer: cannot submit a check-in','Viewer' in await V.text_content('#ciForm'))
    # 3. sealed until meeting, for everyone including admins
    for uid in ['u6','u4']:
      await go(P_[uid],'meeting',1200);t=await P_[uid].text_content('#mtCards');ok(f'3 {uid}: not submitted, check-ins sealed before the meeting','sealed for now' in t and 'Amol revenue' not in t)
    await go(P_['u2'],'meeting',2000);t=await P_['u2'].text_content('#mtCards');ok('3 u2: submitted, so can read the others now (submit to read)','Amol revenue' in t and 'sealed for now' not in t)
    ok('3 member: cannot open check-ins early',await M.locator('#relNow').count()==0)
    # 4. superadmin opens at the meeting; everyone reads
    await go(A,'meeting',1200);await A.click('#relNow');await A.wait_for_timeout(300);await A.wait_for_timeout(2000)
    for uid in ['u5','u4','u2']:
      await go(P_[uid],'meeting',1600);t=await P_[uid].text_content('#mtCards');ok(f'4 {uid}: reads all check-ins once opened','Amol revenue up 20%' in t and 'Amey closed' in t and 'Sneha hired' in t)
    # 5. scribe posts notes; member cannot
    await go(Sc,'meeting',1200);await Sc.click('#nOpen');await Sc.fill('#nRaw','Decision: hold quarterly offsite. Amol to share hiring plan by Jan 5.');await Sc.click('#nExtract');await Sc.wait_for_timeout(700)
    if await Sc.is_visible('#nSave'):await Sc.click('#nSave');await Sc.wait_for_timeout(900)
    await go(M,'meeting',1000);ok('5 member: sees notes, cannot add',await M.locator('#nOpen').count()==0)
    # 6. scribe marks attendance; others cannot
    await go(Sc,'discipline');await Sc.click('#dTabs [data-dt="att"]');await Sc.wait_for_timeout(300)
    for u in ['u1','u2','u3','u6']:await Sc.click(f'[data-ac="{u}"][data-ym="{pm}"]')
    await Sc.click('#attMode [data-am="late"]');await Sc.click(f'[data-ac="u5"][data-ym="{pm}"]');await Sc.click('#attSave');await Sc.wait_for_timeout(900)
    await go(M,'discipline');await M.click('#dTabs [data-dt="att"]');await M.wait_for_timeout(300);ok('6 member: sees own Late mark, cannot edit',(await M.text_content(f'[data-ac="u5"][data-ym="{pm}"]')).strip()=='L' and not await M.is_visible('#attSave'))
    for uid in ['u2','u4']:
      await go(P_[uid],'discipline');await P_[uid].click('#dTabs [data-dt="att"]');await P_[uid].wait_for_timeout(300);ok(f'6 {uid}: cannot mark attendance',not await P_[uid].is_visible('#attSave'))
    # 7. finance: money, venue, event; log visible to all
    await go(F,'discipline');await F.click('#dTabs [data-dt="fund"]');await F.wait_for_timeout(300);await F.select_option('#lWho','u5');await F.fill('#lAmt','6000');await F.click('#lAdd');await F.wait_for_timeout(900)
    await F.click('#dTabs [data-dt="venue"]');await F.wait_for_timeout(300);await F.click('.vrow >> nth=0 >> [data-ved]');await F.fill('#vVen','Vaishali Hall');await F.click('#vSt [data-vs="Booked"]');await F.click('#vSave');await F.wait_for_timeout(900)
    await go(F,'events');await F.fill('#eT','Family picnic');await F.fill('#eD','2027-02-20');await F.click('#eSave');await F.wait_for_timeout(900)
    for uid in ['u5','u4','u3']:
      pg=P_[uid];await go(pg,'discipline');await pg.click('#dTabs [data-dt="fund"]');await pg.wait_for_timeout(300);t=await pg.text_content('#fundMain');ok(f'7 {uid}: sees fund balance and log, no edit','6,000' in t and 'Change log' in t and not await pg.is_visible('#lAdd'))
      await pg.click('#dTabs [data-dt="venue"]');await pg.wait_for_timeout(300);ok(f'7 {uid}: sees booked venue, cannot edit','Vaishali Hall' in await pg.text_content('#venMain') and await pg.locator('[data-ved]').count()==0)
      await go(pg,'events');await pg.click('[data-cv="list"]');await pg.wait_for_timeout(200);ok(f'7 {uid}: sees event, cannot add',('Family picnic' in await pg.text_content('#evMain')) and not await pg.is_visible('#eSave'))
    # 8. admin: agenda, approvals, cannot make admins
    await go(N,'meeting',1000);await N.click('#aeOpen');await N.fill('[data-ae="3"][data-f="m"]','45');await N.click('#aeSave1');await N.wait_for_timeout(900)
    await go(M,'meeting',1000);ok('8 admin edited agenda, member sees it','45 min' in await M.text_content('#agenda'));ok('8 member: cannot edit agenda',await M.locator('#aeOpen').count()==0)
    await go(N,'setup');await N.click('#sTabs [data-st="grp"]');await N.wait_for_timeout(200);ok('8 admin: sees group settings and invite form',await N.is_visible('#cSave') and await N.is_visible('#iGo'))
    ok('8 admin: cannot grant admin',await N.locator('[data-role="u5"] option[value="admin"]:disabled').count()==1)
    # 9. members and viewer see no group settings
    for uid in ['u2','u3','u4','u5']:
      await go(P_[uid],'setup');ok(f'9 {uid}: no group settings, roles or reminders',not await P_[uid].is_visible('#grpCol') and not await P_[uid].is_visible('#sTabs'))
    # 10. goals visible to all, editable by owner only
    await go(M,'goals');await M.click('[data-gex="0"]');await M.fill('#gS','90');await M.fill('#gG','75');await M.click('#gAdd');await M.wait_for_timeout(900)
    for uid in ['u1','u4']:
      await go(P_[uid],'goals');ok(f'10 {uid}: sees Amol goal, cannot edit','Lose weight' in await P_[uid].text_content('#tgGoals') and await P_[uid].locator('#tgGoals [data-ged]').count()==0)
    # 11. superadmin removes the viewer and their data
    await go(A,'setup');await A.click('#sTabs [data-st="grp"]');await A.wait_for_timeout(200);await A.click('[data-purge="u4"]');await A.wait_for_timeout(300);await A.wait_for_timeout(2500)
    await go(M,'people');ok('11 removed member gone from About page','Mentor' not in await M.text_content('#pplMain'))
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
