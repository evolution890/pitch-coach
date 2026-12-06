"""Echo Songs + sticker book. A simulated singer records the notes the app plays for each
phrase, then sings them back in order when the app says "Your turn!"."""
import os, asyncio, pathlib, sys
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
INIT="""
(()=>{const AC=window.AudioContext;window.__played=[];
const orig=AC.prototype.createOscillator;AC.prototype.createOscillator=function(){const o=orig.call(this);
 if(this!==window.__singCtx){const fp=o.frequency;const d=Object.getOwnPropertyDescriptor(AudioParam.prototype,'value');
  Object.defineProperty(fp,'value',{set(v){if(o.type==='triangle'||(o.type==='sine'&&o.detune.value<0))window.__played.push(v);d.set.call(fp,v)},get(){return d.get.call(fp)}})}return o};
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();window.__singCtx=c;const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 let last='',phrase=[],t0=0;
 setInterval(()=>{const m=document.querySelector('#msg').textContent;
  if(m!==last){if(/Listen/.test(m))window.__played=[];if(m==='Your turn!'){phrase=window.__played.slice();t0=performance.now()}last=m}
  const i=Math.floor((performance.now()-t0)/600),gap=(performance.now()-t0)%600>540;
  if(m!=='Your turn!'&&!/Hold|♪/.test(m)){g.gain.value=0;return}
  if(phrase.length&&i<phrase.length&&!gap){const f=phrase[i]*Math.pow(2,(window.__off||0)/1200);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0},20);
 return dst.stream};})();
"""
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT)
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.evaluate("localStorage.setItem('pc.stars','2')");await pg.reload();await pg.wait_for_timeout(400)
        await pg.screenshot(path=f'{OUT}/s_home.png')
        await pg.click('[data-go=song]');await pg.wait_for_timeout(800)
        await pg.screenshot(path=f'{OUT}/s_pick.png')
        n=await pg.locator('.songb').count();print('songs in picker',n)
        if n!=6:bad.append('picker')
        await pg.click('[data-w=song0]');await pg.wait_for_timeout(2600)
        cw=await pg.get_attribute('#cv','data-words');print('cuckoo words',cw)
        if cw!='Cuck-|oo':bad.append('built-in words')
        await pg.screenshot(path=f'{OUT}/s_listen.png')
        msgs=set()
        for i in range(90):
            msgs.add(await pg.text_content('#msg'))
            if i==12:await pg.screenshot(path=f'{OUT}/s_sing.png')
            if await pg.is_visible('#stkPop') or (await pg.is_visible('.winbox:not(.wide)') and await pg.is_visible('#win')):break
            await pg.wait_for_timeout(400)
        await pg.wait_for_timeout(300);pop=await pg.is_visible('#stkPop') and not await pg.is_visible('#win');await pg.screenshot(path=f"{OUT}/s_pop.png");await pg.wait_for_timeout(3000);await pg.screenshot(path=f"{OUT}/s_win.png")
        print('cuckoo:',await pg.text_content('#winH'),'|',await pg.text_content('#winP'),'| stars',await pg.text_content('.starN'),'| pop came first',pop,'| card after',await pg.is_visible('#win'))
        print('messages seen',sorted(msgs))
        if await pg.text_content('#winH')!='Superstar!':bad.append('cuckoo not perfect')
        if not pop or not await pg.is_visible('#win'):bad.append('sticker pop / win card order')
        # second song, singer 3 semitones off: should retry, then move on kindly
        await pg.click('[data-w=songs]');await pg.wait_for_timeout(500)
        best=await pg.text_content('[data-w=song0] small');print('best stars shown for cuckoo',best)
        await pg.evaluate('window.__off=300');await pg.click('[data-w=song1]')
        seen=[]
        for i in range(60):
            m=await pg.text_content('#msg')
            if not seen or seen[-1]!=m:seen.append(m)
            if 'Good try!' in seen:break
            await pg.wait_for_timeout(500)
        print('off-key flow',seen)
        if 'Let’s listen again' not in seen or 'Good try!' not in seen:bad.append('retry flow')
        # a long song with repeated notes, sung a little flat (20 cents): should still be caught
        await pg.evaluate('window.__off=-20');await pg.click('#spick');await pg.wait_for_timeout(400);await pg.click('[data-w=song4]')
        for i in range(200):
            if await pg.is_visible('#win') and not await pg.is_visible('.winbox.wide'):break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(3000)
        print('twinkle:',await pg.text_content('#winH'),'|',await pg.text_content('#winP'))
        if await pg.text_content('#winH')!='Superstar!':bad.append('twinkle')
        await pg.click('#back');await pg.wait_for_timeout(300)
        print('new dot',await pg.is_visible('#newDot'))
        if not await pg.is_visible('#newDot'):bad.append('new dot')
        await pg.click('#bookBtn');await pg.wait_for_timeout(700)
        await pg.screenshot(path=f'{OUT}/s_book.png')
        got=await pg.locator('#stk .stk').count();stars=int(await pg.text_content('.starN'));print('stickers in book',got,'stars',stars)
        if got!=stars//3:bad.append('sticker count')
        await pg.click('#pNext');await pg.wait_for_timeout(200);await pg.screenshot(path=f'{OUT}/s_book2.png')
        await pg.click('#bBack');await pg.wait_for_timeout(200)
        if await pg.is_visible('#newDot'):bad.append('dot not cleared')
        # song keys: Piper taps Lower in a song; the phrase replays a half step down and the key is kept
        await pg.evaluate("localStorage.setItem('pc.range',JSON.stringify({lo:57,hi:74}))")
        await pg.click('[data-go=song]')
        await pg.wait_for_timeout(800);await pg.evaluate('window.__off=0');await pg.click('[data-w=song1]')
        for i in range(30):
            if await pg.text_content('#msg')=='Your turn!':break
            await pg.wait_for_timeout(200)
        f0=await pg.evaluate('window.__played.slice()')
        await pg.screenshot(path=f'{OUT}/s_keybtns.png')
        await pg.click('#skeyDn')
        for i in range(30):
            if await pg.text_content('#msg')=='Your turn!':break
            await pg.wait_for_timeout(200)
        f1=await pg.evaluate('window.__played.slice()');keys=await pg.evaluate("localStorage.getItem('pc.keys')")
        ratio=f0[0]/f1[0] if f0 and f1 else 0;print('lower: first note',round(f0[0],1) if f0 else None,'->',round(f1[0],1) if f1 else None,'keys',keys)
        if abs(ratio-2**(1/12))>.002 or keys!='{"1":-1}':bad.append('key lower')
        await pg.click('#back');await pg.wait_for_timeout(300)
        box=await pg.query_selector('#gate');bb=await box.bounding_box()
        await pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(300)
        row=pg.locator('#keyList .keyrow').nth(1);t0=await row.text_content();print('keys row',t0)
        if '1 half step lower' not in t0:bad.append('keys row')
        await row.locator('[data-kd="1"]').click();await row.locator('[data-kd="1"]').click();t1=await pg.locator('#keyList .keyrow').nth(1).text_content();print('after 2x higher',t1)
        if '1 half step higher' not in t1:bad.append('keys higher')
        await pg.locator('#keyList .keyrow').nth(1).locator('[data-kr]').click()
        if await pg.evaluate("localStorage.getItem('pc.keys')")!='{}':bad.append('keys auto')
        await pg.locator('#keyList').scroll_into_view_if_needed();await pg.screenshot(path=f'{OUT}/s_keys.png')
        ph=await b.new_page(viewport={'width':390,'height':844});await ph.goto(URL);await ph.wait_for_timeout(300);await ph.screenshot(path=f'{OUT}/s_phone.png')
        pt=await b.new_page(viewport={'width':820,'height':1180});await pt.goto(URL);await pt.wait_for_timeout(300);await pt.screenshot(path=f'{OUT}/s_portrait.png')
        print('errors',errs)
        if errs:bad.append('js errors')
        await b.close()
    print('PASS' if not bad else f'FAIL {bad}');sys.exit(1 if bad else 0)
if __name__=="__main__":asyncio.run(main())
