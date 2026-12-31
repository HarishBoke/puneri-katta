# QA round 2: replays each reported bug (BUG-01 to BUG-10) on the test build and checks the fix.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8773/'
P = open(os.path.join(HERE, 'test_passphrase.txt')).read().strip()   # made-up test value
res = []
def ok(n, c): res.append(('PASS' if c else 'FAIL', n)); print(('PASS ' if c else 'FAIL ') + n, flush=True)

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8773'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium'); errs = []
      ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
      await ctx.route('https://calendar.google.com/**', lambda r: r.fulfill(body='ok'))
      async def person(email, uid, name):
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(email + ': ' + str(e)))
        await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        await pg.add_init_script("addEventListener('DOMContentLoaded',()=>{new MutationObserver(()=>{if(!window.__autoYes)return;const b=document.querySelector('.mdl [data-m=\"1\"]');if(b&&!b.dataset.ac){b.dataset.ac=1;setTimeout(()=>b.click(),40)}}).observe(document.body,{childList:true,subtree:true})})")
        await pg.add_init_script(f"window.__fakeUser={json.dumps({'email': email, 'uid': uid, 'name': name})}")
        return pg
      async def google(pg):
        await pg.wait_for_selector('#fbGoogle', timeout=8000); await pg.click('#fbGoogle'); await pg.wait_for_timeout(1200)
      async def go(pg, h):
        await pg.goto(U + '#guide'); await pg.goto(U + '#' + h); await pg.wait_for_timeout(1300)
      async def group_tab(pg):
        await go(pg, 'setup')
        if await pg.is_visible('#sTabs'): await pg.click('#sTabs [data-st="grp"]'); await pg.wait_for_timeout(300)

      # the test build's superadmin address
      H = await person('harish.ivision@gmail.com', 'gH', 'Sample Owner'); await H.goto(U); await google(H)
      await H.wait_for_selector('#np1', timeout=8000); await H.fill('#np1', P); await H.fill('#np2', P); await H.click('#npSave'); await H.wait_for_timeout(1500)
      await H.evaluate('window.__autoYes=true')
      await go(H, 'setup'); await H.fill('#pName', 'Sample Owner'); await H.click('#joinBtn'); await H.wait_for_timeout(600)
      await group_tab(H); await H.click('[data-approve="gH"]'); await H.wait_for_timeout(1000)
      await group_tab(H); await H.fill('#iNm', 'Demo Member'); await H.fill('#iEm', 'demo.member@example.com'); await H.click('#iGo'); await H.wait_for_timeout(800)
      D = await person('demo.member@example.com', 'gD', 'Demo Member'); await D.goto(U); await google(D)
      for _ in range(5):
        try: await D.wait_for_selector('#up', timeout=4000); break
        except Exception: await D.reload(); await D.wait_for_timeout(1500)
      if await D.is_visible('#up'): await D.fill('#up', P); await D.click('#upGo'); await D.wait_for_timeout(1500)
      await D.evaluate('window.__autoYes=true')
      await go(D, 'setup'); await D.fill('#pName', 'Demo Member'); await D.click('#joinBtn'); await D.wait_for_timeout(800)
      await group_tab(H); await H.wait_for_selector('[data-approve="gD"]', timeout=8000); await H.click('[data-approve="gD"]'); await H.wait_for_timeout(1200)

      # BUG-01: review shows quality, labelled, with the member's own pulse beside it
      await go(D, 'checkin')
      for k, pv, txt in [('business', 10, 'Signed two new retail clients this month and revenue grew from 38 to 42 lakhs'), ('personal', 1, 'Sleeping badly before the funding call, about five hours a night for two weeks'), ('family', 1, 'Kids have exams next month and my father was in hospital for three days')]:
        await D.click(f'[data-st={k}]'); await D.wait_for_timeout(300)
        await D.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt)
        await D.click(f'[data-pk={k}][data-pv="{pv}"]'); await D.wait_for_timeout(200)
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'Hiring a sales head'); await D.select_option('#i-sev', '3'); await D.fill('#i-ask', 'test group reaction')
      await D.click('[data-st=review]'); await D.wait_for_timeout(600)
      rv = await D.inner_text('#aiCard')
      ok('BUG-01: the score is labelled as check-in quality', 'check-in quality' in rv and 'It is not your pulse' in rv)
      ok('BUG-01: each area shows the member\'s own pulse beside the quality score', 'your pulse 10/10' in rv.lower() and 'your pulse 1/10' in rv.lower() and 'quality' in rv)
      await D.click('#subBtn'); await D.wait_for_timeout(1200)
      if 'below the bar' in (await D.inner_text('#subCard')).lower(): await D.click('#subBtn'); await D.wait_for_timeout(1500)

      # BUG-02: Trends opens the member's own pulse history on Home
      await go(D, 'home'); await D.wait_for_timeout(800)
      await D.click('[data-trend]'); await D.wait_for_timeout(700)
      ok('BUG-02: Trends stays on Home (not Goals)', (await D.evaluate('location.hash')) == '#home')
      ok('BUG-02: Trends opens "Your pulse" history with this month\'s 10 / 1 / 1', await D.evaluate("!!document.getElementById('hTrend')?.open") and '10' in await D.inner_text('#hTrend') and 'Business' in await D.inner_text('#hTrend'))

      # BUG-03: limits, wrapping and Read more
      await go(D, 'exchange'); await D.select_option('#xKind', 'insight')
      await D.fill('#xTitle', 'title' * 40)
      ok('BUG-03: title is capped at 120 characters', len(await D.input_value('#xTitle')) == 120)
      await D.fill('#xDet', ('A long paragraph of detail. ' * 60).strip())
      ok('BUG-03: details are capped at 2,000 characters', len(await D.input_value('#xDet')) <= 2000)
      await D.click('#xPost'); await D.wait_for_timeout(1500)
      card = D.locator('article.xc').first
      ov = await card.evaluate("c=>{const h=c.querySelector('h3');return [h.scrollWidth<=c.clientWidth+1, c.getBoundingClientRect().right<=innerWidth]}")
      ok('BUG-03: an unbroken long title wraps inside the card and the screen', ov == [True, True])
      ok('BUG-03: long details are folded with Read more', await card.locator('.xdet.clamp').count() == 1 and await card.locator('[data-more]').count() == 1)
      await card.locator('[data-more]').click(); await D.wait_for_timeout(200)
      ok('BUG-03: Read more opens the full text', await card.locator('.xdet.clamp').count() == 0 and (await card.locator('[data-more]').inner_text()) == 'Show less')
      await D.fill('#xTitle', 'ab'); await D.click('#xPost'); await D.wait_for_timeout(500)
      ok('BUG-03: a title under 3 characters is refused with a message', 'at least 3' in await D.inner_text('#v-exchange'))

      # BUG-04: estimated value
      n0 = await D.locator('article.xc').count()
      await D.select_option('#xKind', 'lead'); await D.fill('#xTitle', 'Lead for packaging'); await D.wait_for_timeout(200)
      await D.fill('#xVal', 'e39847213984712039847321094877837387686'); await D.click('#xPost'); await D.wait_for_timeout(800)
      ok('BUG-04: letters / scientific notation are refused with a clear message', 'digits only' in await D.inner_text('#v-exchange') and await D.locator('article.xc').count() == n0)
      await D.fill('#xVal', '99999999999999'); await D.click('#xPost'); await D.wait_for_timeout(800)
      ok('BUG-04: an unrealistic amount is refused', await D.locator('article.xc').count() == n0)
      await D.fill('#xVal', '2,50,000'); await D.click('#xPost'); await D.wait_for_timeout(1500)
      ok('BUG-04: a normal amount (with commas) posts', await D.locator('article.xc').count() == n0 + 1 and '2,50,000' in await D.inner_text('#xList'))
      await D.fill('#xTitle', 'x'); await D.wait_for_timeout(200)
      ok('BUG-04: "Posted." clears once you start the next post', 'Posted' not in await D.inner_text('#xMsg'))

      # BUG-05: delete leaves the feed at once
      n1 = await D.locator('article.xc').count()
      await D.locator('[data-xdel]').first.click(); await D.wait_for_timeout(1200)
      ok('BUG-05: a deleted post disappears without a refresh', await D.locator('article.xc').count() == n1 - 1)

      # BUG-06: give & take pill
      pill = await D.evaluate("(()=>{const p=document.querySelector('#xStats .give .pill'),r=p.getBoundingClientRect(),row=p.parentElement.getBoundingClientRect();return{h:r.height,off:Math.abs((r.top+r.height/2)-(row.top+row.height/2))}})()")
      ok('BUG-06: the score pill is compact and vertically centred', pill['h'] <= 32 and pill['off'] <= 3)

      # BUG-08 setup: a goal set now
      await go(D, 'goals')
      await D.fill('#gT', 'Books read')
      for sel, v in [('#gS', '0'), ('#gG', '24'), ('#gU', 'books')]:
        try: await D.fill(sel, v)
        except Exception: pass
      await D.click('#gAdd'); await D.wait_for_timeout(1200)

      # BUG-07: calendar end matches the agenda; button remembers it was added
      await go(H, 'meeting'); await H.wait_for_timeout(1000)
      ag = await H.inner_text('#agenda')
      a = H.locator('a[data-calym]').last
      href = await a.get_attribute('href')
      import re, datetime
      m = re.search(r'dates=(\d{8}T\d{6})Z?/(\d{8}T\d{6})', href)
      mins = (datetime.datetime.strptime(m.group(2), '%Y%m%dT%H%M%S') - datetime.datetime.strptime(m.group(1), '%Y%m%dT%H%M%S')).seconds // 60 if m else 0
      tot = re.search(r'(\d+) min\b(?!.*\d+ min)', ag.replace('\n', ' '))
      agmins = int(re.search(r'·\s*(\d+)\s*min', ag).group(1)) if re.search(r'·\s*(\d+)\s*min', ag) else None
      ok(f'BUG-07: calendar event lasts as long as the agenda ({mins} min vs agenda {agmins} min)', agmins is not None and mins >= agmins)
      async with ctx.expect_page() as np: await a.click()
      await (await np.value).close(); await H.wait_for_timeout(600)
      ok('BUG-07: after adding, the button shows it is in your calendar', 'In your calendar' in await a.inner_text())
      await go(H, 'meeting'); await H.wait_for_timeout(800)
      ok('BUG-07: and still says so after reopening the page', 'In your calendar' in await H.locator('a[data-calym]').last.inner_text())

      # BUG-08: past months show only the goals that existed then
      ok('BUG-08: this month lists the goal', 'Books read' in await H.inner_text('#mtGoals'))
      opts = await H.eval_on_selector_all('#mtYm option', 'os=>os.map(o=>o.value)'); cur = await H.input_value('#mtYm')
      import datetime as _dt
      nowym = _dt.date.today().strftime('%Y-%m'); early = min(opts)
      print('months', opts[:3], '...', opts[-3:], 'now', nowym)
      await H.select_option('#mtYm', early); await H.wait_for_timeout(1000)
      ok(f'BUG-08: an earlier month ({early}) does not show a goal set later', 'Books read' not in await H.inner_text('#mtGoals') and 'No goals had been set' in await H.inner_text('#mtGoals'))

      # BUG-09: notes render Markdown
      await H.select_option('#mtYm', cur); await H.wait_for_timeout(1000)
      await H.click('#nOpen'); await H.wait_for_timeout(300)
      await H.fill('#nRaw', 'x'); await H.click('#nExtract'); await H.wait_for_timeout(1200)
      await H.fill('#nSum', '# Trust Group Monthly Meeting Notes\n**Date:** 14 January\n## 1. Centering\n- Everyone shared one word\n- Started on time')
      await H.click('#nSave'); await H.wait_for_timeout(1500)
      nt = await H.inner_html('#notesCard')
      ok('BUG-09: headings, bold and bullets are formatted', '<h4>Trust Group Monthly Meeting Notes</h4>' in nt and '<b>Date:</b>' in nt and '<li>Everyone shared one word</li>' in nt)
      ok('BUG-09: no raw # or ** marks shown', '# Trust' not in await H.inner_text('#v-meeting') and '**Date' not in await H.inner_text('#v-meeting'))

      # BUG-10: Issue is a fourth folding section on the meeting card
      await go(D, 'meeting'); await D.wait_for_timeout(1500)
      card = D.locator('#mtCards article.ci').first
      sm = await card.locator('details > summary').all_inner_texts()
      ok('BUG-10: four folding sections: Business, Personal, Family, Issue', len(sm) == 4 and sm[3].startswith('Issue'))
      ok('BUG-10: the Ask stays folded until opened', not await card.locator('details.ciIss p').first.is_visible())
      await card.locator('details.ciIss summary').click(); await D.wait_for_timeout(200)
      ok('BUG-10: opening Issue shows the ask', 'test group reaction' in await card.locator('details.ciIss').inner_text())

      ok('no page errors', not errs)
      if errs: print('ERRS', errs[:5])
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
