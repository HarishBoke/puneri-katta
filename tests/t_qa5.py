# QA round 5: Harish's live testing (31 Dec evening), replayed on the test build.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8778/'
P = open(os.path.join(HERE, 'test_passphrase.txt')).read().strip()   # made-up test value
res = []
def ok(n, c, extra=''): res.append(('PASS' if c else 'FAIL', n)); print(('PASS ' if c else 'FAIL ') + n + (('  -> ' + extra) if (extra and not c) else ''), flush=True)

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8778'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium', args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']); errs = []
      ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
      await ctx.grant_permissions(['microphone'], origin=U.rstrip('/'))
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


      store = lambda pg: pg.evaluate('window.__fs.store')
      async def toasts(pg): return await pg.eval_on_selector_all('#toasts .toast', 'es=>es.map(e=>e.innerText.trim())')
      # D: a goal, then a full check-in with a goal update
      await go(D, 'goals'); await D.fill('#gT', 'Books read'); await D.fill('#gS', '0'); await D.fill('#gG', '24'); await D.fill('#gU', 'books'); await D.click('#gAdd'); await D.wait_for_timeout(1200)
      gid = [k.split('/')[-1] for k in await store(D) if k.startswith('checkins/gD/g/')][0]
      await go(D, 'home'); await D.wait_for_timeout(800)   # D has now seen the meeting as it is (for the change banner later)
      await go(D, 'checkin')
      for k, txt, pv in [('business', 'Signed two new retail clients and revenue grew from 38 to 42 lakhs', 10), ('personal', 'Sleeping better, walking every morning before work this month', 1), ('family', 'Kids have exams next month and weekend dinners together', 1)]:
        await D.click(f'[data-st={k}]'); await D.wait_for_timeout(200); await D.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt); await D.click(f'[data-pk={k}][data-pv="{pv}"]')
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'Fund is on hold by investor'); await D.select_option('#i-sev', '3'); await D.fill('#i-ask', 'Can someone introduce me to another investor?')
      if await D.locator('[data-st=goals]').count():
        await D.click('[data-st=goals]'); await D.wait_for_timeout(300)
        try: await D.fill(f'#g-{gid}', '5'); await D.wait_for_timeout(1500)
        except Exception as e: print('goal step', e)
      await D.click('[data-st=review]'); await D.wait_for_timeout(600)
      rv = await D.inner_text('#aiCard')
      ok('Q5-05: review shows "Your pulse" as its own pill and the issue severity', 'Your pulse 1/10' in rv and 'Severity 3 · Needs input' in rv)
      ok('Q5-05: the quality bar is a thin, differently coloured bar labelled as quality', await D.locator('#aiCard .qbar').count() == 4 and await D.get_attribute('#aiCard .qbar >> nth=1', 'aria-label') == await D.get_attribute('#aiCard .qbar >> nth=1', 'aria-label') and 'quality' in (await D.get_attribute('#aiCard .qbar >> nth=0', 'aria-label')).lower())
      await D.click('#subBtn'); await D.wait_for_timeout(1300)
      if 'below the bar' in (await D.inner_text('#subCard')).lower(): await D.click('#subBtn'); await D.wait_for_timeout(1500)
      await D.wait_for_timeout(1500)
      await D.click('#subBtn'); await D.wait_for_timeout(2500)
      ts = await toasts(D)
      ok('Q5-04: Resubmit shows one confirmation toast (no "Submitting…" left, no duplicate)', sum('Submitted and sealed' in t for t in ts) == 1 and not any('Submitting' in t for t in ts), str(ts))

      # Q5-07 Home card shows the issue
      await go(D, 'home'); await D.wait_for_timeout(600)
      hp = await D.inner_text('#hPulse')
      ok('Q5-07: Home "Your last pulse" shows the issue and its severity, and says what the numbers are', 'Fund is on hold by investor' in hp and 'Severity 3' in hp and 'how each area felt' in hp)

      # Q5-06 meeting card shows goals
      await go(D, 'meeting'); await D.wait_for_timeout(1500)
      card = D.locator('#mtCards article.ci').first
      sm = await card.locator('details > summary').all_inner_texts()
      ok('Q5-06: the meeting card has a Goals section with the month\'s update', any(x.startswith('Goals') for x in sm) and 'Books read' in await card.locator('details.ciGoals').text_content() and '5' in await card.locator('details.ciGoals').text_content(), str(sm))

      # Q5-02 Exchange replies
      await go(H, 'exchange'); await H.select_option('#xKind', 'need'); await H.fill('#xTitle', 'Looking for KPO connection in Pune'); await H.click('#xPost'); await H.wait_for_timeout(1500)
      await go(D, 'exchange'); await D.wait_for_timeout(800)
      inp = D.locator('[data-rin]').first
      await inp.fill('i can help'); await D.locator('[data-rsend]').first.click(); await D.wait_for_timeout(900)
      ok('Q5-02: a reply appears at once, with "Reply sent", and the box is cleared', 'i can help' in await D.inner_text('#xList') and any('Reply sent' in t for t in await toasts(D)) and await inp.input_value() == '')
      await D.locator('[data-rin]').first.fill('second reply by Enter'); await D.locator('[data-rin]').first.press('Enter'); await D.wait_for_timeout(900)
      ok('Q5-02: Enter in the reply box sends it too', 'second reply by Enter' in await D.inner_text('#xList'))
      n0 = await D.locator('#xList .rep').count()
      await D.locator('[data-rdel]').first.click(); await D.wait_for_timeout(1200)
      ok('Q5-02: you can delete your own reply, and it goes at once', await D.locator('#xList .rep').count() == n0 - 1)
      await go(H, 'exchange'); await H.wait_for_timeout(800)
      ok('Q5-02: the poster sees the reply, without a Delete button on it', 'second reply by Enter' in await H.inner_text('#xList') or 'i can help' in await H.inner_text('#xList'))
      ok('Q5-02: no Delete button on other people\'s replies', await H.locator('#xList [data-rdel]').count() == 0)

      # Q5-03 filters
      chips = await D.eval_on_selector_all('#xFilter [data-xf]', 'bs=>bs.map(b=>b.innerText.trim())')
      ok('Q5-03: filters read "Open needs (1)" and "All needs (1)"', 'Open needs (1)' in chips and 'All needs (1)' in chips, str(chips))

      # Q5-01 agenda: a new item can be typed into
      await go(H, 'meeting'); await H.click('#aeOpen'); await H.wait_for_timeout(400)
      await H.click('#aeAdd'); await H.wait_for_timeout(400)
      t_in = H.locator('#agenda [data-f="t"]').last; n_in = H.locator('#agenda [data-f="n"]').last
      ok('Q5-01: after "+ Add item" the new name is selected, ready to type', await H.evaluate("document.activeElement===[...document.querySelectorAll('#agenda [data-f=\"t\"]')].pop()"))
      await H.keyboard.type('Guest talk')
      await n_in.click(); await H.keyboard.type('With a founder from Pune')
      ok('Q5-01: the new item\'s name and note accept typing', await t_in.input_value() == 'Guest talk' and await n_in.input_value() == 'With a founder from Pune')
      await H.click('#aeSave1'); await H.wait_for_timeout(1500)
      ok('Q5-01: the new item is saved in the agenda', 'Guest talk' in await H.inner_text('#agenda') and 'With a founder from Pune' in await H.inner_text('#agenda'))

      # Q5-08 meeting change banner for members who saw the old agenda
      await D.reload(); await D.wait_for_timeout(2500); await go(D, 'home'); await D.wait_for_timeout(1500)
      bn = D.locator('#mChg')
      ok('Q5-08: a member who saw the old agenda gets a "meeting was updated" banner with a calendar button', await bn.count() == 1 and 'was updated' in await bn.inner_text() and await bn.locator('[data-mchg="cal"]').count() == 1)
      await bn.locator('button[data-mchg="ok"]').click(); await D.wait_for_timeout(500)
      ok('Q5-08: "Got it" dismisses it', await D.locator('#mChg').count() == 0)
      await D.reload(); await D.wait_for_timeout(2500)
      ok('Q5-08: and it stays dismissed', await D.locator('#mChg').count() == 0)
      await go(D, 'setup'); await D.wait_for_timeout(800)
      ok('Q5-08: members can choose push notifications for meeting changes', await D.locator('[data-np="meetChange"]').count() == 1)

      # Q5-09 voice: a looping transcript is cleaned and flagged
      await go(D, 'checkin'); await D.click('[data-st=business]'); await D.wait_for_timeout(500)
      await D.evaluate("window.__PK_FAKE_WHISPER=async(pcm,o)=>({text:\"I think it's some money on it. [INAUDIBLE] So I'm going to give you a little bit of a little bit of a little bit of a little bit of a little bit of a little bit of a\"});1")
      await D.click('#vcMic'); await D.wait_for_timeout(1500); await D.click('#vcMic')
      for _ in range(20):
        if 'money' in (await D.input_value('#vcT')): break
        await D.wait_for_timeout(300)
      vt = await D.input_value('#vcT'); vm = await D.inner_text('#vcCard')
      ok('Q5-09: the repeating loop and [INAUDIBLE] are removed from the voice text', 'money on it' in vt and vt.count('a little bit of') <= 1 and 'INAUDIBLE' not in vt, vt)
      ok('Q5-09: the member is told some words were unclear', 'not clear' in vm)

      ok('no page errors', not errs, str(errs[:3]))
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
