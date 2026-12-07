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
        # C. the drill, sung through the simulated mic: try 1 is 80 cents low (no hit, hint says up), tries 2 and 3 are right on,
        # then the pattern is sung back in order
        await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(300)
        stars0=int(await pg.evaluate("document.querySelector('.starN').textContent"))
        await pg.add_script_tag(content="""window.__saw={up:false,say:[]};setInterval(()=>{if(window.__drv===false)return;const P=window.__prac;if(!P||P.state!=='sing'){window.__voice=null;return}
          if(P.hint==='up')window.__saw.up=true;if(P.step==='pat'&&P.bx!=null){window.__saw.bxs=window.__saw.bxs||{};window.__saw.bxs[P.pi]=[P.bx,P.tx]}const t=document.querySelector('#msg').textContent;if(!window.__saw.say.includes(t))window.__saw.say.push(t);
          window.__voice={m:P.step==='note'?P.k+(P.tries===0?-.8:0):P.nb[Math.min(P.pi,P.nb.length-1)]}},30)""")
        await pg.click('.rc-try [data-w=prac]');await pg.wait_for_timeout(600)
        if await pg.is_visible('#win'):bad.append('drill kept the card open')
        if not await pg.is_visible('#pquit'):bad.append('drill controls')
        await pg.wait_for_timeout(4000);await pg.screenshot(path=f'{OUT}/prac_drill.png')
        done=False
        for i in range(120):
            if await pg.is_visible('#win') and 'stronger' in (await pg.inner_text('#winH')) or await pg.is_visible('#win') and 'practice' in (await pg.inner_text('#winH')).lower():done=True;break
            await pg.wait_for_timeout(500)
        st=await pg.evaluate("({hits:window.__prac.hits,lit:window.__prac.lit,plit:window.__prac.plit,nb:window.__prac.nb.length,ptries:window.__prac.ptries,step:window.__prac.step})")
        saw=await pg.evaluate("window.__saw");print('drill',done,st,saw)
        if not done:bad.append('drill never finished')
        if st['hits']!=2 or st['lit']!=[False,True,True]:bad.append(f'hits {st}')
        if not all(st['plit']) or len(st['plit'])!=st['nb']:bad.append(f'pattern {st}')
        if not saw['up']:bad.append('no higher hint on the low try')
        bxs=saw.get('bxs') or {}
        print('pattern bird x by note',bxs)
        if len(bxs)<2:bad.append(f'pattern bird x not seen {bxs}')
        else:
            ks=sorted(bxs,key=int);xs=[bxs[k][0] for k in ks];ts=[bxs[k][1] for k in ks]
            # the bird travels along the notes left to right, and sits on the note she is singing (not stuck at one x)
            if not all(b>a+20 for a,b in zip(xs,xs[1:])):bad.append(f'bird does not move horizontally {xs}')
            if any(abs(b-t)>40 for b,t in zip(xs,ts)):bad.append(f'bird not at its note {xs} {ts}')
        if any(re.search(r'\d',t) for t in saw['say']):bad.append(f'digits in drill messages {saw["say"]}')
        card=await pg.inner_text('#win');print('done card',card.replace('\n',' | '))
        if re.search(r'\d',card):bad.append('digits on the done card')
        stars1=int(await pg.evaluate("document.querySelector('.starN').textContent"))
        if stars1-stars0!=1:bad.append(f'stars {stars0}->{stars1}')
        h=await pg.evaluate("JSON.parse(localStorage.getItem('pc.hist')||'[]')[0]");print('hist',h)
        if not h or h['a']!='Practise it' or '2 of 3' not in h['r']:bad.append(f'hist {h}')
        await pg.screenshot(path=f'{OUT}/prac_done.png')
        # review fix 1: done card -> My notes -> Back -> Again must land in Sing Along, not a half-drill
        await pg.click('#winRow [data-w=notes]');await pg.wait_for_timeout(400);await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(300)
        await pg.click('#winRow [data-w=again]');await pg.wait_for_timeout(300)
        back=await pg.evaluate("({rec:!!document.querySelector('#rec')&&document.querySelector('#rec').offsetParent!==null,quit:!!document.querySelector('#pquit'),title:document.querySelector('#title').textContent})")
        print('back to Sing Along',back)
        if not back['rec'] or back['quit'] or back['title']!='Sing Along':bad.append(f'stuck in drill mode after My notes > Back > Again {back}')
        # review fix 2: Next pressed while the first "hear it" is still waiting for her audio must not start a second sequence
        await feed(pg,{'low':[2,3,11]});await pg.click('.rc-try [data-w=prac]');await pg.wait_for_timeout(300)
        await run(pg,"()=>{pracClear();pracStart();pracSkip();return 1}");await pg.wait_for_timeout(1900)
        stale=await pg.evaluate("({state:window.__prac.state,step:window.__prac.step})");print('after Next during decode',stale)
        if stale['step']!='pat' or stale['state']!='hear':bad.append(f'stale hear-it restarted a sequence {stale}')
        await pg.click('#pquit');await pg.wait_for_timeout(400);await feed(pg,{'low':[2,3,11]});await pg.click('.rc-try [data-w=prac]');await pg.wait_for_timeout(300)
        await pg.evaluate('window.__drv=false')
        # the bird sits where she is singing, on the octave nearest the target (a child often sings an octave off, and the app accepts that)
        await pg.add_script_tag(content="""setInterval(()=>{const P=window.__prac;window.__voice=(P&&P.state==='sing'&&window.__off!=null)?{m:P.k+window.__off}:null},30)""")
        for off,expect in ((-12,0),(-9,-3),(3,-3)):
            await run(pg,"()=>{pracStart();return 1}");await pg.evaluate(f"window.__off={off}")
            for i in range(60):
                if (await pg.evaluate("window.__prac.state"))=='sing':break
                await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(750)
            m=await pg.evaluate("({cur:window.__prac.cur,k:window.__prac.k,by:window.__prac.by,ty:window.__prac.ty,pps:window.__prac.pps,st:window.__prac.state})")
            semis=(m['by']-m['ty'])/m['pps']
            print('cur',m['cur'],'k',m['k']);print('bird',off,'->',round(semis,2),'semitones below the target line, want',expect,m['st'])
            if abs(semis-expect)>.6:bad.append(f'bird at {semis:.1f} semitones for a voice {off} away (want {expect})')
            await pg.evaluate("window.__off=null")
        await pg.evaluate("window.__off=null")
        # again, then leave in the middle of a try (RF5)
        await pg.evaluate("window.__prac.state")
        await run(pg,"()=>{pracStart();return 1}")
        for i in range(60):
            if (await pg.evaluate("window.__prac.state"))=='sing':break
            await pg.wait_for_timeout(300)
        await pg.click('#pquit');await pg.wait_for_timeout(600)
        stopped=await run(pg,"()=>({s:window.__prac.state,m:window.__mute()<=performance.now()+50,rec:!!document.querySelector('#rec')})")
        print('after quit',stopped)
        if not await pg.is_visible('#win .rc') or stopped['s']!='idle' or not stopped['m'] or not stopped['rec']:bad.append(f'quit {stopped}')
        await feed(pg,{})
        if await pg.locator('.rc-try [data-w=prac]').count():bad.append('Practise it! offered for an all-steady take (RF1)')
        await pg.click('#winRow [data-w=notes]');await pg.wait_for_timeout(400)
        cl=await pg.evaluate("[...document.querySelectorAll('#winX .bub')].map(b=>b.className)");print('steady take bubbles',set(cl))
        if not cl or any('gold' not in c.split() for c in cl):bad.append(f'all-steady take is not all gold {set(cl)}')
        if 'Every note was lovely' not in await pg.inner_text('#win'):bad.append('steady take header')
        await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(300)
        await pg.click('[data-w=again]');await pg.wait_for_timeout(200)
        # D. the grown-ups' report names the practice note, and history has the drill
        await feed(pg,{'low':[2,3,11]})
        await pg.click('#back');bb=await (await pg.query_selector('#gate')).bounding_box()
        await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(500)
        await ctx.grant_permissions(['clipboard-read','clipboard-write']);await pg.click('#copy');await pg.wait_for_timeout(400)
        rep=await pg.evaluate('navigator.clipboard.readText()');pl=[l for l in rep.split('\n') if l.startswith('Practice note')];print(pl)
        if not pl or 'low' not in pl[0]:bad.append('report practice-note line')
        if 'Practise it' not in rep:bad.append('report history line')
        if errs:bad.append(f'page errors {errs}')
        await b.close()
    print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
