# QA round 3: limits and checks on every form (found by an exploratory pass), replayed after the fixes.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8776/'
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
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8776'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
      for role in ['finance', 'member']:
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
      ok('setup: owner, finance and member approved', len(people) == 3)


      async def ferr(pg): return ' '.join(await pg.eval_on_selector_all('.ferr', 'es=>es.filter(e=>e.offsetParent).map(e=>e.innerText.trim())'))
      async def store(pg): return await pg.evaluate('window.__fs.store')
      D = people['member']; F = people['finance']
      ngoal = lambda st: sum(1 for k in st if k.startswith('checkins/gmember/g/'))

      # QA3-01 check-in
      await go(D, 'checkin'); await D.click('[data-st=business]')
      await D.fill('[data-k=business][data-pi="0"][data-pf=t]', 'W' * 6000); await D.fill('[data-k=business][data-pi="0"][data-pf=n]', '9' * 100)
      await D.wait_for_timeout(1500)
      ok('QA3-01: a check-in point is capped at 600 characters, the number at 40', len(await D.input_value('[data-k=business][data-pi="0"][data-pf=t]')) == 600 and len(await D.input_value('[data-k=business][data-pi="0"][data-pf=n]')) == 40)
      bad = []
      for tab in ['business', 'review']:
        await D.click(f'[data-st={tab}]'); await D.wait_for_timeout(500)
        if await D.evaluate('document.documentElement.scrollWidth>innerWidth+1'): bad.append(tab)
      ok('QA3-01: 600 unbroken characters do not push the page wider than the phone screen', not bad, str(bad))
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'T' * 300)
      ok('QA3-01: issue title capped at 120 characters', len(await D.input_value('#i-title')) == 120)

      # QA3-02 goals
      await go(D, 'goals'); n0 = ngoal(await store(D))
      await D.fill('#gT', 'G' * 300)
      ok('QA3-02: goal title capped at 80 characters', len(await D.input_value('#gT')) == 80)
      await D.fill('#gS', '1'); await D.fill('#gG', '1e30'); await D.click('#gAdd'); await D.wait_for_timeout(800)
      ok('QA3-02: an absurd target (1e30) is refused with a message', ngoal(await store(D)) == n0 and 'too large' in await ferr(D))
      await D.fill('#gG', '24'); await D.click('#gAdd'); await D.wait_for_timeout(1000)
      ok('QA3-02: a normal goal still saves', ngoal(await store(D)) == n0 + 1)

      # QA3-03 exchange links
      await go(D, 'exchange'); await D.select_option('#xKind', 'rec')
      for case, link, expect in [('bare address', 'example.com/page', 'https://example.com/page'), ('http', 'http://example.org', 'https://example.org')]:
        await D.fill('#xTitle', 'Link test ' + case); await D.fill('#xLink', link); await D.click('#xPost'); await D.wait_for_timeout(1100)
        hrefs = await D.eval_on_selector_all('#xList a', 'as=>as.map(a=>a.getAttribute("href"))')
        ok(f'QA3-03: a {case} link is kept as {expect}', expect in hrefs, str([h for h in hrefs if h and 'example' in h]))
      n1 = await D.locator('article.xc').count()
      for case, link in [('javascript:', 'javascript:alert(1)'), ('data:', 'data:text/html,hi'), ('not an address', 'just some words')]:
        await D.fill('#xTitle', 'Bad link ' + case); await D.fill('#xLink', link); await D.click('#xPost'); await D.wait_for_timeout(800)
        ok(f'QA3-03: a {case} link is refused with a message (not silently dropped)', await D.locator('article.xc').count() == n1 and 'web address' in await ferr(D))
      await D.fill('#xLink', '')

      # QA3-04 names
      await go(D, 'setup'); await D.fill('#pName', 'N' * 300); await D.fill('#pPh', '9' * 50)
      ok('QA3-04: name capped at 60 characters and phone at 20', len(await D.input_value('#pName')) == 60 and len(await D.input_value('#pPh')) == 20)
      await group_tab(H); await H.fill('#iNm', 'I' * 300)
      ok('QA3-04: invite name capped at 60 characters', len(await H.input_value('#iNm')) == 60)

      # QA3-05 venue
      await go(H, 'discipline'); await H.click('[data-dt="venue"]'); await H.wait_for_timeout(500)
      await H.locator('[data-ved]').first.click(); await H.wait_for_timeout(400)
      await H.fill('#vCost', '1e20'); await H.click('#vSave'); await H.wait_for_timeout(700)
      ok('QA3-05: an absurd venue cost is refused', 'too large' in await ferr(H))
      await H.fill('#vCost', '20000'); await H.fill('#vDep', '-5'); await H.click('#vSave'); await H.wait_for_timeout(700)
      ok('QA3-05: a negative deposit is refused', 'deposit' in (await ferr(H)).lower())
      await H.fill('#vDep', '5000'); await H.click('#vSave'); await H.wait_for_timeout(900)
      ok('QA3-05: a normal cost and deposit save', not await ferr(H))

      # QA3-06 fund
      await go(F, 'discipline'); await F.click('[data-dt="fund"]'); await F.wait_for_timeout(500)
      await F.fill('#lAmt', '100.555'); await F.fill('#lNote', 'paise test'); await F.click('#lAdd'); await F.wait_for_timeout(800)
      ok('QA3-06: more than 2 decimal places is refused', 'decimal' in await ferr(F) and 'paise test' not in await F.inner_text('#v-discipline'))
      await F.fill('#lAmt', '100.50'); await F.click('#lAdd'); await F.wait_for_timeout(1000)
      ok('QA3-06: rupees and paise (100.50) save', 'paise test' in await F.inner_text('#v-discipline'))

      # QA3-07 events (owner can add events)
      await go(H, 'events')
      ok('QA3-07: event title, place and details have limits', await H.get_attribute('#eT', 'maxlength') == '120' and await H.get_attribute('#eP', 'maxlength') == '200' and await H.get_attribute('#eDt', 'maxlength') == '2000')

      ok('no script errors', not any(errs.values()), str({k: v[:2] for k, v in errs.items() if v}))
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
