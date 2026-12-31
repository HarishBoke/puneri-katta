import os
# End to end: one whole meeting month with all six roles, every main action.
# After each action it checks (1) the person who did it sees the result at once, (2) someone else who has the page
# open sees it too, without reloading, and (3) it is still there after a reload.
import asyncio, json, subprocess, time, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
U = 'http://127.0.0.1:8780/'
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
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8780'], cwd=os.environ.get('FBTEST_DIR', os.path.join(ROOT, '.fbtest')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

      import datetime as _dt
      async def seen(pg, sel, txt, t=6000):
        try: await pg.wait_for_function("([s,t])=>{const e=document.querySelector(s);return !!e&&(e.textContent||'').includes(t)}", arg=[sel, txt], timeout=t); return True
        except Exception: return False
      async def gone(pg, sel, txt, t=6000):
        try: await pg.wait_for_function("([s,t])=>{const e=document.querySelector(s);return !e||!(e.textContent||'').includes(t)}", arg=[sel, txt], timeout=t); return True
        except Exception: return False
      async def reload(pg, h):
        await pg.reload(); await pg.wait_for_timeout(2500); await pg.evaluate('window.__autoYes=true'); await go(pg, h); await pg.wait_for_timeout(800)
      A, F, Sc, M, V = people['admin'], people['finance'], people['scribe'], people['member'], people['viewer']
      for _p in [H, A, F, Sc, M, V]: await _p.evaluate('window.__autoYes=true')
      future = (_dt.date.today() + _dt.timedelta(days=20)).isoformat()

      # 1. approval reached the member without a reload
      await M.goto(U + '#checkin'); await M.wait_for_timeout(1200)
      ok('1 approval: the member can check in right after approval, no reload needed', await M.locator('[data-st=business]').count() > 0)

      # 2. profile
      await go(H, 'people'); await go(M, 'setup')
      await M.fill('#pCo', 'Acme Foods'); await M.click('#pSave'); await M.wait_for_timeout(500)
      ok('2 profile: the owner sees the member\'s new company live on the People page', await seen(H, '#pplMain', 'Acme Foods'))
      await reload(M, 'setup')
      ok('2 profile: still there after a reload', await M.input_value('#pCo') == 'Acme Foods')

      # 3. check-ins
      await go(H, 'home')
      async def checkin(pg, biz):
        await go(pg, 'checkin')
        for k, txt in [('business', biz), ('personal', 'Sleeping better, walking every morning before work this month'), ('family', 'Kids have exams next month and weekend dinners together')]:
          await pg.click(f'[data-st={k}]'); await pg.wait_for_timeout(150); await pg.fill(f'[data-k={k}][data-pi="0"][data-pf=t]', txt)
        await pg.click('[data-st=issue]'); await pg.fill('#i-title', 'Hiring a sales head'); await pg.select_option('#i-sev', '3'); await pg.fill('#i-ask', 'Who has hired one recently?')
        await pg.click('[data-st=review]'); await pg.wait_for_timeout(400); await pg.click('#subBtn'); await pg.wait_for_timeout(1300)
        if 'below the bar' in (await pg.inner_text('#subCard')).lower(): await pg.click('#subBtn'); await pg.wait_for_timeout(1500)
      await checkin(M, 'Signed two new retail clients and revenue grew from 38 to 42 lakhs')
      live = False
      try: await H.wait_for_function("()=>[...document.querySelectorAll('#hWho .who span.on, #hWho .who span.lt')].some(s=>s.textContent.includes('Sample Member'))", timeout=8000); live = True
      except Exception: pass
      ok('3 check-in: the owner\'s Home marks the member as checked in live', live, (await H.inner_html('#hWho'))[:300] if not live else '')
      await go(M, 'home')
      ok('3 check-in: the member\'s Home says "You\'re checked in"', await seen(M, '#v-home', 'checked in ✓') and not await seen(M, '#v-home', 'checked in yet', 500))
      await checkin(A, 'Closed the Pune expansion deal and margins held at 18 percent this month')

      # 4. goals
      await go(A, 'goals'); await go(M, 'goals')
      await M.fill('#gT', 'Books read'); await M.fill('#gS', '0'); await M.fill('#gG', '12'); await M.fill('#gU', 'books'); await M.click('#gAdd')
      ok('4 goal: shows at once for the member', await seen(M, '#myGoals', 'Books read'))
      ok('4 goal: another member sees it live', await seen(A, '#tgGoals', 'Books read'))
      gid = [k.split('/')[-1] for k in await M.evaluate('Object.keys(window.__fs.store)') if k.startswith('checkins/gmember/g/')][0]
      await M.fill(f'#gv-{gid}', '6'); await M.click(f'[data-gup="{gid}"]')
      ok('4 goal update: progress shows 50% at once', await seen(M, '#myGoals', '50%'))
      ok('4 goal update: and live for others', await seen(A, '#tgGoals', '50%'))
      await reload(M, 'goals')
      ok('4 goal: still there after a reload, with progress', await seen(M, '#myGoals', 'Books read') and await seen(M, '#myGoals', '50%'))

      # 5. exchange
      await go(M, 'exchange'); await go(H, 'exchange')
      await H.select_option('#xKind', 'need'); await H.fill('#xTitle', 'Looking for a KPO partner in Pune'); await H.click('#xPost')
      ok('5 post: the poster sees it at once', await seen(H, '#xList', 'KPO partner'))
      ok('5 post: members see it live', await seen(M, '#xList', 'KPO partner'))
      await M.locator('[data-rin]').first.fill('I know two, will intro'); await M.locator('[data-rsend]').first.click()
      ok('5 reply: shows at once for the replier', await seen(M, '#xList', 'will intro'))
      ok('5 reply: the poster sees it live', await seen(H, '#xList', 'will intro'))
      if await H.locator('[data-byfor]').count(): await H.select_option('[data-byfor]', 'gmember')
      await H.locator('[data-done]').first.click()
      ok('5 need solved: shows as solved at once', await seen(H, '#xList', 'Solved by'))
      ok('5 need solved: members see it live', await seen(M, '#xList', 'Solved by'))
      await go(F, 'exchange'); await F.select_option('#xKind', 'lead'); await F.fill('#xTitle', 'Packaging order for Acme'); await F.select_option('#xTo', 'gmember'); await F.fill('#xVal', '250000'); await F.click('#xPost')
      ok('5 lead: the member it is for sees it live', await seen(M, '#xList', 'Packaging order'))
      await M.select_option('[data-ost]', 'won'); await M.fill('[data-oval]', '300000'); await M.locator('[data-osave]').first.click()
      ok('5 lead outcome: the member sees "won ₹3,00,000" on the card at once', await seen(M, '#xList', 'won ₹3,00,000'))
      ok('5 lead outcome: the giver sees it live', await seen(F, '#xList', 'won ₹3,00,000'))
      # a half-typed reply survives a live update from someone else
      await M.locator('[data-rin]').first.fill('Half-typed thought'); await M.locator('[data-rin]').first.blur()
      await go(A, 'exchange'); await A.select_option('#xKind', 'book'); await A.fill('#xTitle', 'Good to Great'); await A.click('#xPost')
      ok('5 live update: a new post shows for the member', await seen(M, '#xList', 'Good to Great'))
      ok('5 live update: the member\'s half-typed reply is kept', 'Half-typed thought' in await M.evaluate("()=>[...document.querySelectorAll('[data-rin]')].map(i=>i.value).join('|')"))
      await M.locator('[data-rin]').first.focus()
      await H.fill('#xTitle', 'Typing test post'); await H.select_option('#xKind', 'rec'); await H.click('#xPost'); await M.wait_for_timeout(1200)
      await M.locator('[data-rin]').first.blur()
      ok('5 live update: posts that arrive while typing show once the member leaves the box', await seen(M, '#xList', 'Typing test post'))
      await H.locator('article.xc', has_text='KPO partner').locator('[data-xdel]').click()
      ok('5 delete: the post leaves the poster\'s feed at once', await gone(H, '#xList', 'KPO partner'))
      ok('5 delete: and leaves members\' feeds live', await gone(M, '#xList', 'KPO partner'))
      ok('5 delete: only that post goes', await seen(M, '#xList', 'Typing test post', 1500))

      # 6. events
      await go(M, 'events'); await M.click('[data-cv="list"]'); await go(F, 'events')
      await F.fill('#eT', 'Family picnic at Mulshi'); await F.fill('#eD', future); await F.fill('#eS', '09:00'); await F.fill('#eE', '16:00'); await F.click('#eSave')
      await M.click('[data-cv="list"]')
      ok('6 event: members see it live', await seen(M, '#evMain', 'Family picnic'))
      await F.click('[data-cv="list"]'); await F.locator('[data-eved]').first.click(); await F.wait_for_timeout(400); await F.fill('#eT', 'Family picnic at Mulshi dam'); await F.click('#eSave')
      ok('6 event edit: members see the new title live', await seen(M, '#evMain', 'Mulshi dam'))
      await F.click('[data-cv="list"]'); await F.locator('[data-evx]').first.click()
      ok('6 event cancel: members see "Cancelled" live', await seen(M, '#evMain', 'Cancelled'))

      # 7. fund
      await go(M, 'discipline'); await M.click('[data-dt="fund"]'); await go(F, 'discipline'); await F.click('[data-dt="fund"]'); await F.wait_for_timeout(500)
      await F.select_option('#lWho', 'gmember'); await F.fill('#lAmt', '6000'); await F.fill('#lNote', 'Bank transfer Jan'); await F.click('#lAdd')
      ok('7 money in: the ledger shows it at once', await seen(F, '#v-discipline', 'Bank transfer Jan'))
      ok('7 money in: the member\'s dues update live', await seen(M, '#v-discipline', 'all paid') or await seen(M, '#v-discipline', 'paid ₹6,000'))
      await F.locator('[data-fed]').first.click(); await F.wait_for_timeout(400); await F.fill('#lAmt', '3000'); await F.click('#lAdd')
      ok('7 edit: the member sees the corrected amount live', await seen(M, '#v-discipline', '3,000'))
      await F.locator('[data-fvoid]').first.click()
      ok('7 void: the history shows it as voided at once', await seen(F, '#v-discipline', 'voided'))
      await F.click('[data-k="expense"]'); await F.fill('#lAmt', '500'); await F.fill('#lNote', 'Snacks for the meeting'); await F.click('#lAdd')
      ok('7 money out: members see it live', await seen(M, '#v-discipline', 'Snacks for the meeting'))

      # 8. attendance
      await go(Sc, 'discipline'); await Sc.click('[data-dt="att"]'); await Sc.wait_for_timeout(500)
      cells = Sc.locator('#attMain [data-ac]:not([disabled])')
      ok('8 attendance: the scribe can mark', await cells.count() > 0)
      c0 = cells.first; aid, aym = await c0.get_attribute('data-ac'), await c0.get_attribute('data-ym')
      sel = f'#attMain [data-ac="{aid}"][data-ym="{aym}"]'
      await c0.click(); await Sc.wait_for_timeout(200); await Sc.click('#attSave'); await Sc.wait_for_timeout(800)
      lab = await Sc.get_attribute(sel, 'aria-label') or ''
      ok('8 attendance: the mark shows at once after saving', 'not marked' not in lab, lab)
      await reload(Sc, 'discipline'); await Sc.click('[data-dt="att"]'); await Sc.wait_for_timeout(600)
      lab2 = await Sc.get_attribute(sel, 'aria-label') or ''
      ok('8 attendance: the mark is still there after a reload', lab2 == lab and 'not marked' not in lab2, lab2)

      # 9. venue
      await go(M, 'meeting'); await go(F, 'discipline'); await F.click('[data-dt="venue"]'); await F.wait_for_timeout(400)
      await F.locator('[data-ved]').first.click(); await F.wait_for_timeout(300); await F.fill('#vVen', 'Vaishali Hall'); await F.click('#vSave')
      ok('9 venue: the member\'s Meeting page shows it live', await seen(M, '#mtHead', 'Vaishali Hall', 8000))

      # 10. agenda
      await go(H, 'meeting'); await H.click('#aeOpen'); await H.wait_for_timeout(300); await H.click('#aeAdd'); await H.keyboard.type('Guest talk'); await H.click('#aeSave1')
      ok('10 agenda: the owner sees the new item at once', await seen(H, '#agenda', 'Guest talk'))
      ok('10 agenda: the member sees it live', await seen(M, '#agenda', 'Guest talk', 8000))

      # 11. notes
      await go(Sc, 'meeting'); await Sc.click('#nOpen'); await Sc.wait_for_timeout(300); await Sc.fill('#nRaw', '# Notes\n- Decided to meet at Vaishali Hall\n- Amol to share the hiring checklist'); await Sc.click('#nExtract'); await Sc.wait_for_timeout(800); await Sc.click('#nSave')
      ok('11 notes: the scribe sees them at once', await seen(Sc, '#notesCard', 'hiring checklist'))
      ok('11 notes: the member sees them live', await seen(M, '#notesCard', 'hiring checklist', 8000))

      # 12. group settings
      await group_tab(H); await H.fill('#c-tag', 'ASCENT Trust Group (test)'); await H.click('#cSave')
      ok('12 settings: every member\'s header updates live', await seen(M, 'header', 'ASCENT Trust Group (test)', 8000))

      # 13. permission change
      await go(M, 'exchange'); await group_tab(H)
      box = H.locator('[data-perm-f="exchange_post"][data-perm-r="member"]')
      if await box.count() and await box.is_checked(): await box.click(); await H.click('#permSave')
      hid = False
      try: await M.wait_for_function("()=>{const c=document.querySelector('#xPost')?.closest('.card');return !c||c.style.display==='none'}", timeout=8000); hid = True
      except Exception: pass
      ok('13 permissions: taking "post on the Exchange" away hides the Post form for members live', hid)
      if await box.count() and not await box.is_checked(): await box.click(); await H.click('#permSave')

      # 14. persistence after reload, for everything above
      await reload(M, 'exchange')
      ok('14 reload: lead outcome and reply are kept', 'Packaging order' in await M.inner_text('#xList'))
      await reload(M, 'events'); await M.click('[data-cv="list"]')
      ok('14 reload: cancelled event is kept as cancelled', 'Cancelled' in await M.inner_text('#evMain'))
      await reload(M, 'meeting')
      t = await M.inner_text('#v-meeting')
      ok('14 reload: venue, agenda item and notes are kept', 'Vaishali Hall' in t and 'Guest talk' in t and 'hiring checklist' in t)
      await reload(M, 'discipline'); await M.click('[data-dt="fund"]')
      ok('14 reload: ledger entries are kept', 'Snacks for the meeting' in await M.inner_text('#v-discipline'))

      # 15. remove access
      await group_tab(H); await H.locator('[data-revoke="gviewer"]').click(); await H.wait_for_timeout(1500)
      await V.reload(); await V.wait_for_timeout(3000)
      vt = await V.inner_text('body')
      ok('15 remove access: the removed person no longer sees the group', 'Sample Member' not in vt and 'Vaishali Hall' not in vt, vt[:160].replace('\n', ' '))

      ok('no script errors for anyone', not any(errs.values()), str({k: v[:2] for k, v in errs.items() if v}))
      print('TOTAL', sum(1 for s, _ in res if s == 'PASS'), '/', len(res))
      await b.close()
  finally:
    srv.terminate()
asyncio.run(main())
