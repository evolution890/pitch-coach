# Smarter take analysis: synthetic takes of Twinkle in D are fed straight into a Sing Along take, then one is sung
# through the simulated mic. Each checks the measure it targets and the report card Piper sees.
import os, asyncio, pathlib, json, re
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
INIT="""
(()=>{const AC=window.AudioContext;
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC(),o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 // window.__sing={t0,home,off,mel}: sing the melody ([semitones from home, beats]) at 0.5 s a beat, with short breaths
 setInterval(()=>{const S=window.__sing;if(!S){g.gain.value=0;return}let t=(performance.now()-S.t0)/1000/.5,on=false,m=0;
   if(t<0){g.gain.value=0;return}for(const[o,b]of S.mel){if(t<b){on=t<b-.12;m=S.home+o;break}t-=b}
   if(on){const f=440*2**((m+(S.off||0)/100-69)/12);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0},20);
 return dst.stream};})();
"""
# builds a take: pts every 25 ms like Sing Along records
MAKE="""(o)=>{const mel=[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2],[7,1],[7,1],[5,1],[5,1],[4,1],[4,1],[2,2],[7,1],[7,1],[5,1],[5,1],[4,1],[4,1],[2,2],[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]],P=[];let t=0,seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5};
  const total=mel.reduce((a,[_,b])=>a+b,0)*.5;let i=0,s2=11;const sg=()=>{s2=(s2*16807)%2147483647;return s2/2147483647<.5?-1:1};
  for(const[off,b]of mel){const d=b*.5,mid=62+off+((o.wrong||[]).includes(i)?(o.wrongBy||1):0);
    const po=o.pitchy&&((i%(o.every||3)===0)===!!o.invert)?sg()*o.pitchy*(.7+.3*(sg()+1)/2):0;
    for(let x=0;x<d;x+=.025){const tt=t+x;let m=null;
      if(x<d-.08){const c=(o.flat||0)+(o.sink||0)*tt/total+po+(o.hunt&&i%2===0&&x<.15?45:0)+(o.vibEnd&&i===o.vibEnd&&x>.1?35*Math.sin(2*Math.PI*5*x):0);m=mid+c/100+rnd()*.06;
        if(o.scoop&&x<.2)m-=1.2*(1-x/.2)}
      P.push({t:tt,m})}t+=d;i++}
  return P}"""
async def run(pg,fn,arg=None):
    # page scripts share the app's top-level scope (Playwright's evaluate doesn't see its let/const)
    await pg.add_script_tag(content=f"try{{window.__r=({fn})({json.dumps(arg)})}}catch(e){{window.__r={{error:String(e)}}}}")
    return await pg.evaluate('window.__r')
