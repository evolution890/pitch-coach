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
 // window.__bday={t0,home,off}: sing Happy Birthday freely (no reference tone) in the given key, with short breaths between notes
 const HB=[[-5,.75],[-5,.25],[-3,1],[-5,1],[0,1],[-1,2],[-5,.75],[-5,.25],[-3,1],[-5,1],[2,1],[0,2],[-5,.75],[-5,.25],[7,1],[4,1],[0,1],[-1,1],[-3,2],[5,.75],[5,.25],[4,1],[0,1],[2,1],[0,2]];
 setInterval(()=>{const B=window.__bday;if(B){let t=(performance.now()-B.t0)/1000/.55,on=false,m=0;
   for(const[o,b]of HB){if(t<b){on=t<b-.12;m=B.home+o;break}t-=b}
   if(on){const f=440*2**((m+(B.off||0)/100-69)/12);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0;return}
  const m=document.querySelector('#msg').textContent;const singing=/Your turn|Hold it|little|Higher!|Lower!|Try once/.test(m)&&window.__tone;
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
        await pg.wait_for_timeout(300);await pg.screenshot(path='/tmp/k_rpick.png');await pg.click('[data-w=fam0]')
        # she sings Happy Birthday in D (home D4), a little flat, with no starting note from the app
        await pg.evaluate('window.__bday={t0:performance.now()+800,home:62,off:-20}')
        await pg.wait_for_timeout(6000);await pg.screenshot(path='/tmp/k_rsong.png')
        for i in range(60):
            if 'Lovely' in await pg.text_content('#msg') or 'hear enough' in await pg.text_content('#msg'):break
            await pg.wait_for_timeout(500)
        print('song step:',await pg.text_content('#msg'),'| t',i/2+6)
        await pg.evaluate('window.__bday=null')
        await pg.wait_for_timeout(9000);await pg.screenshot(path='/tmp/k_rocket.png')
        for i in range(120):
            if await pg.is_visible('#win'):break
            await pg.wait_for_timeout(1000)
        print('rocket:',await pg.text_content('#winH'),'|',await pg.text_content('#winP'),'| t',i+9)
        await pg.screenshot(path='/tmp/k_rwin.png')
        rg=await pg.evaluate("JSON.parse(localStorage.getItem('pc.range'))");print('range',rg)
        bad=[]
        if not rg or rg.get('home')!=62 or rg.get('lo')!=56 or rg.get('hi')!=74:bad.append('rocket range/key')
        # Echo Songs line up with her key: Twinkle starts on her home note D4, Cuckoo (home + 4..7) also from D
        k=await pg.evaluate("[songKey({p:[[[0,1],[7,1],[9,1]],[[5,1],[2,1],[0,2]]]}),songKey({p:[[[7,1],[4,2]]]}),songKey({id:1,p:[[[67,1],[72,1]],[[71,1],[67,1]]]})]");print('song keys',k)
        if k[0]!=62 or k[1]!=62 or (k[2]+67)%12!=62%12:bad.append('song keys')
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
        kt=await pg.text_content('#keyTxt');print('key text:',kt)
        if not kt.startswith('D major'):bad.append('key text')
        print('grown visible',await pg.is_visible('#grown'),'errors',errs)
        if errs:bad.append('page errors')
        ph=await b.new_page(viewport={'width':390,'height':844});await ph.goto(URL);await ph.wait_for_timeout(400);await ph.screenshot(path='/tmp/k_phone.png')
        await b.close()
        print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
