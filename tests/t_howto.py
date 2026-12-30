# The public "How it works" page: served, linked from the app, explains the rules, sample data only.
import asyncio, subprocess, sys, os, time
from playwright.async_api import async_playwright
ROOT = os.environ.get('FBTEST_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.fbtest'))
U = 'http://127.0.0.1:8771/'
res = []
def ok(n, c): res.append(c); print(('PASS ' if c else 'FAIL ') + n, flush=True)
async def main():
  srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8771'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  time.sleep(0.8)
  try:
    app = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ok('app: Help links to /how-it-works/', app.count('href="/how-it-works/"') >= 2)
    async with async_playwright() as p:
      b = await p.chromium.launch(channel='chromium'); pg = await b.new_page(viewport={'width': 390, 'height': 844})
      r = await pg.goto(U + 'how-it-works/'); await pg.wait_for_timeout(600)
      ok('page: served at /how-it-works/', r.status == 200)
      t = await pg.inner_text('body')
      ok('page: explains the 48-hour deadline and submit-to-read', '48 hours' in t and 'read the others' in t)
      ok('page: covers every part (join, check in, meeting, fees, roles)', all(x.lower() in t.lower() for x in ['Join the group', 'Check in', 'Meeting day', 'Fees, fines and the fund', 'Roles', 'Beta']))
      n = await pg.evaluate("Promise.all([...document.images].map(i=>fetch(i.src).then(r=>r.ok&&(r.headers.get('content-type')||'').startsWith('image/'),()=>false))).then(a=>[a.filter(Boolean).length,a.length])")
      ok('page: every screen image loads', n[0] == n[1] and n[1] >= 25)
      ok('page: no real email addresses', 'gmail.com' not in await pg.content())
      ok('page: video slot waits quietly until a video file is added', await pg.locator('#vid').count() == 1)
      await b.close()
  finally:
    srv.terminate()
  print('TOTAL', sum(res), '/', len(res))
  sys.exit(0 if all(res) else 1)
asyncio.run(main())
