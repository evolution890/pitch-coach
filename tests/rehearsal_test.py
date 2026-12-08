"""Rehearsal (Echo Songs), sing first, see after: while Piper sings a phrase nothing reacts to her
pitch (no bird, trail, glow, band, arrows, or stars on caught notes); the phrase ends when she goes
quiet, not when every note is caught; then the bird replays her path over the bubbles and the
notes she caught become stars. A simulated singer controlled by window.__v={f,g} (frequency,
loudness) sings Cuckoo."""
import os, asyncio, pathlib, sys, re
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
PRAISE=['Yes!','Perfect echo!','Super!','You did it!']
async def main():
    bad=[]
    def check(name,ok,info=''):
        print(('ok  ' if ok else 'BAD ')+name,info)
        if not ok:bad.append(name)
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page(viewport={'width':1024,'height':768})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=song]');await pg.wait_for_timeout(800)
        async def turn():
            for i in range(60):
                if await pg.text_content('#msg')=='Your turn!' and await pg.evaluate('window.__song.state')=='sing':return True
                await pg.wait_for_timeout(200)
            return False
        async def sing(m,g,ms):
            await pg.evaluate(f'window.__v={{f:{hz(m)},g:{g}}}');await pg.wait_for_timeout(ms)
        quiet=lambda:pg.evaluate('window.__v={f:0,g:0}')
        st=lambda k:pg.evaluate(f'window.__song.{k}')
        W=await pg.evaluate("document.querySelector('#cv').clientWidth")
        # 1) a perfect phrase: no live feedback while singing, then the reveal
        await pg.click('[data-w=song0]');check('your_turn',await turn())
        notes=await st('notes.map(n=>n.m)');print('phrase',notes)
        await sing(notes[0],.25,550)
        lit=await st('lit');S=await pg.evaluate('window.__scene');B=await pg.evaluate('window.__bird');sub=await pg.text_content('#sub')
        check('scored_silently',lit>=1,lit)
        check('no_stars_while_singing',S.get('stars')==0,S.get('stars'))
        check('bird_hidden',B.get('hidden') is True and not B.get('on'),B)
        check('no_arrows',not re.search('[▲▼]',sub),sub)
        check('spot_centre',S.get('spot') is not None and abs(S['spot']-W/2)<2,[S.get('spot'),W/2])
        await sing(notes[1]+1,.25,400);sub=await pg.text_content('#sub');check('no_arrows_off',not re.search('[▲▼]',sub),sub)
        # a breath mid-phrase doesn't end it
        await quiet();await pg.wait_for_timeout(600);check('breath_keeps_phrase',await st('state')=='sing',await st('state'))
        for m in notes[1:]:
            await sing(m,0,100);await sing(m,.25,550)
        await quiet()
        state=None
        for i in range(15):
            state=await st('state')
            if state=='show':break
            await pg.wait_for_timeout(100)
        check('show_on_quiet',state=='show',state)
        xs=[]
        for i in range(8):
            B=await pg.evaluate('window.__bird');xs.append(B.get('x'))
            if i==0:check('bird_shown_in_reveal',B.get('hidden') is not True,B)
            await pg.wait_for_timeout(200)
        check('bird_flies_right',xs[0] is not None and xs[-1] is not None and xs[-1]>xs[0]+50,xs)
        S=await pg.evaluate('window.__scene');check('stars_after',S.get('stars')==len(notes),[S.get('stars'),len(notes)])
        await pg.screenshot(path='/tmp/rehearsal_reveal.png')
        msgs=[]
        for i in range(30):
            m=await pg.text_content('#msg');msgs.append(m)
            if m in PRAISE:break
            await pg.wait_for_timeout(100)
        check('praise_after',msgs[-1] in PRAISE,msgs[-3:])
        # 2) only the first note, then quiet: the phrase ends anyway and she gets another listen
        await pg.click('#spick');await pg.wait_for_timeout(400);await pg.click('[data-w=song0]');await turn()
        notes=await st('notes.map(n=>n.m)')
        await sing(notes[0],.25,600);await quiet()
        seen=[]
        for i in range(50):
            s=await st('state');m=await pg.text_content('#msg')
            if not seen or seen[-1]!=(s,m):seen.append((s,m))
            if 'Let’s listen again' in m:break
            await pg.wait_for_timeout(100)
        check('miss_then_show',any(s=='show' for s,_ in seen),seen)
        check('miss_then_listen',seen[-1][1]=='Let’s listen again',seen)
        # 3) she never stops (a semitone off throughout): the cap ends the phrase
        await turn();notes=await st('notes.map(n=>n.m)');dur=await st('notes.reduce((a,n)=>a+n.b,0)')*500
        await pg.evaluate(f'window.__v={{f:{hz(notes[0]+1)},g:.25}}');t=0;state='sing'
        while t<dur*1.5+3000:
            state=await st('state')
            if state!='sing':break
            await pg.wait_for_timeout(200);t+=200
        await quiet();check('cap_ends_phrase',state=='show',[state,t,dur])
        await b.close()
    if errs:bad.append('page errors: '+'; '.join(errs))
    print('FAIL' if bad else 'PASS',bad);sys.exit(1 if bad else 0)
asyncio.run(main())
