"""Echo Songs, repeated notes: when a phrase has the same note several times in a row (Twinkle's
"Twin-kle twin-kle"), each one must be sung, not just the first. A simulated singer controlled by
window.__v={f,g} (frequency, loudness) checks: one long note lights only the first, a short gap
lights the next, a loudness dip (a new syllable, no silence) lights the next, and a very long hold
still moves on."""
import os, asyncio, pathlib, sys
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
INIT="""
(()=>{const AC=window.AudioContext;window.__v={f:0,g:0};
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 setInterval(()=>{const v=window.__v;if(v.f){o.frequency.value=v.f;o2.frequency.value=2*v.f}g.gain.setTargetAtTime(v.g,c.currentTime,.01)},10);
 return dst.stream};})();
"""
hz=lambda m:440*2**((m-69)/12)
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=song]');await pg.wait_for_timeout(800)
        await pg.click('[data-w=song4]')  # Twinkle: 0 0 7 7 9 9 7
        for i in range(40):
            if await pg.text_content('#msg')=='Your turn!':break
            await pg.wait_for_timeout(250)
        await pg.evaluate("window.__sg=()=>{const S=window.__song;return{lit:S.lit,ri:S.ri,notes:S.notes.map(n=>n.m),rep:S.runs.map(r=>r.rep)}}")
        st=await pg.evaluate('__sg()');print('phrase',st)
        if st['rep']!=[False,True,False,True,False,True,False]:bad.append('rep flags')
        m=st['notes']
        lit=lambda:pg.evaluate('__sg().lit')
        async def sing(n,g,ms):
            await pg.evaluate(f'window.__v={{f:{hz(n)},g:{g}}}');await pg.wait_for_timeout(ms)
        # 1) one steady 700 ms note: only the first "twin" lights
        await sing(m[0],.25,700);a=await lit();print('after one long note',a)
        if a!=1:bad.append(f'held note lit {a}, want 1')
        # 2) a short silence, then the same note again: the second lights
        await sing(m[0],0,150);await sing(m[1],.25,550);a=await lit();print('after gap + same note',a)
        if a!=2:bad.append(f'gap: lit {a}, want 2')
        # 3) next pitch, then a loudness dip (new syllable, no silence) on the same pitch
        await sing(m[2],.25,550);a=await lit();print('after G',a)
        if a!=3:bad.append(f'G: lit {a}, want 3')
        await sing(m[3],.07,120);await sing(m[3],.25,500);a=await lit();print('after dip + G again',a)
        if a!=4:bad.append(f'dip: lit {a}, want 4')
        # 4) a very long hold on a repeated note still moves on (no getting stuck)
        await sing(m[4],.25,550);a=await lit();print('after A',a)
        await sing(m[5],.25,1500);a=await lit();print('after long A hold',a)
        if a!=6:bad.append(f'long hold: lit {a}, want 6')
        await sing(m[6],0,150);await sing(m[6],.25,600);await pg.evaluate('window.__v={f:0,g:0}')
        # the phrase ends once she's quiet, then the reveal, then the praise
        for i in range(60):
            msg=await pg.text_content('#msg')
            if msg in ['Yes!','Perfect echo!','Super!','You did it!']:break
            await pg.wait_for_timeout(100)
        print('end message',msg)
        if msg not in ['Yes!','Perfect echo!','Super!','You did it!']:bad.append('phrase not caught: '+msg)
        await b.close()
    if errs:bad.append('page errors: '+'; '.join(errs))
    print('FAIL' if bad else 'PASS',bad);sys.exit(1 if bad else 0)
asyncio.run(main())
