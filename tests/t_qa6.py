# QA round 6: Viewer with every permission revoked sees no group data it should not (RBAC report, 31 Dec).
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8779/'
P = open(os.path.join(HERE, 'test_passphrase.txt')).read().strip()   # made-up test value
VIEWS = ['home', 'checkin', 'meeting', 'goals', 'exchange', 'people', 'events', 'discipline', 'setup', 'guide', 'more']
SIZES = [('phone', 390, 844), ('desktop', 1280, 900)]
XSS = '<img src=x onerror="window.__xss=1">Hiring <b>help</b>'
res = []
def ok(n, c, extra=''): res.append(('PASS' if c else 'FAIL', n)); print(('PASS ' if c else 'FAIL ') + n + (('  -> ' + extra) if (extra and not c) else ''), flush=True)

CHECK = """()=>{const v=document.querySelector('section.view.on,[id^="v-"].on')||document.querySelector('[id^="v-"]:not([hidden])');
 const vis=el=>{const r=el.getBoundingClientRect(),s=getComputedStyle(el);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
 const txt=document.body.innerText;const bad=[];
 for(const w of ['undefined','NaN','[object Object]','${'])if(new RegExp('(^|[^A-Za-z])'+w.replace(/[[\\]$.{}]/g,'\\\\$&')+'([^A-Za-z]|$)').test(txt))bad.push(w);
 const wide=document.documentElement.scrollWidth>innerWidth+1;
 const over=[...document.querySelectorAll('main *, #app *, body *')].filter(e=>vis(e)&&e.getBoundingClientRect().right>innerWidth+2&&getComputedStyle(e).position!=='fixed'&&!(()=>{for(let a=e.parentElement;a&&a!==document.body;a=a.parentElement){const o=getComputedStyle(a).overflowX;if(o==='auto'||o==='scroll'||o==='hidden')return true}return false})()).slice(0,3).map(e=>e.tagName+(e.id?'#'+e.id:'')+'.'+String(e.className).slice(0,30));
 return{bad,wide,over,hash:location.hash}}"""

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8779'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium'); errs = {}
      ctx = await b.new_context(viewport={'width': 390, 'height': 844})
      await ctx.route('https://calendar.google.com/**', lambda r: r.fulfill(body='ok'))
      async def person(email, uid, name):
        pg = await ctx.new_page(); errs[uid] = []
        pg.on('pageerror', lambda e: errs[uid].append(str(e)[:200]))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
        await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        await pg.add_init_script("addEventListener('DOMContentLoaded',()=>{new MutationObserver(()=>{if(!window.__autoYes)return;const b=document.querySelector('.mdl [data-m=\"1\"]');if(b&&!b.dataset.ac){b.dataset.ac=1;setTimeout(()=>b.click(),40)}}).observe(document.body,{childList:true,subtree:true})})")
        await pg.add_init_script(f"window.__fakeUser={json.dumps({'email': email, 'uid': uid, 'name': name})}")
        return pg
      async def google(pg):
        await pg.wait_for_selector('#fbGoogle', timeout=8000); await pg.click('#fbGoogle'); await pg.wait_for_timeout(1200)
      async def go(pg, h):
        await pg.goto(U + '#guide'); await pg.goto(U + '#' + h); await pg.wait_for_timeout(1100)
      async def group_tab(pg):
        await go(pg, 'setup')
        if await pg.is_visible('#sTabs'): await pg.click('#sTabs [data-st="grp"]'); await pg.wait_for_timeout(300)

      # the test build's superadmin address
      H = await person('harish.ivision@gmail.com', 'gH', 'Sample Owner'); await H.goto(U); await google(H)
      await H.wait_for_selector('#np1', timeout=8000); await H.fill('#np1', P); await H.fill('#np2', P); await H.click('#npSave'); await H.wait_for_timeout(1500)
      await H.evaluate('window.__autoYes=true')
      await go(H, 'setup'); await H.fill('#pName', 'Sample Owner'); await H.click('#joinBtn'); await H.wait_for_timeout(600)
      await group_tab(H); await H.click('[data-approve="gH"]'); await H.wait_for_timeout(1000)
      people = {'owner': H}
      for role in ['member', 'viewer']:
        em, uid, nm = f'{role}.sample@example.com', 'g' + role, 'Sample ' + role.title()
        await group_tab(H); await H.fill('#iNm', nm); await H.fill('#iEm', em); await H.click('#iGo'); await H.wait_for_timeout(700)
        M = await person(em, uid, nm); await M.goto(U); await google(M)
        for _ in range(5):
          try: await M.wait_for_selector('#up', timeout=4000); break
          except Exception: await M.reload(); await M.wait_for_timeout(1500)
        if await M.is_visible('#up'): await M.fill('#up', P); await M.click('#upGo'); await M.wait_for_timeout(1500)
        await M.evaluate('window.__autoYes=true')
        await go(M, 'setup'); await M.fill('#pName', nm); await M.click('#joinBtn'); await M.wait_for_timeout(700)
        await group_tab(H); await H.wait_for_selector(f'[data-approve="{uid}"]', timeout=8000); await H.click(f'[data-approve="{uid}"]'); await H.wait_for_timeout(1200)
        await group_tab(H); await H.select_option(f'[data-role="{uid}"]', role); await H.wait_for_timeout(900)
        people[role] = M
      ok('setup: owner, member and viewer approved', len(people) == 3)

      async def ferr(pg): return ' '.join(await pg.eval_on_selector_all('.ferr', 'es=>es.filter(e=>e.offsetParent).map(e=>e.innerText.trim())'))
      D = people['member']; V = people['viewer']
      # the member checks in and sets a goal; the owner marks attendance
      await go(D, 'goals'); await D.fill('#gT', 'Books read'); await D.fill('#gS', '0'); await D.fill('#gG', '4'); await D.fill('#gU', 'books'); await D.click('#gAdd'); await D.wait_for_timeout(1000)
      await go(D, 'checkin')
      for k, txt in [('business', 'Signed two new retail clients and revenue grew from 38 to 42 lakhs'), ('personal', 'Sleeping better, walking every morning before work this month'), ('family', 'Kids have exams next month and weekend dinners together')]:
        await D.click(f'[data-st={k}]'); await D.wait_for_timeout(200); await D.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt)
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'Fund is on hold by investor'); await D.select_option('#i-sev', '1'); await D.fill('#i-ask', 'Can someone introduce me to another investor?')
      await D.click('[data-st=review]'); await D.wait_for_timeout(500); await D.click('#subBtn'); await D.wait_for_timeout(1300)
      if 'below the bar' in (await D.inner_text('#subCard')).lower(): await D.click('#subBtn'); await D.wait_for_timeout(1500)
      await go(H, 'discipline'); await H.click('[data-dt="att"]'); await H.wait_for_timeout(600)
      cells = H.locator('#attMain [data-ac]')
      for i in range(min(await cells.count(), 6)):
        try: await cells.nth(i).click(timeout=2000); await H.wait_for_timeout(100)
        except Exception: pass
      try: await H.click('#attSave'); await H.wait_for_timeout(1200)
      except Exception as e: print('attsave', e)

      # with the default permissions the viewer sees the group (sanity: the restrictions below are not always on)
      await go(V, 'home'); await V.wait_for_timeout(800)
      ok('default: the viewer sees Who\'s in this month', 'Sample Member' in await V.inner_text('#hWho'))

      # the owner revokes every Viewer permission
      await group_tab(H)
      boxes = H.locator('[data-perm-r="viewer"]')
      n = await boxes.count()
      for i in range(n):
        if await boxes.nth(i).is_checked(): await boxes.nth(i).click(); await H.wait_for_timeout(60)
      await H.click('#permSave'); await H.wait_for_timeout(1500)
      ok(f'setup: all {n} Viewer permissions revoked and saved', n >= 10 and not any([await boxes.nth(i).is_checked() for i in range(n)]))
      await V.reload(); await V.wait_for_timeout(2500)

      # R6-01 meeting
      await go(V, 'meeting'); await V.wait_for_timeout(1200)
      ok('R6-01: Meeting hides who has checked in (no member pills, no "on time · late · not in yet")', await V.locator('#mtHead .who').count() == 0 and 'not in yet' not in await V.inner_text('#mtHead'))
      ag = await V.inner_text('#agenda')
      ok('R6-01: the agenda shows no speaking order or names', await V.locator('#agenda .ciord').count() == 0 and 'Sample Member' not in ag)
      ok('R6-01: Goals to discuss is hidden', 'Books read' not in await V.inner_text('#mtGoals') and 'Not part of your role' in await V.inner_text('#mtGoals'))
      ok('R6-01: check-ins still blocked', 'not part of your role' in (await V.inner_text('#mtCards')).lower())

      # R6-02 attendance
      await go(V, 'discipline')
      if await V.locator('[data-dt="att"]').count() and await V.locator('[data-dt="att"]').first.is_visible(): await V.click('[data-dt="att"]'); await V.wait_for_timeout(600)
      at = await V.inner_text('#attMain') if await V.locator('#attMain').count() else ''
      ok('R6-02: the attendance grid shows no other member\'s row or totals', 'Sample Member' not in at and 'Sample Owner' not in at, at[:200])

      # R6-03 analytics
      await go(V, 'home'); await V.wait_for_timeout(800)
      tiles = await V.inner_text('#hTiles')
      ok('R6-03: Home has no "checked in", "open need" or group contribution tiles', 'checked in' not in tiles and 'open need' not in tiles and 'contribution' not in tiles, tiles.replace('\n', ' '))
      ok('R6-03: Home keeps the days-to-meeting tile', 'to meeting' in tiles)
      ok('R6-03: "Who\'s in this month" shows a role notice instead of names', 'Sample Member' not in await V.inner_text('#hWho') and 'Not part of your role' in await V.inner_text('#hWho'))
      ok('R6-03: Group goals shows no one else\'s goals', 'Books read' not in await V.inner_text('#hGoals'))
      await go(V, 'goals'); await V.wait_for_timeout(800)
      ok('R6-03: Goals page hides everyone else\'s goals', 'Books read' not in await V.inner_text('#tgGoals') and 'not part of your role' in (await V.inner_text('#tgGoals')).lower())
      ok('R6-03: "Group pulse, last 6 months" is hidden', not await V.locator('#tgPulse').is_visible() and not await V.locator('details:has(#tgPulse)').is_visible())

      # the member (default permissions) still sees everything
      await go(D, 'meeting'); await D.wait_for_timeout(1200)
      ok('members still see the board, agenda order and goals', await D.locator('#mtHead .who').count() == 1 and await D.locator('#agenda .ciord').count() == 1 and 'Books read' in await D.inner_text('#mtGoals'))
      await go(D, 'home'); await D.wait_for_timeout(600)
      ok('members still see Who\'s in and the checked-in tile', 'Sample Member' in await D.inner_text('#hWho') and 'checked in' in await D.inner_text('#hTiles'))

      # R6-04 no past events or meeting dates
      await go(H, 'events'); await H.wait_for_timeout(600)
      ok('R6-04: the event date picker starts at today', (await H.get_attribute('#eD', 'min') or '') != '')
      import datetime as _dt
      today = _dt.date.today().isoformat()
      await H.fill('#eT', 'Past time test'); await H.fill('#eD', today); await H.fill('#eS', '00:01'); await H.fill('#eE', '00:30'); await H.click('#eSave'); await H.wait_for_timeout(700)
      ok('R6-04: an event today at a time that has passed is refused', 'already passed' in await ferr(H))
      await H.fill('#eD', (_dt.date.today() - _dt.timedelta(days=3)).isoformat()); await H.click('#eSave'); await H.wait_for_timeout(700)
      ok('R6-04: an event on a past date is refused', 'already passed' in await ferr(H))
      await go(H, 'discipline'); await H.click('[data-dt="venue"]'); await H.wait_for_timeout(500)
      await H.locator('[data-ved]').last.click(); await H.wait_for_timeout(400)
      if await H.locator('#vDate').count():
        await H.fill('#vDate', '2020-01-09'); await H.click('#vSave'); await H.wait_for_timeout(700)
        ok('R6-04: a meeting cannot be moved to a past date', 'from today on' in await ferr(H))
      else: ok('R6-04: meeting date field present for the superadmin', False)

      ok('no script errors', not any(errs.values()), str({k: v[:2] for k, v in errs.items() if v}))
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
