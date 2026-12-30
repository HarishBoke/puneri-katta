# Screens for the public How it works page, taken from the test build (fake Firebase, sample people only).
# Run after build/build.sh; writes public/how-it-works/img and .fbtest/how-it-works/img.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8772/'
P = open(os.path.join(HERE, 'test_passphrase.txt')).read().strip()   # made-up test value
OUTS = [os.path.join(ROOT, 'public', 'how-it-works', 'img'), os.path.join(ROOT, '.fbtest', 'how-it-works', 'img')]
for o in OUTS: os.makedirs(o, exist_ok=True)
# screenshot name -> image name used by build/static/how-it-works/index.html
KEEP = {'01-signin': 's01-signin', '02-invite': 's02-invite', '03-passphrase': 's03-passphrase', '04-join': 's04-join', '05-approve': 's05-approve',
  '08-voice': 's08-voice', '10-sorted': 's10-sorted', '14c-goal-saved': 's14c-goal-saved', '15c-ex-posted': 's15c-ex-posted', '17-remind-on': 's17-remind-on',
  'a-fees': 'n-a-fees', 'b-home': 'n-b-home', 'c2-biz-point': 'n-c2-biz-point', 'c3-biz-feel': 'n-c3-biz-feel', 'c6-issue': 'n-c6-issue', 'c7-review': 'n-c7-review',
  'c9-sealed': 'n2-c9-sealed', 'd1-meeting': 'n2-d1-meeting', 'd2-agenda': 'n-d2-agenda', 'e2-att-ticked': 'n-e2-att-ticked', 'f1-fund': 'n-f1-fund',
  'f2-fund-more': 'n-f2-fund-more', 'g1-venue': 'n-g1-venue', 'i1-perm': 'n-i1-perm', 'i2-perm-more': 'n-i2-perm-more'}
