import os, sys, asyncio, pathlib, wave
import numpy as np
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
def make_a4():
    sr=48000;t=np.arange(sr*6)/sr;x=.3*np.sin(2*np.pi*440*t)
    w=wave.open('/tmp/a4.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype(np.int16).tobytes());w.close()
make_a4()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--use-file-for-fake-audio-capture=/tmp/a4.wav","--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL)
        await pg.evaluate("document.querySelectorAll('.screen').forEach(s=>s.hidden=s.id!=='grown')")
        await pg.click('#tune');await pg.wait_for_timeout(2000)
        box=await pg.text_content('#tuneBox');print(repr(box),await pg.text_content('#tune'),errs)
        await pg.click('#playA');await pg.click('#tune');print(await pg.is_visible('#tuneBox'))
        await b.close()
        bad=[]
        if 'A4' not in (box or ''):bad.append('tuner did not read A4')
        if errs:bad.append(f'page errors {errs}')
        print('PASS' if not bad else f'FAIL {bad}');sys.exit(1 if bad else 0)
asyncio.run(main())
