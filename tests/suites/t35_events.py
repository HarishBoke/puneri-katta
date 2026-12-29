# Role matrix: every role x Settings/Group/navigation, plus forced writes
import asyncio,re,json
from playwright.async_api import async_playwright
src=open('t7.py').read();MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
exec(src[src.index("MOCK=MOCK.replace(\"const store={},subs=[];\""):src.index("res=[]")])
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html';P='test-katta-passphrase-01'
ROLES=[('u2','Amey','finance'),('u5','Amol','member')]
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
    import json
    F,M=pages['u2'],pages['u5']
    st=lambda pg:pg.evaluate("JSON.parse(localStorage.getItem('MOCKDB')||'{}')")
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(700)
    ok('calendar setting visible to superadmin',await A.is_visible('#c-cal'));ok('default calendar account',await A.input_value('#c-calo')=='harish.ivision@gmail.com')
    await M.goto(U+'#guide');await M.goto(U+'#setup');await M.wait_for_timeout(700);ok('member has no calendar setting',not await M.is_visible('#c-cal'))
    await A.check('#c-cal');await A.click('#cSave');await A.wait_for_timeout(800)
    await F.goto(U+'#discipline');await F.wait_for_timeout(600);await F.click('#dTabs [data-dt="venue"]');await F.wait_for_timeout(300);await F.click('.vrow >> nth=0 >> [data-ved]');await F.fill('#vVen','Vaishali Hall');await F.fill('#vAddr','FC Road');await F.click('#vSt [data-vs="Booked"]');await F.click('#vSave');await F.wait_for_timeout(800)
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(6500)
    d=await st(A);feed=d.get('fac/u1/c/cal');ok('feed written by superadmin',bool(feed))
    if feed:
      ok('feed has 12 meetings',len(feed['meetings'])==12);m0=feed['meetings'][0]
      ok('feed has venue + address',m0['venue']=='Vaishali Hall' and m0['address']=='FC Road');ok('feed has agenda + length',m0['mins']==235 and 'Centering (10 min)' in m0['agenda']);ok('feed has calendar account',feed['calOwner']=='harish.ivision@gmail.com')
      ok('feed has no check-in content','sections' not in json.dumps(feed) and 'issue' not in json.dumps(feed))
    ok('member app writes no feed',not any(k.startswith('fac/u5/c/cal') for k in d))
    await F.goto(U+'#discipline');await F.wait_for_timeout(600);await F.click('#dTabs [data-dt="venue"]');await F.wait_for_timeout(300);await F.click('.vrow >> nth=0 >> [data-ved]');await F.click('#vSt [data-vs="Cancelled"]');await F.click('#vSave');await F.wait_for_timeout(800)
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(6500);d=await st(A);ok('cancellation reaches feed',d['fac/u1/c/cal']['meetings'][0]['cancelled']==True)
    await A.evaluate("claude.use('db').then(d=>d.doc('fac/u1/c/calstat').set({at:Date.now(),note:'12 events, 3 invitees'}))");await A.wait_for_timeout(500)
    await A.goto(U+'#guide');await A.goto(U+'#setup');await A.wait_for_timeout(800);ok('sync status shown','Calendar synced' in await A.text_content('#cfgForm') and '12 events' in await A.text_content('#cfgForm'))
    # group events
    await F.goto(U+'#guide');await F.goto(U+'#events');await F.wait_for_timeout(800)
    ok('finance sees add-event form',await F.is_visible('#eSave'))
    await F.fill('#eT','Family picnic at Mulshi');await F.select_option('#eTy','Outing');await F.fill('#eD','2027-02-20');await F.fill('#eS','09:00');await F.fill('#eE','16:00');await F.fill('#eP','Mulshi dam');await F.click('#eSave');await F.wait_for_timeout(900)
    await M.goto(U+'#guide');await M.goto(U+'#events');await M.wait_for_timeout(800)
    ok('month view by default with grid',await M.locator('.cgrid .cm').count()>=28 and 'December 2026' in await M.text_content('.calnav'))
    await M.click('[data-cnav="1"]');await M.wait_for_timeout(200);ok('next month','January 2027' in await M.text_content('.calnav'))
    ok('meeting shown on 14 Jan',await M.locator('[data-cday="2027-01-14"] .cc').count()==1)
    await M.click('[data-cnav="1"]');await M.wait_for_timeout(200);ok('event shown on 20 Feb',await M.locator('[data-cday="2027-02-20"] .cc').count()==1)
    await M.click('[data-cday="2027-02-20"]');await M.wait_for_timeout(200);ok('tap day opens day view','Family picnic' in await M.text_content('#evMain') and await M.locator('[data-cv="day"].on').count()==1)
    await M.click('[data-cv="week"]');await M.wait_for_timeout(200);ok('week view shows 7 days with the event',await M.locator('.wd').count()==7 and 'Family picnic' in await M.text_content('#evMain'))
    await M.click('[data-cnav="0"]');await M.wait_for_timeout(200);ok('today button returns to this week',await M.locator('.wd.td').count()==1)
    await M.click('[data-cv="list"]');await M.wait_for_timeout(200);t=await M.text_content('#evMain')
    ok('member sees event and meetings','Family picnic at Mulshi' in t and 'Monthly meeting' in t and 'Outing' in t)
    ok('member has add-to-calendar links',await M.locator('#evMain a[href*="calendar.google.com"]').count()>=2)
    ok('member cannot add or edit events',not await M.is_visible('#eSave') and await M.locator('[data-eved]').count()==0)
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(6500);d=await st(A);feed=d['fac/u1/c/cal']
    ok('feed has repeating rule for second Thursday',feed['series']['rrule']=='RRULE:FREQ=MONTHLY;BYDAY=2TH' and feed['series']['time']=='10:00')
    ok('feed lists members by id only',set(feed['members'])>={'u1','u2','u5'} and '@' not in json.dumps(feed['members']))
    ok('feed has the event',any(e['title']=='Family picnic at Mulshi' and e['start']=='09:00' for e in feed['events']))
    await F.goto(U+'#events');await F.wait_for_timeout(600);await F.click('[data-cv="list"]');await F.wait_for_timeout(200);await F.click('[data-evx]');await F.wait_for_timeout(300);await F.wait_for_timeout(900)
    await M.goto(U+'#guide');await M.goto(U+'#events');await M.wait_for_timeout(700);await M.click('[data-cv="list"]');await M.wait_for_timeout(200);ok('cancelled event marked','Cancelled' in await M.text_content('#evMain'))
    await A.goto(U+'#guide');await A.goto(U+'#home');await A.wait_for_timeout(6500);d=await st(A);ok('cancellation in feed',any(e['cancelled'] for e in d['fac/u1/c/cal']['events']))
    await M.evaluate("claude.use('db').then(d=>d.doc('att/u5/ev/fake').set({at:Date.now(),eid:'zz',title:'Fake party',date:'2027-03-01'}))");await M.wait_for_timeout(500)
    await A.goto(U+'#events');await A.wait_for_timeout(700);await A.click('[data-cv="list"]');await A.wait_for_timeout(200);ok('member-forged event ignored','Fake party' not in await A.text_content('#evMain'))
    await M.click('[data-cv="month"]');await M.click('[data-cnav="1"]');await M.wait_for_timeout(300);await M.screenshot(path='/tmp/m_cal.png')
    for r in res:print(*r)
    print(f"TOTAL {sum(r[0]=='PASS' for r in res)}/{len(res)}");print('ERRS',errs);await b.close()
asyncio.run(main())
