# QA round 4: Harish's live testing (31 Dec), replayed on the test build.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8777/'
P = open(os.path.join(HERE, 'test_passphrase.txt')).read().strip()   # made-up test value
res = []
def ok(n, c, extra=''): res.append(('PASS' if c else 'FAIL', n)); print(('PASS ' if c else 'FAIL ') + n + (('  -> ' + extra) if (extra and not c) else ''), flush=True)

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8777'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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


      async def ferr(pg): return ' '.join(await pg.eval_on_selector_all('.ferr', 'es=>es.filter(e=>e.offsetParent).map(e=>e.innerText.trim())'))
      # D checks in (for Who's in, Year in review)
      await go(D, 'checkin')
      for k, txt in [('business', 'Signed two new retail clients and revenue grew from 38 to 42 lakhs'), ('personal', 'Sleeping better, walking every morning before work this month'), ('family', 'Kids have exams next month and weekend dinners together')]:
        await D.click(f'[data-st={k}]'); await D.wait_for_timeout(200); await D.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt)
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'Hiring a sales head'); await D.select_option('#i-sev', '3'); await D.fill('#i-ask', 'Who has hired one recently?')
      await D.click('[data-st=review]'); await D.wait_for_timeout(500); await D.click('#subBtn'); await D.wait_for_timeout(1200)
      if 'below the bar' in (await D.inner_text('#subCard')).lower(): await D.click('#subBtn'); await D.wait_for_timeout(1500)

      # Q4-01 typing in the invite form survives a refresh caused by new data
      await group_tab(H)
      await H.fill('#iNm', 'Aaditya Das'); await H.fill('#iEm', 'aaditya.das@example.com'); await H.focus('#iEm')
      await go(D, 'setup'); await D.fill('#pName', 'Demo Member Renamed'); await D.click('#pSave'); await D.wait_for_timeout(2500)
      await H.wait_for_timeout(1500)
      ok('Q4-01: invite name and email stay while the page refreshes with new data', await H.input_value('#iNm') == 'Aaditya Das' and await H.input_value('#iEm') == 'aaditya.das@example.com')
      await H.fill('#c-name', 'Puneri Katta Test'); await D.fill('#pName', 'Demo Member'); await D.click('#pSave'); await D.wait_for_timeout(2500)
      ok('Q4-01: an unsaved group setting stays too', await H.input_value('#c-name') == 'Puneri Katta Test')
      await H.fill('#c-name', 'Puneri Katta')

      # Q4-02 invite email options
      await H.click('#iGo'); await H.wait_for_timeout(1200)
      g = H.locator('#iOut a', has_text='Open in Gmail')
      href = await g.get_attribute('href') if await g.count() else ''
      ok('Q4-02: invite offers Open in Gmail, addressed to the invitee with subject and body', href.startswith('https://mail.google.com/mail/?view=cm') and 'aaditya.das%40example.com' in href and '&su=' in href and '&body=' in href)
      ok('Q4-02: and still offers Copy, and Open my mail app', await H.locator('#iCopy').count() == 1 and await H.locator('#iOut a', has_text='Open my mail app').count() == 1)

      # Q4-03 calendar: no switch that does nothing
      await group_tab(H)
      ok('Q4-03: the do-nothing "Send calendar invites" switch is gone, with a plain explanation instead', await H.locator('#c-cal').count() == 0 and 'Add to my calendar' in await H.inner_text('#cfgForm') and 'Not synced yet' not in await H.inner_text('#cfgForm'))
      await H.click('#cSave'); await H.wait_for_timeout(900)
      ok('Q4-03: group settings still save', not await ferr(H))

      # Q4-04 fund: a payment counts towards the chosen period
      await go(H, 'discipline'); await H.click('[data-dt="fund"]'); await H.wait_for_timeout(600)
      cur = await H.evaluate("document.querySelector('#dueQ')?.value")
      ok('Q4-04: the fund form has "Counts towards", defaulting to the period shown', await H.locator('#lQ').count() == 1 and await H.input_value('#lQ') == cur)
      await H.select_option('#lWho', 'gD'); await H.fill('#lAmt', '1000'); await H.fill('#lDate', '2026-01-01'); await H.fill('#lNote', 'Darshan style entry')
      await H.click('#lAdd'); await H.wait_for_timeout(1500)
      row = await H.locator('.duel .dr', has_text='Demo Member').first.inner_text()
      ok(f'Q4-04: paid with an old date but counted towards {cur}: the dues show it', 'paid ₹1,000' in row, row.replace('\n', ' '))
      await H.click('[data-k="expense"]'); await H.wait_for_timeout(200)
      ok('Q4-04: "Counts towards" is hidden for money out', not await H.locator('#lQ').is_visible())

      # Q4-05 grey dot
      await go(H, 'home')
      col = await H.evaluate("(()=>{const sp=[...document.querySelectorAll('#hWho .who span')].find(s=>!s.classList.contains('on')&&!s.classList.contains('lt'));return sp?getComputedStyle(sp.querySelector('i')).backgroundColor:''})()")
      ok('Q4-05: the "not yet" dot is a clear grey', col == 'rgb(140, 129, 120)', col)

      # Q4-06 group sub-tabs on a phone
      await H.set_viewport_size({'width': 390, 'height': 844}); await go(H, 'people')
      fit = await H.evaluate("[...document.querySelectorAll('#v-people .gsub a')].every(a=>{const r=a.getBoundingClientRect();return r.right<=innerWidth+1&&r.left>=-1})")
      ok('Q4-06: every Group tab, including "About Puneri Katta", is fully on a phone screen', fit)
      await H.set_viewport_size({'width': 1280, 'height': 900})

      # Q4-07 meeting notes keep the whole summary
      await go(H, 'meeting'); await H.click('#nOpen'); await H.wait_for_timeout(300)
      raw = '# Trust Group Monthly Meeting Notes\n' + '\n'.join(f'{i}. Member Check-ins section {i}: each member shared their current business situation, important updates and asks.' for i in range(1, 25)) + '\nLAST LINE OF THE NOTES'
      await H.fill('#nRaw', raw); await H.click('#nExtract'); await H.wait_for_timeout(1200)
      ok('Q4-07: the summary box holds the full pasted notes (not cut at 600 characters)', 'LAST LINE OF THE NOTES' in await H.input_value('#nSum'))
      await H.click('#nSave'); await H.wait_for_timeout(1500)
      ok('Q4-07: the saved notes show to the end', 'LAST LINE OF THE NOTES' in await H.inner_text('#notesCard'))

      # Q4-08 year in review
      await go(D, 'goals'); await D.click('#yrBtn'); await D.wait_for_timeout(800)
      t = await D.input_value('#yrTxt') if await D.locator('#yrTxt').count() else ''
      ok('Q4-08: Year in review gives a ready-to-paste prompt with your own check-ins', 'year in review' in t and 'revenue grew from 38 to 42 lakhs' in t and 'Business: pulse' in t)
      ok('Q4-08: no "Needs Claude access" message; a Copy for Claude button instead', 'Needs Claude access' not in await D.inner_text('#v-goals') and (await D.inner_text('#yrCopy')) == 'Copy for Claude')

      ok('no page errors', not errs, str(errs[:3]))
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
