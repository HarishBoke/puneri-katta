# Go-live sweep: every page, for every role, on a phone and a desktop screen.
# Looks for script errors, pages wider than the screen, broken text (undefined, NaN, [object Object], ${),
# role permissions, and that text people type is shown as text, never run as code.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8774/'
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
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8774'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
      for role in ['admin', 'finance', 'scribe', 'member', 'viewer']:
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
      ok('setup: owner plus admin, finance, scribe, member and viewer all approved', len(people) == 6)

      # some real content so pages are not empty: a check-in, a goal, Exchange posts (one with HTML in it)
      Mb = people['member']
      await go(Mb, 'checkin')
      for k, txt in [('business', 'Revenue grew from 38 to 42 lakhs after two new retail clients signed'), ('personal', 'Sleeping about six hours, walking every morning this month'), ('family', 'Kids have exams next month, weekend dinners together')]:
        await Mb.click(f'[data-st={k}]'); await Mb.wait_for_timeout(200); await Mb.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt)
      await Mb.click('[data-st=issue]'); await Mb.fill('#i-title', XSS); await Mb.select_option('#i-sev', '3'); await Mb.fill('#i-ask', 'Who has hired a sales head this year? <script>window.__xss=2</script>')
      await Mb.click('[data-st=review]'); await Mb.wait_for_timeout(500); await Mb.click('#subBtn'); await Mb.wait_for_timeout(1200)
      if 'below the bar' in (await Mb.inner_text('#subCard')).lower(): await Mb.click('#subBtn'); await Mb.wait_for_timeout(1500)
      ok('content: member submitted a check-in', 'sealed' in (await Mb.text_content('#subMsg') or '').lower())
      await go(Mb, 'goals'); await Mb.fill('#gT', 'Annual revenue ' + XSS)
      for sel, v in [('#gS', '4'), ('#gG', '6'), ('#gU', 'Cr')]:
        try: await Mb.fill(sel, v)
        except Exception: pass
      await Mb.click('#gAdd'); await Mb.wait_for_timeout(1000)
      await go(Mb, 'exchange'); await Mb.select_option('#xKind', 'need'); await Mb.fill('#xTitle', XSS[:110]); await Mb.fill('#xDet', 'Details with <script>window.__xss=3</script> and a link'); await Mb.click('#xPost'); await Mb.wait_for_timeout(1200)
      await Mb.select_option('#xKind', 'lead'); await Mb.fill('#xTitle', 'Packaging lead for the owner'); await Mb.fill('#xVal', '250000'); await Mb.click('#xPost'); await Mb.wait_for_timeout(1200)

      # sweep: every role x every page x phone/desktop
      for role, pg in people.items():
        for sname, w, h in SIZES:
          await pg.set_viewport_size({'width': w, 'height': h})
          probs = []
          for v in VIEWS:
            await go(pg, v)
            r = await pg.evaluate(CHECK)
            if r['bad']: probs.append(f"{v}: shows {r['bad']}")
            if r['wide'] or r['over']: probs.append(f"{v}: wider than the screen {r['over']}")
          # sub-tabs
          await go(pg, 'discipline')
          for dt in ['att', 'fund', 'venue', 'disc']:
            if await pg.locator(f'[data-dt="{dt}"]').count() and await pg.locator(f'[data-dt="{dt}"]').first.is_visible():
              await pg.click(f'[data-dt="{dt}"]'); await pg.wait_for_timeout(500); r = await pg.evaluate(CHECK)
              if r['bad'] or r['wide'] or r['over']: probs.append(f"discipline/{dt}: {r}")
          await go(pg, 'setup')
          for stb in ['me', 'grp']:
            if await pg.locator(f'#sTabs [data-st="{stb}"]').count() and await pg.is_visible('#sTabs'):
              await pg.click(f'#sTabs [data-st="{stb}"]'); await pg.wait_for_timeout(400); r = await pg.evaluate(CHECK)
              if r['bad'] or r['wide'] or r['over']: probs.append(f"setup/{stb}: {r}")
          ok(f'sweep {role} on {sname}: every page loads cleanly, nothing wider than the screen, no broken text', not probs, '; '.join(probs)[:600])
        uid = 'gH' if role == 'owner' else 'g' + role
        ok(f'sweep {role}: no script errors on any page', not errs[uid], ' | '.join(errs[uid][:3]))
        await pg.set_viewport_size({'width': 390, 'height': 844})

      # roles
      V = people['viewer']; await go(V, 'exchange')
      ok('roles: viewer cannot post on the Exchange', not await V.locator('#xPost').is_visible())
      await go(V, 'checkin')
      ok('roles: viewer cannot submit a check-in', await V.locator('#subBtn').count() == 0 or not await V.locator('#subBtn').is_visible())
      await go(Mb, 'setup')
      ok('roles: member sees no group settings or roles', await Mb.locator('#grpCol').count() == 0 or not await Mb.locator('#grpCol').is_visible())
      A = people['admin']; await group_tab(A)
      ok('roles: admin sees members and roles', await A.locator('[data-role]').count() > 0)
      F = people['finance']; await go(F, 'discipline')
      if await F.locator('[data-dt="fund"]').count(): await F.click('[data-dt="fund"]'); await F.wait_for_timeout(500)
      ok('roles: finance can record fund entries', await F.locator('#v-discipline button:visible, #v-discipline input:visible').count() > 0)

      # text people type is shown as text
      for role in ['owner', 'admin', 'viewer']:
        pg = people[role]
        for v in ['exchange', 'goals', 'meeting']:
          await go(pg, v)
        x = await pg.evaluate('window.__xss||0')
        ok(f'safety: HTML typed by a member never runs for the {role} (Exchange, Goals, Meeting)', x == 0, f'__xss={x}')
      await go(H, 'exchange')
      ok('safety: the typed HTML is shown as plain text', '<img src=x' in await H.inner_text('#xList'))
      await H.set_viewport_size({'width': 390, 'height': 844}); await go(H, 'checkin')
      ok('phone: every check-in step tab is on screen (Review & submit not hidden)', await H.evaluate("[...document.querySelectorAll('#ciSteps button')].every(b=>{const r=b.getBoundingClientRect();return r.right<=innerWidth+1&&r.left>=-1})"))

      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
