"""Warm-ups. A simulated singer follows the warm-up (window.__warm): she hisses on each candle breath, hums the bee's
note, sings along with the motorboat, and slides over the rocket hill. Checks the zone sits in the middle of her range,
every note stays inside it, each step is heard (3 breaths, hum held, all 5 hill stars), the kid card (1 star, no digits),
history, pc.warm, the Next button skipping every step, and the default zone with no saved range."""
import os, asyncio, pathlib
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
INIT="""
(()=>{const AC=window.AudioContext;
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();
 const nb=c.createBuffer(1,c.sampleRate*2,c.sampleRate),d=nb.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;
 const ns=c.createBufferSource(),ng=c.createGain();ns.buffer=nb;ns.loop=true;ns.connect(ng);ng.connect(dst);ng.gain.value=0;ns.start();await c.resume();
 const hz=m=>440*2**((m-69)/12),sing=m=>{o.frequency.value=hz(m);o2.frequency.value=2*hz(m);g.gain.value=.25};
 setInterval(()=>{const W=window.__warm;g.gain.value=0;ng.gain.value=0;if(!W||!W.z||window.__quiet)return;const now=performance.now();
  if(W.k==='breathe'&&W.state==='out')ng.gain.value=.08;
  else if(W.k==='hum'&&W.state==='sing')sing(W.z.home);
  else if(W.k==='boat'&&W.state==='go'&&W.notes.length){const i=Math.floor((now-W.bt0)/1000/.45);if(i>=0&&i<W.notes.length)sing(W.notes[i].m)}
  else if(W.k==='siren'&&W.state==='go'){const f=Math.min(1,(now-W.t0)/6000);sing(W.z.sLo+(W.z.sHi-W.z.sLo)*Math.sin(Math.PI*f))}},20);
 return dst.stream};})();
"""
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for vw,vh,nm_ in [(1024,768,'land'),(768,1024,'port'),(390,844,'phone')]:
            pg=await b.new_page(viewport={'width':vw,'height':vh});await pg.goto(URL);await pg.wait_for_timeout(400)
            await pg.screenshot(path=f'{OUT}/warm_home_{nm_}.png')
            if not await pg.is_visible('[data-go=warm]'):bad.append('no warm-ups card '+nm_)
            if await pg.evaluate('document.documentElement.scrollWidth>innerWidth'):bad.append('home scrolls sideways '+nm_)
            await pg.close()
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT)
        await pg.add_init_script("localStorage.setItem('pc.range',JSON.stringify({lo:55,hi:72,home:62,clo:62,chi:71}))")
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=warm]');await pg.wait_for_timeout(1200)
        z=await pg.evaluate('window.__warm.z');print('zone',z)
        if z!={'lo':56,'hi':71,'home':62,'sLo':59,'sHi':69}:bad.append('zone')
        seen={};mx=0;shots=set()
        for i in range(240):
            w=await pg.evaluate('({k:window.__warm.k,s:window.__warm.state,m:Math.max(0,...window.__warm.notes.map(n=>n.m))})')
            mx=max(mx,w['m'])
            if w['k'] and w['s'] in ('out','sing','go') and w['k'] not in shots:
                await pg.wait_for_timeout(1500);await pg.screenshot(path=f"{OUT}/warm_{w['k']}.png");shots.add(w['k'])
            if await pg.is_visible('#win'):break
            await pg.wait_for_timeout(400)
        print('steps shot',sorted(shots),'highest boat note',mx)
        if mx>71:bad.append('boat note above her zone')
        if shots!={'breathe','hum','boat','siren'}:bad.append('steps seen')
        await pg.wait_for_timeout(600);await pg.screenshot(path=f'{OUT}/warm_card.png')
        h=await pg.text_content('#winH');card=await pg.text_content('#winX');st=await pg.text_content('#winSt');print('card:',h,'|',st,'|',card)
        if h!='Voice warmed up!' or st!='★':bad.append('card head')
        if any(ch.isdigit() for ch in card):bad.append('numbers on kid card')
        if await pg.locator('#winX .rc-good').count()!=4:bad.append('card rows')
        if await pg.text_content('.starN')!='1':bad.append('star')
        hist=await pg.evaluate("JSON.parse(localStorage.getItem('pc.hist'))[0]");print('hist',hist)
        r=hist.get('r','')
        if hist.get('a')!='Warm-ups' or '3 breaths (3 heard)' not in r or 'hum held' not in r or 'motorboat ×2' not in r or 'slides ×2 (5/5' not in r:bad.append('history')
        if not(59<=hist.get('lo',0)<=60 and 68<=hist.get('hi',0)<=69):bad.append('siren lo/hi')
        wv=await pg.evaluate("JSON.parse(localStorage.getItem('pc.warm'))");print('pc.warm',wv)
        if not wv or wv.get('n')!=1:bad.append('pc.warm')
        # Again, then Next through every step
        await pg.evaluate('window.__quiet=1');await pg.click('[data-w=again]');await pg.wait_for_timeout(500)
        for i in range(4):
            await pg.click('#wnext');await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(500)
        card=await pg.text_content('#winX');print('skipped card',card)
        if not await pg.is_visible('#win') or 'Ready to sing' not in card:bad.append('skip all')
        hist=await pg.evaluate("JSON.parse(localStorage.getItem('pc.hist'))[0]");print('hist',hist)
        if 'skipped breathe/hum/boat/siren' not in hist.get('r',''):bad.append('skip history')
        # grown-ups report mentions warm-ups
        await pg.click('[data-w=home]');await pg.wait_for_timeout(300)
        if not await pg.is_visible('#home'):bad.append('home')
        if errs:bad.append('errors: '+'; '.join(errs))
        # no saved range: a safe default around middle C
        pg2=await b.new_page(viewport={'width':390,'height':844});await pg2.add_init_script(INIT);await pg2.goto(URL);await pg2.wait_for_timeout(300)
        await pg2.click('[data-go=warm]');await pg2.wait_for_timeout(1000);z=await pg2.evaluate('window.__warm.z');print('default zone',z)
        await pg2.screenshot(path=f'{OUT}/warm_phone.png')
        if z!={'lo':57,'hi':69,'home':60,'sLo':57,'sHi':67}:bad.append('default zone')
        await b.close()
    print('FAIL: '+', '.join(bad) if bad else 'ALL OK')
asyncio.run(main())
