"""Vocal Coach. Run all groups, or name them: python3 tests/coach_test.py setup
Groups: setup (Backstage settings, key kept out of the backup, Home button, Test button)."""
import os, asyncio, json, pathlib, sys, tempfile, re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from songs_test import INIT, URL
from playwright.async_api import async_playwright
OUT=os.environ.get('SHOTS','/tmp')
KEY='sk-test-123'
async def grown(pg):
    bb=await (await pg.query_selector('#gate')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(300)
async def newpage(b,w=1024,h=768):
    ctx=await b.new_context(viewport={'width':w,'height':h},accept_downloads=True);pg=await ctx.new_page()
    pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(300);return pg
async def setup(b):
    bad=[];pg=await newpage(b)
    if await pg.is_visible('#coachBtn'):bad.append('coachBtn visible on a fresh page')
    await grown(pg)
    seen=[]
    async def api(route):
        req=route.request;seen.append((req.headers,json.loads(req.post_data or '{}')))
        await route.fulfill(status=200,content_type='application/json',body='{"id":"m","type":"message","role":"assistant","content":[{"type":"text","text":"Hi!"}]}')
    await pg.route('https://api.anthropic.com/**',api)
    await pg.fill('#ckKey',KEY);await pg.click('#ckSave');await pg.click('#ckOn');await pg.wait_for_timeout(150)
    if await pg.get_attribute('#ckKey','type')!='password':bad.append('key not masked')
    if await pg.evaluate("localStorage.getItem('pck.key')")!=KEY:bad.append('key not stored')
    cfg=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coach')||'null')")
    if not cfg or cfg.get('on') is not True:bad.append(f'on not saved {cfg}')
    await pg.fill('#ckName','Piper');await pg.select_option('#ckMins','10');await pg.select_option('#ckTurns','30');await pg.select_option('#ckModel','claude-sonnet-5-5')
    cfg=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coach'))")
    if (cfg['name'],cfg['mins'],cfg['turns'],cfg['model'])!=('Piper',10,30,'claude-sonnet-5-5'):bad.append(f'settings {cfg}')
    await pg.click('#ckTest');await pg.wait_for_timeout(400)
    out=await pg.text_content('#ckOut')
    if 'Works' not in out:bad.append('test ok: '+out)
    if not seen:bad.append('no request')
    else:
        h,body=seen[0]
        if h.get('x-api-key')!=KEY or h.get('anthropic-version')!='2023-06-01' or h.get('anthropic-dangerous-direct-browser-access')!='true' or h.get('anthropic-beta')!='server-side-fallback-2026-07-01':bad.append(f'headers {h}')
        if body.get('model')!='claude-sonnet-5-5' or body.get('max_tokens')!=16 or body.get('stream') or 'thinking' in body:bad.append(f'body {body}')
    await pg.unroute('https://api.anthropic.com/**')
    await pg.route('https://api.anthropic.com/**',lambda r:r.fulfill(status=401,content_type='application/json',body='{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'))
    await pg.click('#ckTest');await pg.wait_for_timeout(400)
    out=await pg.text_content('#ckOut')
    if '401' not in out or 'key' not in out:bad.append('test 401: '+out)
    if KEY in await pg.evaluate("document.body.innerText"):bad.append('key shown on page')
    # backup has coach, never the key
    async with pg.expect_download() as dl:await pg.click('#bkSave')
    d=await dl.value;f=os.path.join(tempfile.mkdtemp(),d.suggested_filename);await d.save_as(f);txt=open(f).read()
    if 'coach' not in json.loads(txt)['data']:bad.append('backup lacks coach')
    if KEY in txt or 'pck' in txt:bad.append('key in backup')
    await pg.click('#gBack');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#coachBtn'):bad.append('coachBtn hidden when ready')
    else:
        bb=await (await pg.query_selector('#coachBtn')).bounding_box()
        if bb['height']<60:bad.append(f"coachBtn height {bb['height']}")
        if re.search(r'\d',await pg.text_content('#coachBtn')):bad.append('digits on coachBtn')
    await pg.screenshot(path=f'{OUT}/coach_home.png')
    # paused or minutes used up: not ready
    for what,js in (('paused',"localStorage.setItem('pc.coachHold',JSON.stringify({why:'worry',t:Date.now()}))"),('minutes used',"localStorage.setItem('pc.coachDay',JSON.stringify({d:new Date().toLocaleDateString('en-CA'),s:600}))")):
        await pg.evaluate(js);await pg.reload();await pg.wait_for_timeout(300)
        if await pg.is_visible('#coachBtn'):bad.append(f'coachBtn visible when {what}')
        await pg.evaluate("localStorage.removeItem('pc.coachHold');localStorage.removeItem('pc.coachDay')")
    # on but no key: hidden
    await pg.evaluate("localStorage.removeItem('pck.key')");await pg.reload();await pg.wait_for_timeout(300)
    if await pg.is_visible('#coachBtn'):bad.append('coachBtn visible with no key')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
GROUPS={'setup':setup}
async def main():
    names=sys.argv[1:] or list(GROUPS);fails=0
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for n in names:
            try:bad=await GROUPS[n](b)
            except Exception as e:bad=[f'exception {type(e).__name__}: {str(e)[:200]}']
            print(f'FAIL {n}: '+'; '.join(bad) if bad else f'PASS {n}');fails+=bool(bad)
        await b.close()
    sys.exit(1 if fails else 0)
if __name__=='__main__':asyncio.run(main())
