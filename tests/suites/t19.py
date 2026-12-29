import asyncio,re
from playwright.async_api import async_playwright
MOCK=re.search(r'MOCK=r"""(.*?)"""',open('t.py').read(),re.S).group(1)
NOAI=MOCK.replace("window.claude={use:async n=>({db,user,sample}[n]??null)};","window.claude={use:async n=>({db,user}[n]??null)};")
res=[]
def ok(n,c):res.append(('PASS' if c else 'FAIL',n))
U='file://__KIT__/index.html'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':390,'height':900});await ctx.grant_permissions(['clipboard-read','clipboard-write'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort());await pg.add_init_script(NOAI)
    await pg.goto(U+'#setup');await pg.wait_for_timeout(500)
    ok('setup wizard fields',await pg.is_visible('#nsName') and await pg.is_visible('#nsWeek'))
    await pg.fill('#nsName','Deccan Circle');await pg.fill('#nsTag','EO Forum');await pg.select_option('#nsWeek','5');await pg.select_option('#nsDay','5');await pg.fill('#nsTime','18:30')
    await pg.fill('#np1','deccan-circle-pass-99');await pg.fill('#np2','deccan-circle-pass-99');await pg.click('#npSave');await pg.wait_for_timeout(1500)
    ok('name applied','Deccan Circle' in await pg.text_content('#tgName'));ok('tagline applied','EO Forum' in await pg.text_content('#tgTag'))
    ok('title updated',(await pg.title()).startswith('Deccan Circle'))
    await pg.fill('#pName','Riya');await pg.click('#joinBtn');await pg.wait_for_timeout(400);await pg.click('[data-approve="u1"]');await pg.wait_for_timeout(1200)
    await pg.goto(U+'#home');await pg.wait_for_timeout(600);note=await pg.text_content('#dlNote');print('notice:',note[:120])
    ok('last friday 6:30 pm meeting','Fri' in note and '6:30' in note)
    # logo upload
    await pg.goto(U+'#setup');await pg.wait_for_timeout(600);await pg.set_input_files('#c-logo','__ASSETS__/logo_test.png');await pg.wait_for_timeout(600);await pg.click('#cSave');await pg.wait_for_timeout(800)
    ok('logo applied',(await pg.get_attribute('#tgLogo','src')).startswith('data:image/'))
    # no-AI fallback
    await pg.goto(U+'#checkin');await pg.wait_for_timeout(800);await pg.fill('[data-k=business][data-pf=t]','Revenue up 10%');await pg.click('[data-st=review]')
    ok('fallback copy button',await pg.is_visible('#aiCopy'));ok('submit allowed without in-app AI',not await pg.is_disabled('#subBtn'))
    await pg.click('#aiCopy');await pg.wait_for_timeout(300);clip=await pg.evaluate('navigator.clipboard.readText()');ok('copied prompt has check-in','Revenue up 10%' in clip and 'Score my monthly check-in' in clip)
    await pg.goto(U+'#meeting');await pg.wait_for_timeout(500);await pg.click('#nOpen');await pg.fill('#nRaw','Riya to send plan by Feb 2');await pg.click('#nExtract');await pg.wait_for_timeout(300)
    ok('manual notes without AI',await pg.is_visible('#nSave'))
    for r in res:print(*r)
    print('ERRS',errs);await b.close()
asyncio.run(main())
