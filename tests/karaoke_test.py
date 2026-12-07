"""Karaoke. A simulated singer follows the song timeline the app exposes (window.__kara) and sings each
note a little late, like a real singer. Checks a perfect Cuckoo (3 stars, card, best saved, history,
grown-ups' take), a far off-key take that still gets an encouraging card, stopping halfway (tip to keep
going), and the Stop button."""
import os, asyncio, pathlib
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
INIT="""
(()=>{const AC=window.AudioContext;
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 setInterval(()=>{const K=window.__kara;if(!K){g.gain.value=0;return}const st=(performance.now()-K.t0)/1000;
  if(window.__stopAt!=null&&st>window.__stopAt){g.gain.value=0;return}
  const n=K.notes.find(n=>st>=n.t0+.08&&st<n.t1-.04);
  if(n){const f=440*2**((n.m+((window.__off||0)+(window.__pn?window.__pn[K.notes.indexOf(n)%window.__pn.length]:0))/100-69)/12);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0},20);
 return dst.stream};})();
"""
async def finish(pg,limit=120):
    for i in range(limit):
        if await pg.is_visible('#win') and not await pg.is_visible('.winbox.wide') and await pg.text_content('#winH')!='Pick a song!':return True
        await pg.wait_for_timeout(500)
    return False
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for vw,vh,nm_ in [(1024,768,'land'),(768,1024,'port'),(390,844,'phone')]:
            pg=await b.new_page(viewport={'width':vw,'height':vh});await pg.goto(URL);await pg.wait_for_timeout(400)
            await pg.screenshot(path=f'{OUT}/kar_home_{nm_}.png');await pg.close()
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT)
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=kara]');await pg.wait_for_timeout(800)
        n=await pg.locator('[data-w^=kara]').count();print('songs in karaoke picker',n)
        if n!=6:bad.append('picker')
        await pg.screenshot(path=f'{OUT}/kar_pick.png')
        # 1) Cuckoo, sung on pitch
        await pg.click('[data-w=kara0]');await pg.wait_for_timeout(1700);await pg.screenshot(path=f'{OUT}/kar_count.png')
        await pg.wait_for_timeout(3200);await pg.screenshot(path=f'{OUT}/kar_play.png')
        print('words now',await pg.get_attribute('#cv','data-words'))
        if not await finish(pg):bad.append('cuckoo never finished')
        await pg.wait_for_timeout(3200);await pg.screenshot(path=f'{OUT}/kar_card.png')
        h=await pg.text_content('#winH');card=await pg.text_content('#winX');print('cuckoo:',h,'|',card)
        if h!='Superstar!':bad.append('cuckoo not 3 stars')
        if not card or '🎯' not in card or 'landed right in the middle' not in card or 'Try this next' not in card:bad.append('card good items')
        if any(ch.isdigit() for ch in card):bad.append('numbers on kid card')
        best=await pg.evaluate("JSON.parse(localStorage.getItem('pc.kara')||'{}')");print('best',best)
        if best.get('0')!=3:bad.append('best not saved')
        btns=await pg.locator('#winRow [data-w]').evaluate_all('e=>e.map(x=>x.dataset.w)');print('buttons',btns)
        if btns[:1]!=['hear']:bad.append('hear me button')
        await pg.click('[data-w=hear]');await pg.wait_for_timeout(300)
        if not await pg.is_visible('#win'):bad.append('hear me closed the card')
        # 2) Hot Cross Buns sung 3 semitones off: kind card, 1 star, a tip
        await pg.click('[data-w=ksongs]');await pg.wait_for_timeout(400)
        await pg.evaluate('window.__off=300');await pg.click('[data-w=kara1]')
        if not await finish(pg):bad.append('buns never finished')
        await pg.wait_for_timeout(3200);h=await pg.text_content('#winH');card=await pg.text_content('#winX');print('off key:',h,'|',card)
        if h!='Nice singing!':bad.append('off-key stars')
        if 'first note' not in card or '🏠' in card:bad.append('off-key tip')
        await pg.screenshot(path=f'{OUT}/kar_card_off.png')
        # 3) Twinkle, a little flat, stopping halfway: tip says keep going
        await pg.click('[data-w=ksongs]');await pg.wait_for_timeout(400)
        await pg.evaluate('window.__off=-20;window.__stopAt=9');await pg.click('[data-w=kara4]')
        if not await finish(pg,150):bad.append('twinkle never finished')
        await pg.wait_for_timeout(3200);h=await pg.text_content('#winH');card=await pg.text_content('#winX');print('stopped halfway:',h,'|',card)
        if 'end' not in card:bad.append('keep-going tip')
        # 3b) Cuckoo, pitchy: most notes settle 30-40 cents off the middle, at random. The tip should catch it
        await pg.click('[data-w=ksongs]');await pg.wait_for_timeout(400)
        await pg.evaluate('window.__off=0;window.__stopAt=null;window.__pn=[0,38,-34,40,-36,32,-40]');await pg.click('[data-w=kara0]')
        if not await finish(pg):bad.append('pitchy cuckoo never finished')
        await pg.wait_for_timeout(3200);card=await pg.text_content('#winX');print('pitchy:',card)
        ks=await pg.evaluate("(()=>{const s=document.createElement('script');s.textContent='window.__ks=lastTake().ks.pitch';document.body.appendChild(s);return window.__ks})()");print('pitch',ks)
        if ks['lvl']!='pitchy' or 'middle of each note' not in card or 'landed right in the middle' in card:bad.append('pitchy karaoke')
        await pg.screenshot(path=f'{OUT}/kar_card_pitchy.png')
        await pg.evaluate('window.__pn=null')
        # 4) Stop button ends early and still scores
        await pg.click('[data-w=ksongs]');await pg.wait_for_timeout(400)
        await pg.evaluate('window.__off=0;window.__stopAt=null');await pg.click('[data-w=kara5]');await pg.wait_for_timeout(3300+9000)
        await pg.click('#kstop')
        if not await finish(pg,10):bad.append('stop did not score')
        await pg.wait_for_timeout(3200)
        hist=await pg.evaluate("JSON.parse(localStorage.getItem('pc.hist'))");print('history',[x['r'] for x in hist[:4]])
        if len([x for x in hist if x['a']=='Karaoke'])!=5 or 'stopped early' not in hist[0]['r']:bad.append('history')
        # grown-ups' room shows the karaoke take with the tune behind it
        await pg.click('[data-w=home]');await pg.wait_for_timeout(300)
        await pg.dispatch_event('#gate','pointerdown');await pg.wait_for_timeout(1700)
        title=await pg.text_content('#resTitle');bars=await pg.locator('#roll rect[fill="var(--sun)"]').count();print('grown-ups:',title,'| tune bars',bars)
        if not title.startswith('Karaoke: Ode to Joy') or bars<5:bad.append('grown-ups take')
        await pg.screenshot(path=f'{OUT}/kar_grown.png')
        print('errors',errs)
        if errs:bad.append('page errors')
        await b.close()
    print('FAILED: '+', '.join(bad) if bad else 'ALL PASS')
if __name__=="__main__":asyncio.run(main())
