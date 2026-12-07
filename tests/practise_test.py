"""My notes + Practise it!: the Sing Along card names a note to practise and offers 🎯 Practise it! and 🫧 My notes;
My notes shows the take as bubbles; the drill is hear it, think it, sing it (then a short pattern) and cannot be failed.
Takes are fed in as synthetic pitch points (Twinkle in D); the drill is sung through a simulated mic that follows window.__prac."""
import os, asyncio, pathlib, json, re
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
INIT="""
(()=>{const AC=window.AudioContext;
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC(),o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 // window.__voice={m} sings that MIDI note (fractional ok); null/absent is silence
 setInterval(()=>{const V=window.__voice;if(!V||V.m==null){g.gain.value=0;return}const f=440*2**((V.m-69)/12);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25},20);
 return dst.stream};})();
"""
# a take of Twinkle in D (pts every 25 ms); o.low = note indexes sung 35 cents low
MAKE="""(o)=>{const mel=[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]],P=[];let t=0,seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5};
  let i=0;for(const[off,b]of mel){const d=b*.5,mid=62+off;
    for(let x=0;x<d;x+=.025){let m=null;if(x<d-.08){m=mid+((o.low||[]).includes(i)?-.35:0)+rnd()*.06}P.push({t:t+x,m})}t+=d;i++}
  return P}"""
async def run(pg,fn,arg=None):
    await pg.add_script_tag(content=f"try{{window.__r=({fn})({json.dumps(arg)})}}catch(e){{window.__r={{error:String(e)}}}}")
    return await pg.evaluate('window.__r')
async def feed(pg,o):
    await run(pg,"(o)=>{const P=("+MAKE+")(o);simTake(P)}",o);await pg.wait_for_timeout(3800)
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        ctx=await b.new_context(viewport={'width':1024,'height':768});pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.evaluate("localStorage.setItem('pc.range',JSON.stringify({lo:55,hi:74}))")
        await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
        # A. the card
        await feed(pg,{'low':[2,3,11]})
        btns=await pg.locator('#winRow [data-w]').evaluate_all('e=>e.map(x=>x.dataset.w)');print('card buttons',btns)
        if btns[:4]!=['hear','stage','watch','notes']:bad.append(f'card buttons {btns}')
        tip=await pg.inner_text('.rc-try');print('tip:',tip.replace('\n',' | '))
        if not await pg.locator('.rc-try [data-w=prac]').count():bad.append('no Practise it! on the card')
        if 'practise it' not in tip.lower():bad.append('tip does not name the note')
        if re.search(r'\d',await pg.inner_text('#win')):bad.append('digits on the card')
        await pg.screenshot(path=f'{OUT}/prac_card.png')
        # B. My notes
        await pg.click('[data-w=notes]');await pg.wait_for_timeout(500)
        nb=await pg.evaluate("[...document.querySelectorAll('#winX .bub')].map(b=>b.className)");want=await run(pg,"()=>analyze(lastTake()).notes.filter(n=>n.t1-n.t0>=.3).length")
        print('bubbles',len(nb),'of',want,nb[:6])
        if len(nb)!=want or not len(nb):bad.append(f'bubble count {len(nb)} vs {want}')
        if sum('pick' in c.split() for c in nb)!=1:bad.append('exactly one pick ring')
        if not any('up' in c.split() for c in nb):bad.append('no aim-higher bubble')
        if not any('gold' in c.split() for c in nb):bad.append('no gold bubble')
        if re.search(r'\d',await pg.inner_text('#win')):bad.append('digits in My notes')
        await pg.screenshot(path=f'{OUT}/prac_notes.png')
        ups=pg.locator('#winX .bub.up:not(.pick)')
        if await ups.count():
            await ups.first.click();await pg.wait_for_timeout(300)
            if await pg.locator('#winX .bub.pick').count()!=1:bad.append('tapping a shaky bubble moves the ring')
        await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(300)
        if not await pg.is_visible('#win .rc'):bad.append('Back brings the card back')
        # RF2: a saved take with no audio still opens and plays bubbles with the piano
        r2=await run(pg,"async()=>{const r=lastTake();SHOW={r:{pts:r.pts,dur:r.dur,card:r.card},blob:null};notesOpen();await new Promise(x=>setTimeout(x,300));const b=document.querySelector('#winX .bub');b.click();await new Promise(x=>setTimeout(x,300));return document.querySelectorAll('#winX .bub').length}")
        print('no-audio bubbles',r2)
        if not r2 or isinstance(r2,dict):bad.append(f'no-audio take {r2}')
        # RF4: 40 notes on a phone width still scroll and keep the buttons reachable
        pp=await ctx.new_page();await pp.set_viewport_size({'width':390,'height':844});await pp.add_init_script(INIT);await pp.goto(URL);await pp.wait_for_timeout(300)
        await pp.evaluate("localStorage.setItem('pc.range',JSON.stringify({lo:55,hi:74}))");await pp.click('[data-go=sing]');await pp.wait_for_timeout(600)
        await run(pp,"(o)=>{const P=[];let t=0;for(let i=0;i<40;i++){for(let x=0;x<.4;x+=.025)P.push({t:t+x,m:x<.32?60+(i%5)*2-(i%7===3?.4:0):null});t+=.4}simTake(P)}")
        await pp.wait_for_timeout(3000);await pp.click('#winRow [data-w=notes]');await pp.wait_for_timeout(500)
        n40=await pp.locator('#winX .bub').count();bx=await pp.locator('#winRow [data-w=home]').bounding_box()
        print('phone bubbles',n40,'home button',bx and round(bx['y']))
        if n40<15 or not bx or bx['y']+bx['height']>844+2:bad.append(f'phone layout {n40} {bx}')
        await pp.screenshot(path=f'{OUT}/prac_notes_phone.png');await pp.close()
        await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(300);await pg.click('#winRow [data-w=again]');await pg.wait_for_timeout(200)
        await feed(pg,{})
        if await pg.locator('.rc-try [data-w=prac]').count():bad.append('Practise it! offered for an all-steady take (RF1)')
        await pg.click('[data-w=again]');await pg.wait_for_timeout(200)
        if errs:bad.append(f'page errors {errs}')
        await b.close()
    print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
