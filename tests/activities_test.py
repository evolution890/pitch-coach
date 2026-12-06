import os, asyncio, pathlib, wave
import numpy as np
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
INIT="""
(()=>{const AC=window.AudioContext;window.__tone=null;
const orig=AC.prototype.createOscillator;AC.prototype.createOscillator=function(){const o=orig.call(this);
 if(this!==window.__singCtx){const fp=o.frequency;const d=Object.getOwnPropertyDescriptor(AudioParam.prototype,'value');
  Object.defineProperty(fp,'value',{set(v){if(o.type==='triangle')window.__tone=v;d.set.call(fp,v)},get(){return d.get.call(fp)}})}return o};
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();window.__singCtx=c;const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 setInterval(()=>{const m=document.querySelector('#msg').textContent;const singing=/Your turn|Hold it|little|Higher!|Lower!|Try once/.test(m)&&window.__tone;
  const midi=window.__tone?69+12*Math.log2(window.__tone/440):0;const can=midi<=74.5&&midi>=55.5;
  if(singing&&can){const f=window.__tone*Math.pow(2,(window.__off||0)/1200);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0},30);
 return dst.stream};})();
"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT)
        await pg.goto(URL);await pg.wait_for_timeout(500)
        await pg.screenshot(path='/tmp/k_home.png')
        await pg.click('[data-go=rocket]');await pg.wait_for_timeout(800);await pg.click('#rgo')
        await pg.wait_for_timeout(9000);await pg.screenshot(path='/tmp/k_rocket.png')
        for i in range(120):
            if await pg.is_visible('#win'):break
            await pg.wait_for_timeout(1000)
        print('rocket:',await pg.text_content('#winH'),'|',await pg.text_content('#winP'),'| t',i+9)
        await pg.screenshot(path='/tmp/k_rwin.png')
        await pg.click('[data-w=star]');await pg.wait_for_timeout(500)
        await pg.evaluate('window.__off=-15')
        await pg.wait_for_timeout(5000);await pg.screenshot(path='/tmp/k_game.png')
        await pg.wait_for_timeout(15000)
        print('game msg',await pg.text_content('#msg'),'| stars',await pg.text_content('.starN'))
        await pg.click('#back');await pg.wait_for_timeout(300)
        await pg.click('[data-go=sing]');await pg.wait_for_timeout(1200)
        await pg.screenshot(path='/tmp/k_sing.png')
        await pg.click('#back')
        box=await pg.query_selector('#gate');bb=await box.bounding_box()
        await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/k_grown.png',full_page=True)
        print('grown visible',await pg.is_visible('#grown'),'errors',errs)
        ph=await b.new_page(viewport={'width':390,'height':844});await ph.goto(URL);await ph.wait_for_timeout(400);await ph.screenshot(path='/tmp/k_phone.png')
        await b.close()
asyncio.run(main())
