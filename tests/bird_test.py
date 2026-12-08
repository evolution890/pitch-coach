"""The bird follows her voice quickly, and shows when she is on the note. Piper kept moving her voice
up and down chasing the bird (Dec 2026): it reached a pitch change ~170 ms late, so by the time she
reacted it showed where she had been. A simulated singer (window.__set(midi, loudness)) checks:
  1) Sing Along: after a 30-cent to 2-semitone change the bird gets 90% of the way in under 135 ms (median),
     and on a steady note it stays still (spread under 3 cents).
  2) Catch the Star and Karaoke (Echo Songs hides the bird while she sings): window.__bird.on is true while she is within the note's
     tolerance and false when she is a semitone off, so the bird glows and the band turns green.
window.__bird = {m, on} is set where the bird is drawn."""
import os, asyncio, pathlib, sys, statistics
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
INIT="""
(()=>{const AC=window.AudioContext;window.__blog=[];
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 window.__set=(m,gain)=>{const f=440*2**((m-69)/12),t=c.currentTime;o.frequency.setValueAtTime(f,t);o2.frequency.setValueAtTime(2*f,t);g.gain.setValueAtTime(gain,t);return performance.now()};
 return dst.stream};
 (function f(){const b=window.__bird;if(b)window.__blog.push([performance.now(),b.m,b.on]);if(window.__blog.length>4000)window.__blog.shift();requestAnimationFrame(f)})();})();
"""
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
        # 1) Sing Along: how quickly the bird follows
        await pg.click('[data-go=sing]');await pg.wait_for_timeout(1200)
        steps=[]
        for m,ms in [(60,1500),(60.5,900),(60,900),(62,900),(61.7,900)]:
            steps.append((await pg.evaluate(f'__set({m},.25)'),m));await pg.wait_for_timeout(ms)
        log=await pg.evaluate('__blog')
        if not log:bad.append('no window.__bird')
        else:
            hits=[]
            for (t,m),(t2,_) in zip(steps[1:],steps[2:]+[(1e18,0)]):
                prev=[s for s in steps if s[0]<t][-1][1];goal=prev+.9*(m-prev)
                hit=next((r[0]-t for r in log if r[0]>=t and r[1] is not None and ((r[1]>=goal) if m>prev else (r[1]<=goal))),None)
                print(f'{prev}->{m}: bird 90% after {hit and round(hit)} ms')
                hits.append(hit if hit is not None else 9999)
            # it used to take ~170 ms; the median step must now be under 135 ms (timing is noisy when suites run in parallel)
            md=statistics.median(hits);print(f'median {md:.0f} ms')
            if md>135:bad.append(f'slow bird: median {md:.0f} ms')
            t0=steps[0][0];steady=[r[1] for r in log if t0+600<r[0]<steps[1][0] and r[1] is not None]
            sp=statistics.pstdev(steady)*100 if len(steady)>5 else 99;print(f'steady spread {sp:.2f} cents over {len(steady)} frames')
            if sp>3:bad.append(f'jumpy on a steady note: {sp:.1f} cents')
        await pg.evaluate('__set(60,0)');await pg.click('#back') if await pg.locator('#back:visible').count() else None
        async def onoff(target_js,label):
            m=await pg.evaluate(target_js)
            if m is None:bad.append(f'{label}: no target on window.__bird');return
            await pg.evaluate(f'__set({m}+.1,.25)');await pg.wait_for_timeout(250);a=await pg.evaluate('window.__bird&&window.__bird.on')
            await pg.evaluate(f'__set({m}+1,.25)');await pg.wait_for_timeout(250);c=await pg.evaluate('window.__bird&&window.__bird.on')
            await pg.evaluate(f'__set({m},0)');print(f'{label}: on the note {a}, a semitone off {c}')
            if a is not True or c is not False:bad.append(f'{label} glow: on={a} off={c}')
        # 2a) Echo Songs
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=song]');await pg.wait_for_timeout(800);await pg.click('[data-w=song0]')
        for i in range(40):
            if await pg.text_content('#msg')=='Your turn!':break
            await pg.wait_for_timeout(250)
        # Rehearsal (Dec 2026): nothing reacts to her pitch while she sings, so no bird and no glow, on the note or off
        m=await pg.evaluate('window.__song.runs[window.__song.ri].m')
        await pg.evaluate(f'__set({m}+.1,.25)');await pg.wait_for_timeout(250);B=await pg.evaluate('window.__bird')
        await pg.evaluate(f'__set({m},0)');print('Echo Songs while singing',B)
        if not(B and B.get('hidden') is True and not B.get('on')):bad.append(f'Echo Songs: bird shown while singing {B}')
        # 2b) Catch the Star
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=game]');await pg.wait_for_timeout(800)
        for i in range(40):
            if await pg.evaluate('window.__bird&&window.__bird.t!=null'):break
            await pg.wait_for_timeout(250)
        await pg.wait_for_timeout(2200);await onoff('window.__bird?window.__bird.t:null','Catch the Star')
        # 2c) Karaoke: sing the note under the now line
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=kara]');await pg.wait_for_timeout(800);await pg.click('[data-w=kara0]')
        await pg.wait_for_timeout(3600)
        nowm="(()=>{const K=window.__kara,s=(performance.now()-K.t0)/1000,n=K.notes.find(n=>s>=n.t0&&s<n.t1);return n.m})()"
        for i in range(20):
            if await pg.evaluate("(()=>{const K=window.__kara,s=(performance.now()-K.t0)/1000;return K.notes.some(n=>s>=n.t0&&n.t1-s>.6)})()"):break
            await pg.wait_for_timeout(50)
        await onoff(nowm,'Karaoke')
        await b.close()
    if errs:bad.append('page errors: '+'; '.join(errs))
    print('FAIL' if bad else 'PASS',bad);sys.exit(1 if bad else 0)
asyncio.run(main())
