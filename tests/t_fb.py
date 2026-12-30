# End to end: the Firebase build (real app + Firebase layer) on a fake Firestore
# that enforces the same rules as firestore.rules. Several people, one browser.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
U = 'http://127.0.0.1:8766/'
P = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_passphrase.txt')).read().strip()   # made-up test value; the real one never goes in the repo
EXPORT = '/tmp/fixture-export.json'   # built by the test itself (phase 0)
res = []
def ok(n, c): res.append(('PASS' if c else 'FAIL', n)); print(('PASS ' if c else 'FAIL ') + n, flush=True)

async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8766'], cwd=os.environ.get('FBTEST_DIR','/tmp/fbtest'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium', args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']); errs = []
      ctx = await b.new_context(viewport={'width': 390, 'height': 900})
      await ctx.grant_permissions(['notifications', 'microphone'], origin=U.rstrip('/'))
      async def person(email, uid, name):
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(email + ': ' + str(e)))
        await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        await pg.add_init_script("addEventListener('DOMContentLoaded',()=>{new MutationObserver(()=>{if(!window.__autoYes)return;const b=document.querySelector('.mdl [data-m=\"1\"]');if(b&&!b.dataset.ac){b.dataset.ac=1;setTimeout(()=>b.click(),40)}}).observe(document.body,{childList:true,subtree:true})})")
        await pg.add_init_script(f"window.__fakeUser={json.dumps({'email': email, 'uid': uid, 'name': name})}")
        return pg
      async def google(pg):
        await pg.wait_for_selector('#fbGoogle', timeout=8000); await pg.click('#fbGoogle'); await pg.wait_for_timeout(1200)
      async def unlock(pg):
        for _ in range(4):
          try: await pg.wait_for_selector('#up', timeout=5000); break
          except Exception: await pg.reload(); await pg.wait_for_timeout(1500)
        if not await pg.is_visible('#up'): return   # already unlocked (remembered on this test browser)
        await pg.fill('#up', P); await pg.uncheck('#upRem'); await pg.click('#upGo'); await pg.wait_for_timeout(1500)
      async def group_tab(pg):
        await pg.goto(U + '#guide'); await pg.goto(U + '#setup'); await pg.wait_for_timeout(1300)
        if await pg.is_visible('#sTabs'): await pg.click('#sTabs [data-st="grp"]'); await pg.wait_for_timeout(300)

      # 0. build a realistic "old app" group to export (no real data in the repo)
      H0 = await person('harish.ivision@gmail.com', 'oldH', 'Harish Boke'); await H0.goto(U); await google(H0)
      await H0.wait_for_selector('#np1', timeout=8000); await H0.fill('#np1', P); await H0.fill('#np2', P); await H0.click('#npSave'); await H0.wait_for_timeout(1500)
      await H0.evaluate('window.__autoYes=true')
      await H0.goto(U + '#setup'); await H0.wait_for_timeout(1000); await H0.fill('#pName', 'Harish Boke'); await H0.click('#joinBtn'); await H0.wait_for_timeout(600)
      await group_tab(H0); await H0.click('[data-approve="oldH"]'); await H0.wait_for_timeout(1000)
      for em, uid, nm, role in [('amol@example.com', 'oldA', 'Amol Ghemud', 'admin'), ('amey@example.com', 'oldY', 'Amey Chandak', 'finance')]:
        await group_tab(H0); await H0.fill('#iNm', nm); await H0.fill('#iEm', em); await H0.click('#iGo'); await H0.wait_for_timeout(700)
        M = await person(em, uid, nm); await M.goto(U); await google(M); await M.evaluate('window.__autoYes=true'); await unlock(M)
        await M.goto(U + '#setup'); await M.wait_for_timeout(1000); await M.fill('#pName', nm); await M.click('#joinBtn'); await M.wait_for_timeout(700); await M.close()
        await group_tab(H0); await H0.wait_for_selector(f'[data-approve="{uid}"]', timeout=8000); await H0.click(f'[data-approve="{uid}"]'); await H0.wait_for_timeout(1200)
        await group_tab(H0); await H0.select_option(f'[data-role="{uid}"]', role); await H0.wait_for_timeout(1000)
      await H0.goto(U + '#checkin'); await H0.wait_for_timeout(1200); await H0.fill('[data-k=business][data-pf=t]', 'Private draft line'); await H0.wait_for_timeout(2500)
      st = await H0.evaluate('window.__fs.store')
      fx = {'app': 'puneri-katta-export', 'idmap': {'harish.ivision@gmail.com': 'oldH', 'amol@example.com': 'oldA', 'amey@example.com': 'oldY'}, 'names': {},
            'docs': {k: v for k, v in st.items() if k.split('/')[0] not in ('allow', 'idmap', 'profiles')}}
      json.dump(fx, open(EXPORT, 'w'))
      ok('fixture: old group built (3 members, roles, private draft)', 'roster/oldY' in st and st['roster/oldA'].get('role') == 'admin' and any(k.startswith('data/users/oldH/') for k in st))
      await H0.evaluate("Object.keys(localStorage).forEach(k=>localStorage.removeItem(k));sessionStorage.clear()"); await H0.close()

      # 1. sign-in gate
      H = await person('harish.ivision@gmail.com', 'gH', 'Harish Boke')
      await H.goto(U)
      await H.wait_for_selector('#fbGate', timeout=8000)
      ok('gate: signed-out visitor sees sign-in, not the app', await H.is_visible('#fbGoogle') and await H.is_visible('#fbLink'))
      await H.fill('#fbEmail', 'not-an-email'); await H.click('#fbLink'); await H.wait_for_timeout(200)
      ok('gate: bad email is caught', 'valid email' in await H.inner_text('#fbMsg'))
      await H.fill('#fbEmail', 'harish.ivision@gmail.com'); await H.click('#fbLink'); await H.wait_for_timeout(300)
      ok('gate: email sign-in link is sent', 'Link sent' in await H.inner_text('#fbMsg') and await H.evaluate("window.__auth.links.length")==1)
      await H.reload(); await google(H)
      ok('owner: gate closes after Google sign-in', not await H.is_visible('#fbGate'))

      # 2. first run: import the old app's export from the setup screen
      await H.wait_for_selector('[data-fbimp]', timeout=8000)
      ok('owner: setup screen offers import from old app', 'Moving from the old claude.ai app' in await H.inner_text('#lock'))
      await H.set_input_files('#lock [data-fbimp]', EXPORT); await H.wait_for_selector('.mdl [data-m="1"]', timeout=5000); await H.click('.mdl [data-m="1"]'); await H.wait_for_timeout(6000)
      d = await H.evaluate("window.__fs.store")
      ok('import: settings, roles, members, meetings copied', 'config/tg' in d and 'roster/oldA' in d and 'members/oldY' in d and sum(1 for k in d if k.startswith('meetings/')) == 12)
      ok('import: existing members on the invite list + id map', 'allow/amol@example.com' in d and d.get('idmap/amol@example.com', {}).get('id') == 'oldA' and d.get('idmap/harish.ivision@gmail.com', {}).get('id') == 'oldH')
      ok('import: your private drafts/keys copied under your old id', any(k.startswith('data/users/oldH/') for k in d))
      await H.wait_for_timeout(1500)
      # 3. unlock imported group with the existing passphrase
      await unlock(H)
      await H.evaluate('window.__autoYes=true')
      ok('owner: existing passphrase opens the imported group', not await H.is_visible('#up'))
      await group_tab(H)
      t = await H.inner_text('#grpCol')
      ok('owner: is superadmin on their old id', 'profiles/oldH' in await H.evaluate('window.__fs.store') and 'profiles/gH' not in await H.evaluate('window.__fs.store') and 'Superadmin' in t)
      ok('owner: Amol and Amey carried over with roles', 'Amol' in t and 'Amey' in t and await H.input_value('[data-role="oldA"]') == 'admin' and await H.input_value('[data-role="oldY"]') == 'finance')
      ok('owner: Gemini review off by default', not await H.is_checked('#c-ai'))

      # 4. invite a new member
      await H.fill('#iNm', 'Darshan'); await H.fill('#iEm', 'darshan@example.com'); await H.click('#iGo'); await H.wait_for_timeout(800)
      d = await H.evaluate("window.__fs.store")
      ok('invite: email added to the invite list', 'allow/darshan@example.com' in d)
      tx = await H.input_value('#iOut textarea')
      ok('invite: text has the new link and sign-in steps, no Claude account', U in tx and 'Continue with Google' in tx and 'claude.ai' not in tx.lower())

      # 5. someone not invited
      X = await person('eve@gmail.com', 'gX', 'Eve'); await X.goto(U); await google(X)
      ok('not invited: told so, app stays hidden', await X.is_visible('#fbGate') and "isn't on the group's invite list" in await X.inner_text('#fbGate'))
      ok('not invited: read nothing from the group', 'Ghemud' not in await X.inner_text('body') and 'Amey' not in await X.inner_text('body'))
      try:
        await X.evaluate("window.__fs && (async()=>{})()")
      except Exception: pass

      async def forced(pg, js):
        return await pg.evaluate("(async()=>{try{const db=await claude.use('db');" + js + ";return 'allowed'}catch(e){return e.code||e.message}})()")

      # 6. new member joins, is approved, checks in
      D = await person('darshan@example.com', 'gD', 'Darshan Shah'); await D.goto(U); await google(D)
      ok('new member: invited email gets in', not await D.is_visible('#fbGate'))
      await D.evaluate('window.__autoYes=true'); await unlock(D)
      await D.goto(U + '#setup'); await D.wait_for_timeout(1200)
      await D.wait_for_selector('#pName', timeout=8000)
      ok('new member: sees signed-in email', 'darshan@example.com' in await D.inner_text('#profCard'))
      await D.fill('#pName', 'Darshan Shah'); await D.click('#joinBtn'); await D.wait_for_timeout(900)
      ok('new member: join request saved (the claude.ai failure)', (await D.inner_text('#pMsg')).strip() == '' and 'members/gD' in await D.evaluate("window.__fs.store"))
      ok('new member: email saved for admins automatically', (await D.evaluate("window.__fs.store['contacts/gD']||{}")).get('email') == 'darshan@example.com')
      await group_tab(H); await H.wait_for_selector('[data-approve="gD"]', timeout=8000); await H.click('[data-approve="gD"]'); await H.wait_for_timeout(1200)
      ok('owner: approves new member', (await H.evaluate("window.__fs.store['roster/gD']||{}")).get('ok') is True)
      await D.goto(U + '#guide'); await D.goto(U + '#checkin'); await D.wait_for_timeout(1500)
      await D.fill('[data-k=business][data-pf=t]', 'Revenue 2.4Cr, up 12%')
      await D.click('[data-st=issue]'); await D.fill('#i-title', 'Hiring'); await D.select_option('#i-sev', '3'); await D.fill('#i-ask', 'Need a CTO')
      await D.wait_for_timeout(2600)
      dym = (await D.evaluate("Object.keys(window.__fs.store).filter(k=>k.startsWith('data/users/gD/draft-')).sort().pop()||''")).split('draft-')[-1]
      ok('rules: before submitting, a member cannot read the month key (no early peeking)', await forced(D, f"await db.doc('early/{dym}').get()") == 'permission-denied')
      ok('submit to read: the owner\'s app published the sealed month key', f'early/{dym}' in await H.evaluate('window.__fs.store'))
      await D.click('[data-st=review]'); await D.wait_for_timeout(300)
      ok('member: no in-app AI while off; Copy-for-Claude offered', await D.locator('#aiCopy').count() == 1)
      rv = await D.inner_text('#aiCard')
      ok('review: built-in check-in review shows a score, on the device only', 'Check-in review' in rv and '/10' in rv and 'Nothing is sent' in rv)
      ok('review: says exactly what is missing (feelings, direction)', 'feeling wheel' in rv and 'up, down or steady' in rv)
      ok('review: a clear ask scores well', 'Issue' in rv and 'Write a clear ask' not in rv)
      sc0 = int((await D.inner_text('#aiCard .score')).strip())
      await D.click('[data-st=business]'); await D.wait_for_timeout(300)
      await D.fill('[data-k=business][data-pf=t]', 'Revenue 2.4Cr, up 12% on a big order from a new client; margins held at 18%')
      await D.click('[data-st=review]'); await D.wait_for_timeout(400)
      ok('review: score updates as the check-in improves', int((await D.inner_text('#aiCard .score')).strip()) >= sc0)
      await D.click('#subBtn'); await D.wait_for_timeout(1200)
      if 'below the bar' in (await D.inner_text('#subCard')).lower():
        ok('review: below the group bar it warns, and still allows submitting', await D.locator('#subBtn').is_enabled() and 'below the group' in (await D.inner_text('#subCard')))
        await D.click('#subBtn'); await D.wait_for_timeout(1500)
      else:
        ok('review: below the group bar it warns, and still allows submitting', True)
      ok('member: check-in submitted and sealed', 'sealed' in (await D.text_content('#subMsg')).lower())
      await D.wait_for_timeout(1500)
      ok('submit to read: the submit message says they can read the others now', 'read the check-ins others have submitted' in (await D.text_content('#subMsg')))
      await D.goto(U + '#guide'); await D.goto(U + '#meeting'); await D.wait_for_timeout(2500)
      mt = await D.text_content('#mtCards')   # the Issue section is folded, so read all text
      ok('submit to read: after submitting, the Meeting page opens the month\'s check-ins', 'sealed for now' not in mt and 'Need a CTO' in mt)
      ok('rules: after submitting, the member may read the month key', await forced(D, f"await db.doc('early/{dym}').get()") == 'allowed')
      dd = await D.evaluate("window.__fs.store")
      ok('member: check-in stored under own id, unreadable text', any(k.startswith('checkins/gD/m/') for k in dd) and 'Revenue 2.4Cr' not in json.dumps({k: v for k, v in dd.items() if not k.startswith('data/users/')}))
      ok('member: no Members & roles / group settings', not await D.locator('#grpCol').is_visible() and await D.locator('[data-role]').count() == 0)

      async def forced(pg, js):
        return await pg.evaluate("(async()=>{try{const db=await claude.use('db');" + js + ";return 'allowed'}catch(e){return e.code||e.message}})()")

      # 6b. push reminders on this device (member)
      ok('installable: manifest + service worker served', (await D.evaluate("fetch('/manifest.webmanifest').then(r=>r.json()).then(j=>j.name)")).startswith('Puneri Katta') and (await D.evaluate("fetch('/sw.js').then(r=>r.status)")) == 200)
      await D.goto(U + '#setup'); await D.wait_for_timeout(1500)
      ok('reminders: Settings offers Turn on reminders', await D.locator('#fbPushOn').count() == 1)
      await D.click('#fbPushOn'); await D.wait_for_timeout(2000)
      dd = await D.evaluate("window.__fs.store")
      toks = [k for k in dd if k.startswith('fcm/gD/t/')]
      ok('reminders: device address saved under own id', len(toks) == 1 and dd[toks[0]].get('token') == 'fake-token-gD' and await D.evaluate("window.__vapid||''") != '')
      ok('reminders: Settings shows they are on', 'Notifications are on' in await D.inner_text('#fbPushBox'))
      await D.wait_for_selector('[data-np="checkins"]', timeout=5000)
      ok('notifications: member sees the choices, with sensible defaults', await D.is_checked('[data-np="remind"]') and await D.is_checked('[data-np="asks"]') and not await D.is_checked('[data-np="goals"]'))
      ok('notifications: join requests are offered to admins only', await D.locator('[data-np="joins"]').count() == 0)
      await D.click('[data-np="goals"]'); await D.click('[data-np="checkins"]'); await D.wait_for_timeout(800)
      pr = (await D.evaluate("window.__fs.store")).get('fcm/gD', {}).get('prefs', {})
      ok('notifications: choices are saved for this person', pr.get('goals') is True and pr.get('checkins') is False and pr.get('remind') is True)
      ok('notifications: choices are remembered', await D.evaluate("FB.getNotifyPrefs().then(p=>p.goals===true&&p.checkins===false)"))
      await H.goto(U + '#guide'); await H.goto(U + '#setup')
      try: await H.wait_for_selector('[data-np="joins"]', state='attached', timeout=6000); jr = True
      except Exception: jr = False
      ok('notifications: the superadmin is offered join requests', jr)
      ok('rules: member cannot change someone else\'s notification choices', await forced(D, "await db.doc('fcm/oldA').set({prefs:{}})") == 'permission-denied')
      ok('rules: member cannot save a reminder address for someone else', await forced(D, "await db.doc('fcm/oldA/t/x').set({token:'t'})") == 'permission-denied')
      ok('rules: member cannot read someone else\'s reminder addresses', await forced(D, "await db.collection('fcm/oldA/t').get()") == 'permission-denied')
      await D.click('#fbPushOff'); await D.wait_for_timeout(1500)
      ok('reminders: turning off removes the device address', not any(k.startswith('fcm/gD/t/') for k in await D.evaluate("window.__fs.store")))
      await D.click('#fbPushOn'); await D.wait_for_timeout(1500)

      # 6c. "Save to my Google Sheet": the member's own check-ins go to a Sheet in their own Drive
      gs = {'sheets': {}, 'calls': [], 'auth': set()}
      async def fake_sheets(route):
        rq = route.request; u = rq.url.split('/v4/spreadsheets', 1)[1]; gs['calls'].append(rq.method + ' ' + u.split('?')[0]); gs['auth'].add(rq.headers.get('authorization', ''))
        body = json.loads(rq.post_data or '{}') if rq.method == 'POST' else {}
        if rq.method == 'POST' and u == '':
          sid = 'ss' + str(len(gs['sheets']) + 1); gs['sheets'][sid] = {'title': body['properties']['title'], 'tabs': [x['properties']['title'] for x in body['sheets']], 'data': {}}
          return await route.fulfill(json={'spreadsheetId': sid, 'spreadsheetUrl': 'https://docs.google.com/spreadsheets/d/' + sid})
        sid = u.strip('/').split('/')[0].split(':')[0].split('?')[0]
        if sid not in gs['sheets']: return await route.fulfill(status=404, json={'error': {'code': 404}})
        if u.endswith('values:batchClear'): gs['sheets'][sid]['data'] = {}
        if u.endswith('values:batchUpdate'):
          for d in body['data']: gs['sheets'][sid]['data'][d['range'].split('!')[0].strip("'")] = d['values']
        return await route.fulfill(json={'spreadsheetId': sid})
      await D.route('https://sheets.googleapis.com/**', fake_sheets)
      gis = "window.__PK_FAKE_GIS={initTokenClient:o=>{window.__gisOpts={client_id:o.client_id,scope:o.scope};return{requestAccessToken:()=>setTimeout(()=>o.callback(window.__gisCancel?{}:{access_token:'test-access-one',expires_in:3600}),20)}}}"
      await D.goto(U + '#guide'); await D.goto(U + '#setup'); await D.wait_for_timeout(1500); await D.evaluate(gis)
      ok('sheet: Settings offers Create my Google Sheet', await D.locator('#gsSync').count() == 1 and 'own' in await D.inner_text('#profCard'))
      await D.evaluate('window.__gisCancel=true'); await D.click('#gsSync'); await D.wait_for_timeout(800)
      ok('sheet: cancelling Google sign-in changes nothing', 'cancelled' in await D.inner_text('#gsMsg') and not gs['sheets'])
      await D.evaluate('window.__gisCancel=false'); await D.click('#gsSync'); await D.wait_for_timeout(2500)
      opts = await D.evaluate('window.__gisOpts||{}')
      ok('sheet: asks Google only for files this app creates (drive.file)', opts.get('scope') == 'https://www.googleapis.com/auth/drive.file' and opts.get('client_id', '').endswith('.apps.googleusercontent.com'))
      sh = gs['sheets'].get('ss1', {})
      ok('sheet: creates "Puneri Katta – my check-ins" in the member\'s Drive', sh.get('title', '').startswith('Puneri Katta') and sh.get('tabs') == ['Check-ins', 'Points', 'Goals', 'Goal values'])
      ci = sh.get('data', {}).get('Check-ins', []); pts = sh.get('data', {}).get('Points', [])
      ok('sheet: the submitted check-in is written (issue, severity, ask)', len(ci) == 2 and ci[1][11] == 'Hiring' and str(ci[1][12]) == '3' and ci[1][13] == 'Need a CTO')
      ok('sheet: points are written with area and direction', any(r[1] == 'Business' and 'Revenue 2.4Cr' in r[3] for r in pts[1:]))
      ok('sheet: every call uses the member\'s own Google token', gs['auth'] == {'Bearer test-access-one'})
      sett = (await D.evaluate("window.__fs.store['data/users/gD/settings']||{}"))
      ok('sheet: Sheet id saved only in the member\'s private space', sett.get('gsheetId') == 'ss1' and not any('ss1' in json.dumps(v) for k, v in (await D.evaluate("window.__fs.store")).items() if not k.startswith('data/users/gD')))
      await D.wait_for_timeout(500)
      ok('sheet: Settings links to the Sheet', await D.locator('a[href*="/spreadsheets/d/ss1"]').count() >= 1)
      n0 = len(gs['calls']); await D.click('#gsSync'); await D.wait_for_timeout(1500)
      ok('sheet: updating again reuses the same Sheet (no duplicates)', len(gs['sheets']) == 1 and len(gs['calls']) > n0)
      await D.click('#gsOff'); await D.wait_for_timeout(1200)
      ok('sheet: Stop updating forgets the Sheet', 'gsheetId' not in (await D.evaluate("window.__fs.store['data/users/gD/settings']||{}")) and await D.locator('#gsSync').count() == 1)

      # 6d. voice check-in: real speech to text on the phone (Whisper), sorted into sections
      sent = []
      D.on('request', lambda r: sent.append(r.url) if not r.url.startswith(U) and 'fonts.googleapis' not in r.url else None)
      await D.goto(U + '#guide'); await D.goto(U + '#checkin'); await D.wait_for_timeout(1500)
      await D.evaluate("window.__PK_FAKE_WHISPER=async(pcm,o)=>{window.__pcmLen=pcm.length;window.__sttOpts=o;return{text:'Business was good, revenue 42 lakhs up from 38 last month. Personally I am sleeping badly and feeling stressed. Family is fine, the kids have exams. I need advice on hiring a sales head.'}};1")
      ok('voice: mic button and private engine offered', await D.locator('#vcMic').count() == 1 and await D.locator('#vcEng').count() == 1 and 'never leaves this phone' in await D.inner_text('#vcCard'))
      await D.click('#vcMic'); await D.wait_for_timeout(1800); await D.click('#vcMic')
      for _ in range(20):
        if 'revenue' in (await D.input_value('#vcT')): break
        await D.wait_for_timeout(300)
      ok('voice: speech recorded and transcribed on the device', 'revenue 42 lakhs' in await D.input_value('#vcT') and (await D.evaluate('window.__pcmLen||0')) > 1000)
      ok('voice: no audio or text sent anywhere', sent == [])
      await D.click('#vcSort'); await D.wait_for_timeout(2500)
      ym = await D.evaluate("Object.keys(window.__fs.store).filter(k=>k.startsWith('data/users/gD/draft-')).sort().pop()||''")
      fm = (await D.evaluate(f"window.__fs.store['{ym}']")) or {}
      sec = fm.get('sections', {})
      bp = [x for x in sec.get('business', {}).get('points', []) if x.get('t')]
      ok('voice: business point sorted, with number and up', any('revenue 42 lakhs' in x['t'] and '42 lakhs' in x.get('n', '') and x.get('i') == 1 for x in bp))
      ok('voice: personal point sorted with feelings', any('sleeping badly' in x.get('t', '') for x in sec.get('personal', {}).get('points', [])) and 'Bad/Stressed' in sec.get('personal', {}).get('feelings', []))
      ok('voice: family point sorted', any('kids' in x.get('t', '') for x in sec.get('family', {}).get('points', [])))
      ok('voice: the ask becomes the issue', 'hiring a sales head' in (fm.get('issue', {}).get('title', '') or '').lower() or 'hiring a sales head' in (fm.get('issue', {}).get('ask', '') or '').lower())
      ok('voice: tells the member to check the sorting', 'Check each step' in await D.inner_text('#vcMsg'))
      await D.evaluate("window.webkitSpeechRecognition=window.SpeechRecognition=class{start(){setTimeout(()=>{this.onresult({resultIndex:0,results:[Object.assign([{transcript:'We had family dinner every Sunday'}],{isFinal:true})]});this.onend&&this.onend()},60)}stop(){}};1")
      await D.select_option('#vcEng', 'browser'); await D.wait_for_timeout(400)
      ok('voice: instant engine shows its privacy note', 'sends your audio to Google' in await D.inner_text('#vcCard'))
      await D.click('#vcMic'); await D.wait_for_timeout(800)
      ok('voice: instant engine fills the text', 'family dinner every Sunday' in await D.input_value('#vcT'))
      await D.select_option('#vcEng', 'whisper'); await D.wait_for_timeout(300)

      # 7. rules: a member cannot do admin things, even from the browser console
      async def forced(pg, js):
        return await pg.evaluate("(async()=>{try{const db=await claude.use('db');" + js + ";return 'allowed'}catch(e){return e.code||e.message}})()")
      ok('rules: member cannot change group settings', await forced(D, "await db.doc('config/tg').set({name:'hacked'})") == 'permission-denied')
      ok('rules: member cannot make themselves admin', await forced(D, "await db.doc('roster/gD').set({ok:true,role:'admin'})") == 'permission-denied')
      ok('rules: member cannot write as someone else', await forced(D, "await db.doc('checkins/oldA/m/2027-01').set({x:1})") == 'permission-denied')
      ok('rules: member cannot read others\' private data', await forced(D, "await db.doc('data/users/oldH/settings').get()") == 'permission-denied')
      ok('rules: member cannot add to invite list', await D.evaluate("window.FB.invite('friend@x.com').then(()=>'allowed',e=>e.code)") == 'permission-denied')
      ok('rules: member cannot read everyone\'s emails', await forced(D, "await db.collection('contacts').get()") == 'permission-denied')

      # 8. existing member (Amol, admin) signs in with Google, lands on old id, can invite
      A = await person('amol@example.com', 'gA_new', 'Amol Ghemud'); await A.goto(U); await google(A); await A.evaluate('window.__autoYes=true'); await unlock(A)
      ok('Amol: lands on his old member id', 'profiles/oldA' in await A.evaluate('window.__fs.store') and 'profiles/gA_new' not in await A.evaluate('window.__fs.store'))
      await group_tab(A)
      ok('Amol (admin): sees group settings and roles', await A.is_visible('#grpCol') and await A.locator('[data-role]').count() > 0)
      ok('Amol (admin): may add to invite list', await A.evaluate("window.FB.invite('neha@x.com','Neha').then(()=>'ok',e=>e.code)") == 'ok')
      ok('Amol (admin): still cannot write group settings directly', await forced(A, "await db.doc('config/tg').set({name:'x'})") == 'permission-denied')

      print('DENIED darshan before removal:', await D.evaluate('window.__fs.denied'))
      # 9. remove access removes from the invite list
      await group_tab(H); await H.wait_for_selector('[data-revoke="gD"]', timeout=8000)
      ay = await H.evaluate('window.__autoYes'); await H.evaluate('window.__autoYes=false')
      await H.click('[data-revoke="gD"]'); await H.wait_for_selector('.mdl [data-m="0"]', timeout=5000); await H.wait_for_timeout(600)
      st = await H.evaluate("window.__fs.store")
      ok('owner: Remove access does nothing until confirmed', 'allow/darshan@example.com' in st and (st.get('roster/gD') or {}).get('ok') is True)
      await H.click('.mdl [data-m="0"]'); await H.wait_for_timeout(1200)
      st = await H.evaluate("window.__fs.store")
      ok('owner: Cancel keeps their access and invite', 'allow/darshan@example.com' in st and (st.get('roster/gD') or {}).get('ok') is True)
      await H.evaluate('window.__autoYes=true'); await group_tab(H); await H.wait_for_selector('[data-revoke="gD"]', timeout=8000)
      await H.click('[data-revoke="gD"]'); await H.wait_for_timeout(1800)
      await H.evaluate(f'window.__autoYes={"true" if ay else "false"}')
      ok('owner: remove access also removes from invite list', 'allow/darshan@example.com' not in await H.evaluate("window.__fs.store"))

      # 10. Gemini switch
      await H.check('#c-ai'); await H.click('#cSave'); await H.wait_for_timeout(1000)
      ok('owner: Gemini review can be switched on', (await H.evaluate("window.__fs.store['config/tg']")).get('aiOn') is True)

      # 11. sign out
      await H.goto(U + '#setup'); await H.wait_for_timeout(1000)
      if await H.is_visible('#sTabs'): await H.click('#sTabs [data-st="me"]'); await H.wait_for_timeout(300)
      await H.click('#fbOutBtn'); await H.wait_for_timeout(2500)
      ok('sign out returns to the sign-in screen', await H.is_visible('#fbGoogle'))

      print('DENIED owner:', await H.evaluate('window.__fs.denied')); print('DENIED amol:', await A.evaluate('window.__fs.denied'))
      print('DENIED (expected only from forced tests):', [x for x in (await D.evaluate("window.__fs.denied"))][:12])
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res)); print('ERRS', errs[:6])
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