CASES=[
 ('in tune',{},dict(drift=(-15,15),out=0,scoops=0,stars=3,good='🎯',tip='🚀',lvl='steady')),
 ('pitchy',{'pitchy':38},dict(drift=(-40,40),out=0,nogood='🎯',tip='🏹',tipAlt='🎈🤫',lvl='pitchy')),
 ('a little pitchy',{'pitchy':38,'every':5,'invert':1},dict(drift=(-25,25),out=0,tip='🏹',tipAlt='🎈🤫',lvl='a little pitchy')),
 ('lands off then slides',{'hunt':True},dict(drift=(-15,15),out=0,nogood='🎯',tip='🦉',lvl='pitchy')),
 ('20 cents flat',{'flat':-20},dict(drift=(-15,15),off=(-28,-12),out=0,scoops=0,stars=3,good='🏠',tip='🚀')),
 ('sinking 80 cents',{'sink':-80},dict(drift=(-100,-55),out=0,stars=3,tip='🎈')),
 ('two wrong notes',{'wrong':[2,11],'wrongBy':1},dict(drift=(-15,15),out=2,tip='👂')),
 ('scoops',{'scoop':True},dict(drift=(-15,15),out=0,scoopsMin=20,tip='🐸')),
]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        bad=[]
        for vw,vh,tag in [(1024,768,'ipad'),(390,844,'phone')]:
            pg=await b.new_page(viewport={'width':vw,'height':vh});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
            await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
            for name,o,want in (CASES if tag=='ipad' else CASES[1:2]+CASES[6:7]):
                res=await run(pg,"""(o)=>{const P=("""+MAKE+""")(o);const r=simTake(P),a=analyze(r),c=r.card;return{key:a.name,off:a.off,drift:a.drift,self:a.inTuneSelf,piano:stats(r).inTune,out:a.outs.length,scoops:a.scoops,notes:a.notes.length,wob:a.wob,stars:c.stars,good:c.good.map(g=>g[0]),tip:c.tip[0],lvl:a.pitch.lvl,shaky:a.pitch.shaky,pn:a.pitch.n,hunts:a.pitch.hunts,spread:a.pitch.spread}}""",o)
                await pg.wait_for_timeout(2900)  # sticker pop-up may come first
                card=await pg.inner_text('#win');vis=await pg.is_visible('#win .rc')
                if res is None:print(errs);break
                print(tag,name,{k:(round(v,2) if isinstance(v,float) else v) for k,v in res.items()})
                f=[]
                if res['key']!='D major':f.append('key')
                lo,hi=want['drift'];f+=[] if lo<=res['drift']<=hi else ['drift']
                if 'off' in want and not want['off'][0]<=res['off']<=want['off'][1]:f.append('off')
                if 'out' in want and res['out']!=want['out']:f.append('out')
                if 'scoops' in want and res['scoops']!=want['scoops']:f.append('scoops')
                if 'scoopsMin' in want and res['scoops']<want['scoopsMin']:f.append('scoops')
                if 'stars' in want and res['stars']!=want['stars']:f.append('stars')
                if 'good' in want and want['good'] not in res['good']:f.append('good')
                if res['tip']!=want['tip'] and res['tip'] not in list(re.findall(r'.',want.get('tipAlt',''))):f.append('tip')
                if 'lvl' in want and res['lvl']!=want['lvl']:f.append('pitch level')
                if 'nogood' in want and want['nogood'] in res['good']:f.append('praised pitchy notes')
                if not vis or (res['tip'] not in card and res['tip'] not in '🎈🤫') or 'Try this next' not in card.replace('TRY THIS NEXT','Try this next') or 'Hear me' not in card:f.append('card shown')
                if re.search(r'\d',card):f.append('numbers on card')
                if f:bad.append(f'{tag} {name}: {f}')
                await pg.screenshot(path=f'/tmp/shots/take_{tag}_{name.replace(" ","_")}.png')
                await pg.click('[data-w=again]');await pg.wait_for_timeout(200)
            if tag=='ipad':
                # Practise it!: which note gets picked (practicePick) and the words for it (noteTip)
                PICK="""(o)=>{const P=("""+MAKE+""")(o);const r=simTake(P,true),a=analyze(r),p=practicePick(r),[lo,hi]=rangeLoHi();
                  return p?{why:p.why,k:p.k,nk:a.notes[p.i].k,wob:a.notes[p.i].wobM,lo,hi,nb:p.nb,model:!!p.model,tip:noteTip(p)}:null}"""
                await pg.evaluate("localStorage.setItem('pc.range',JSON.stringify({lo:55,hi:74}))")
                for name,o,want in [('in tune',{},None),('20 cents flat',{'flat':-20},None),('pitchy',{'pitchy':38},('low','high')),
                                    ('lands off then slides',{'hunt':True},('hunt',)),('wobbly end',{'vibEnd':13},('wobbleEnd',))]:
                    pk=await run(pg,PICK,o);print('pick',name,pk)
                    if want is None:
                        if pk is not None:bad.append(f'pick {name}: expected none')
                        continue
                    if pk is None or 'error' in pk:bad.append(f'pick {name}: {pk}');continue
                    if pk['why'] not in want:bad.append(f'pick {name}: why {pk["why"]}')
                    if not pk['lo']<=pk['k']<=pk['hi'] or pk['k']%12!=pk['nk']%12:bad.append(f'pick {name}: k')
                    if pk['k'] not in pk['nb'] or not 1<=len(pk['nb'])<=3:bad.append(f'pick {name}: nb')
                    if re.search(r'\d',pk['tip'][1]):bad.append(f'pick {name}: digits in tip')
                    if name=='wobbly end' and not (pk['wob'] or 0)>20:bad.append('pick wobbly end: wob')
                # no saved range: the target sits in the octave nearest the middle of 60-67 (RF3)
                pk=await run(pg,"(o)=>{localStorage.removeItem('pc.range');const P=("+MAKE+")(o);const r=simTake(P,true),a=analyze(r),p=practicePick(r);return p&&{k:p.k,nk:a.notes[p.i].k}}",{'pitchy':38})
                print('pick no range',pk)
                if not pk or 'error' in pk or pk['k']%12!=pk['nk']%12 or abs(pk['k']-63.5)>6:bad.append('pick no range')
                # grown-ups' room shows the new tiles, circles notes outside the key, and the report has the key line
                await run(pg,"(o)=>{const P=("+MAKE+")(o);simTake(P,true)}",{'wrong':[2,11]})
                await pg.click('#back')
                box=await pg.query_selector('#gate');bb=await box.bounding_box()
                await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(400)
                tiles=await pg.inner_text('#tiles');circles=await pg.locator('#roll ellipse').count();notes=await pg.inner_text('#notes');tips=await pg.inner_text('#tips')
                print('tiles:',tiles.replace('\n',' | '));print('circles',circles,'| tips:',tips.replace('\n',' | ')[:300])
                if 'in tune with herself' not in tiles or 'D' not in tiles:bad.append('tiles')
                if circles!=2:bad.append('circles')
                if 'not in her key' not in notes:bad.append('held note flag')
                if 'outside her key' not in tips.lower() and 'Notes outside' not in tips:bad.append('tips')
                await pg.context.grant_permissions(['clipboard-read','clipboard-write'])
                await pg.click('#copy');await pg.wait_for_timeout(300)
                rep=await pg.evaluate('navigator.clipboard.readText()');line=[l for l in rep.split('\n') if l.startswith('Last take key')]
                print(line)
                if not line or 'D major' not in line[0] or '2 held notes outside' not in line[0]:bad.append('report')
                await pg.screenshot(path='/tmp/shots/take_grown.png',full_page=True)
                # live: sing Twinkle through the simulated mic, 20 cents flat, and record it
                await pg.click('#gBack');await pg.click('[data-go=sing]');await pg.wait_for_timeout(900)
                await pg.click('#rec')
                await run(pg,"()=>{window.__sing={t0:performance.now()+300,home:62,off:-20,mel:[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2],[7,1],[7,1],[5,1],[5,1],[4,1],[4,1],[2,2],[7,1],[7,1],[5,1],[5,1],[4,1],[4,1],[2,2],[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]].slice(0,14)}}")
                await pg.wait_for_timeout(8000);await pg.click('#rec');await pg.evaluate('window.__sing=null');await pg.wait_for_timeout(3000)
                live=await run(pg,"(()=>{const r=lastTake(),a=analyze(r);return{lvl:a.pitch.lvl,spread:a.pitch.spread,shaky:a.pitch.shaky,key:a.name,off:a.off,drift:a.drift,self:a.inTuneSelf,scoops:a.scoops,notes:a.notes.length,out:a.outs.length,tip:r.card.tip[0],good:r.card.good.map(g=>g[0])}})")
                print('live mic',live)
                if live['key']!='D major' or live['lvl']!='steady' or not -30<=live['off']<=-10 or live['scoops'] or live['out']:bad.append('live mic')
                await pg.screenshot(path='/tmp/shots/take_live.png')
            if errs:bad.append(f'{tag} page errors {errs}')
            await pg.close()
        await b.close()
        print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