from PIL import Image
def save(png, name):
  im = Image.open(png).convert('RGB').resize((390, 844), Image.LANCZOS)
  for o in OUTS: im.save(os.path.join(o, name + '.webp'), 'WEBP', quality=88, method=6)

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8772'], cwd=os.path.join(ROOT, '.fbtest'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium', args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
      ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
      await ctx.grant_permissions(['notifications', 'microphone'], origin=U.rstrip('/'))
      async def person(email, uid, name):
        pg = await ctx.new_page()
        await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        await pg.add_init_script("addEventListener('DOMContentLoaded',()=>{new MutationObserver(()=>{if(!window.__autoYes)return;const b=document.querySelector('.mdl [data-m=\"1\"]');if(b&&!b.dataset.ac){b.dataset.ac=1;setTimeout(()=>b.click(),40)}}).observe(document.body,{childList:true,subtree:true})})")
        await pg.add_init_script(f"window.__fakeUser={json.dumps({'email': email, 'uid': uid, 'name': name})}")
        return pg
      async def shot(pg, name, sel=None, tap=None):
        await pg.wait_for_timeout(500)
        if sel:
          try: await pg.locator(sel).first.scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
          except Exception as e: print('noscroll', name, e)
        if name not in KEEP: return
        # no real email address on a public page (the test owner's address is the real superadmin's)
        await pg.evaluate("()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){if(/@gmail\\.com/.test(n.nodeValue))n.nodeValue=n.nodeValue.replace(/[\\w.]+@gmail\\.com/g,'')}document.querySelectorAll('input').forEach(i=>{if(/@gmail\\.com/.test(i.value))i.value=''})}")
        tmp = os.path.join(OUTS[0], '_shot.png'); await pg.screenshot(path=tmp); save(tmp, KEEP[name]); os.remove(tmp); print('shot', name)
      async def google(pg):
        await pg.wait_for_selector('#fbGoogle', timeout=8000); await pg.click('#fbGoogle'); await pg.wait_for_timeout(1200)
      async def upwait(pg):
        for _ in range(5):
          try: await pg.wait_for_selector('#up', timeout=4000); return True
          except Exception: await pg.reload(); await pg.wait_for_timeout(1500)
        return False
      async def group_tab(pg):
        await pg.goto(U + '#guide'); await pg.goto(U + '#setup'); await pg.wait_for_timeout(1300)
        if await pg.is_visible('#sTabs'): await pg.click('#sTabs [data-st="grp"]'); await pg.wait_for_timeout(300)

      H = await person('harish.ivision@gmail.com', 'gH', 'Harish Boke'); await H.goto(U)
      await H.wait_for_selector('#fbGoogle', timeout=8000); await shot(H, '01-signin', tap=['#fbGoogle'])
      await google(H)
      await H.wait_for_selector('#np1', timeout=8000); await H.fill('#np1', P); await H.fill('#np2', P); await H.click('#npSave'); await H.wait_for_timeout(1500)
      await H.evaluate('window.__autoYes=true')
      await H.goto(U + '#setup'); await H.wait_for_timeout(1000); await H.fill('#pName', 'Harish Boke'); await H.click('#joinBtn'); await H.wait_for_timeout(600)
      await group_tab(H); await H.click('[data-approve="gH"]'); await H.wait_for_timeout(1000)
      await group_tab(H); await H.fill('#c-time', '15:00')
      for sel,v in [('#c-fm','1000'),('#c-fl','200'),('#c-fx','500'),('#c-flc','200')]:
        try: await H.fill(sel, v)
        except Exception as e: print('fee', sel, e)
      await shot(H, 'a-fees', '#c-fm'); await H.click('#cSave'); await H.wait_for_timeout(1000)
      # invite the sample member
      await group_tab(H); await H.fill('#iNm', 'Demo Member'); await H.fill('#iEm', 'demo.member@example.com'); await H.click('#iGo'); await H.wait_for_timeout(900)
      await shot(H, '02-invite', '#iOut', tap=['#iGo'])
      # member signs in
      D = await person('demo.member@example.com', 'gD', 'Demo Member'); await D.goto(U); await google(D)
      await D.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('tgpass:')).forEach(k=>localStorage.removeItem(k))"); await D.reload(); await D.wait_for_timeout(1500)
      if await upwait(D):
        await D.fill('#up', 'sample text here'); await shot(D, '03-passphrase', tap=['#upGo'])
        await D.fill('#up', P); await D.click('#upGo'); await D.wait_for_timeout(1500)
      await D.evaluate('window.__autoYes=true')
      await D.goto(U + '#setup'); await D.wait_for_timeout(1200); await D.fill('#pName', 'Demo Member'); await shot(D, '04-join', '#joinBtn', tap=['#joinBtn'])
      await D.click('#joinBtn'); await D.wait_for_timeout(900)
      await group_tab(H); await H.wait_for_selector('[data-approve="gD"]', timeout=8000); await shot(H, '05-approve', '[data-approve="gD"]', tap=['[data-approve=\"gD\"]'])
      await H.click('[data-approve="gD"]'); await H.wait_for_timeout(1200)
      # second sample members for roles
      for em, uid, nm, role in [('scribe.sample@example.com', 'gS', 'Sample Scribe', 'scribe'), ('finance.sample@example.com', 'gF', 'Sample Finance', 'finance')]:
        await group_tab(H); await H.fill('#iNm', nm); await H.fill('#iEm', em); await H.click('#iGo'); await H.wait_for_timeout(700)
        M = await person(em, uid, nm); await M.goto(U); await google(M); await M.evaluate('window.__autoYes=true')
        if await upwait(M): await M.fill('#up', P); await M.uncheck('#upRem'); await M.click('#upGo'); await M.wait_for_timeout(1500)
        await M.goto(U + '#setup'); await M.wait_for_timeout(1000); await M.fill('#pName', nm); await M.click('#joinBtn'); await M.wait_for_timeout(700); await M.close()
        await group_tab(H); await H.wait_for_selector(f'[data-approve="{uid}"]', timeout=8000); await H.click(f'[data-approve="{uid}"]'); await H.wait_for_timeout(1200)
        await group_tab(H); await H.select_option(f'[data-role="{uid}"]', role); await H.wait_for_timeout(1000)
      await group_tab(H); await shot(H, '06-roles', '[data-role="gS"]', tap=['[data-role=\"gS\"]'])

      # voice check-in
      await D.goto(U + '#checkin'); await D.wait_for_timeout(1500)
      await D.evaluate("window.__PK_FAKE_WHISPER=async(pcm,o)=>({text:'Business was good, revenue 42 lakhs up from 38 last month. Personally I am sleeping badly and feeling stressed. Family is fine, the kids have exams. I need advice on hiring a sales head.'});1")
      await shot(D, '08-voice', '#vcCard', tap=['#vcMic'])
      await D.click('#vcMic'); await D.wait_for_timeout(1800); await D.click('#vcMic')
      for _ in range(20):
        if 'revenue' in (await D.input_value('#vcT')): break
        await D.wait_for_timeout(300)
      await shot(D, '09-voice-text', '#vcCard', tap=['#vcSort'])
      await D.click('#vcSort'); await D.wait_for_timeout(2500); await shot(D, '10-sorted', '#vcMsg')
      # goals, exchange
      await D.goto(U + '#goals'); await D.wait_for_timeout(1500); await shot(D, '14-goals')
      await D.fill('#gT', 'Annual revenue'); await D.wait_for_timeout(200)
      for sel, v in [('#gS','4'), ('#gG','6'), ('#gU','Cr')]:
        try: await D.fill(sel, v)
        except Exception as e: print('goal field', sel, e)
      await shot(D, '14b-goal-form', '#gAdd', tap=['#gAdd']); await D.click('#gAdd'); await D.wait_for_timeout(1200); await shot(D, '14c-goal-saved')
      await D.goto(U + '#exchange'); await D.wait_for_timeout(1500); await shot(D, '15-exchange')
      await D.select_option('#xKind', 'need'); await D.fill('#xTitle', 'Looking for a GST consultant in Pune')
      try: await D.fill('#xDet', 'Small team, monthly filings. Any trusted names?')
      except Exception as e: print('xDet', e)
      await shot(D, '15b-ex-form', '#xPost', tap=['#xPost']); await D.click('#xPost'); await D.wait_for_timeout(1500); await shot(D, '15c-ex-posted', '#xList')
      # reminders + sheet
      gis = "window.__PK_FAKE_GIS={initTokenClient:o=>({requestAccessToken:()=>setTimeout(()=>o.callback({access_token:'test-access-one',expires_in:3600}),20)})}"
      async def fake_sheets(route):
        rq = route.request; u = rq.url.split('/v4/spreadsheets', 1)[1]
        if rq.method == 'POST' and u == '': return await route.fulfill(json={'spreadsheetId': 'ss1', 'spreadsheetUrl': 'https://docs.google.com/spreadsheets/d/ss1'})
        return await route.fulfill(json={'spreadsheetId': 'ss1'})
      await D.route('https://sheets.googleapis.com/**', fake_sheets)
      await D.goto(U + '#guide'); await D.goto(U + '#setup'); await D.wait_for_timeout(1500)
      await shot(D, '16-remind-off', '#fbPushBox', tap=['#fbPushOn'])
      await D.click('#fbPushOn'); await D.wait_for_timeout(2000); await shot(D, '17-remind-on', '#fbPushBox')
      await D.evaluate(gis); await shot(D, '18-sheet-off', '#gsSync', tap=['#gsSync'])
      await D.click('#gsSync'); await D.wait_for_timeout(2500); await shot(D, '19-sheet-on', '#gsMsg')
      async def feel(pg, *names):
        for n in names:
          try: await pg.locator(f'button:visible:text-is("{n}")').first.click(timeout=3000); await pg.wait_for_timeout(250)
          except Exception as e: print('feel', n, str(e)[:80])
      # typed check-in
      await D.goto(U + '#guide'); await D.goto(U + '#home'); await D.wait_for_timeout(1500); await shot(D, 'b-home')
      await D.goto(U + '#checkin'); await D.wait_for_timeout(1500)
      await D.click('[data-st=business]'); await D.wait_for_timeout(500); await shot(D, 'c1-biz-empty', '#pts-business')
      await D.fill('[data-k=business][data-pi="0"][data-pf=t]', 'Signed two new retail clients; monthly revenue up')
      await D.fill('[data-k=business][data-pi="0"][data-pf=n]', '₹42L vs ₹38L')
      await D.select_option('[data-k=business][data-pi="0"][data-pf=i]', '1')
      await shot(D, 'c2-biz-point', '#pts-business')
      await feel(D, 'Happy', 'Proud', 'Confident')
      await shot(D, 'c3-biz-feel')
      await D.evaluate("window.scrollBy(0,500)"); await shot(D, 'c3b-biz-more')
      await D.click('[data-st=personal]'); await D.wait_for_timeout(500)
      await D.fill('[data-k=personal][data-pi="0"][data-pf=t]', 'Sleeping badly before the funding call')
      await D.select_option('[data-k=personal][data-pi="0"][data-pf=i]', '-1')
      await feel(D, 'Bad', 'Stressed', 'Overwhelmed'); await shot(D, 'c4-personal', '#pts-personal')
      await D.click('[data-st=family]'); await D.wait_for_timeout(500)
      await D.fill('[data-k=family][data-pi="0"][data-pf=t]', "Kids' exams next month; weekend dinners together")
      await shot(D, 'c5-family', '#pts-family')
      await D.click('[data-st=issue]'); await D.wait_for_timeout(500)
      await D.fill('#i-title', 'Hiring a sales head'); await D.select_option('#i-sev', '3'); await D.fill('#i-ask', 'Who has hired a sales head in the last year? I need a shortlist and a fair salary range.')
      await shot(D, 'c6-issue', '#i-ask')
      await D.click('[data-st=review]'); await D.wait_for_timeout(700); await shot(D, 'c7-review', '#aiCard')
      await D.evaluate("window.scrollBy(0,700)"); await shot(D, 'c7b-review-more')
      await D.click('#subBtn'); await D.wait_for_timeout(1300); await shot(D, 'c8-submit')
      if 'below the bar' in (await D.inner_text('#subCard')).lower(): await D.click('#subBtn'); await D.wait_for_timeout(1500)
      await shot(D, 'c9-sealed', '#subMsg')
      # meeting, attendance, venue, fines, fund (admin)
      await H.goto(U + '#guide'); await H.goto(U + '#meeting'); await H.wait_for_timeout(1800); await shot(H, 'd1-meeting')
      await H.evaluate("window.scrollBy(0,800)"); await shot(H, 'd2-agenda')
      await H.goto(U + '#discipline'); await H.wait_for_timeout(1500)
      await H.click('[data-dt="att"]'); await H.wait_for_timeout(700); await shot(H, 'e1-att')
      btns = H.locator('#attMain [data-ac]'); n = await btns.count(); print('att cells', n)
      for i in range(min(n, 16)):
        if i % 4 == 3: continue
        try: await btns.nth(i).click(timeout=2000); await H.wait_for_timeout(120)
        except Exception as e: print('cell', i, str(e)[:60])
      await H.click('#attMode [data-am="late"]'); await H.wait_for_timeout(300)
      try: await btns.nth(3).click(timeout=2000)
      except Exception as e: print('late', e)
      await H.click('#attMode [data-am="absent"]'); await H.wait_for_timeout(300)
      try: await btns.nth(7).click(timeout=2000)
      except Exception as e: print('miss', e)
      await shot(H, 'e2-att-ticked')
      try: await H.click('#attSave'); await H.wait_for_timeout(1200)
      except Exception as e: print('attsave', e)
      await shot(H, 'e3-att-saved')
      await H.click('[data-dt="fund"]'); await H.wait_for_timeout(900); await shot(H, 'f1-fund')
      await H.evaluate("window.scrollBy(0,700)"); await shot(H, 'f2-fund-more')
      await H.click('[data-dt="venue"]'); await H.wait_for_timeout(900); await shot(H, 'g1-venue')
      try:
        await H.locator('[data-ved]').first.click(timeout=3000); await H.wait_for_timeout(700)
        await H.fill('#vVen', 'Sample café, Baner'); await shot(H, 'g2-venue-edit', '#vVen')
      except Exception as e: print('venue', e)
      await H.click('[data-dt="disc"]'); await H.wait_for_timeout(900); await shot(H, 'h1-disc')
      await group_tab(H); await shot(H, 'i1-perm', '[data-role="gF"]')
      await H.evaluate("window.scrollBy(0,900)"); await shot(H, 'i2-perm-more')
      # three plain screens drawn in the app's style: a phone notification, the meeting invite, the private Sheet
      X = await ctx.new_page(); await X.goto('file://' + os.path.abspath(os.path.join(ROOT, 'build', 'howto', 'extra.html'))); await X.wait_for_timeout(500)
      for sel, nm in [('#lock', 's16b-lock'), ('#inv', 's17b-invite'), ('#sh', 's19b-sheet')]:
        tmp = os.path.join(OUTS[0], '_shot.png'); await X.locator(sel).screenshot(path=tmp); save(tmp, nm); os.remove(tmp); print('shot', nm)
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
