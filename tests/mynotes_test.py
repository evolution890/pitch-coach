"""My notes, line by line: the take is split into lines (phrases between breaths), each note gets one picture
(⭐ clean, 🐸 slid in, ⬆/⬇ settled low/high, 〰️ wobbly middle, 🎈 sagged at the end, 🎵 not judged), each line one tip or praise.
Groups: measure lines kara page grown (default: all).
Takes are synthetic pitch points made by PHR() below and fed through simTake / karaScore."""
import os, sys, asyncio, pathlib, json, re
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp/mynotes');os.makedirs(OUT,exist_ok=True)
GROUPS=sys.argv[1:] or ['measure','lines','kara','page','grown']
# o.ph: phrases, each a list of [midi, beats] (0.5 s a beat); 0.08 s quiet between notes, o.gap (0.5 s) between phrases.
# o.fx: {"p,n": effect} with scoop (first 0.18 s glides up from a semitone below), sag (last 0.25 s falls to -70 cents),
# wob (+-40 cents at 6 Hz), low (-35 cents), slide (no quiet after it; its last 0.06 s glides to the next note), stop (voice stops 0.5 s early).
# Returns {P: pts every 25 ms, N: [{p,n,t0,t1,m}]}.
PHR="""(o)=>{const P=[],N=[],fx=o.fx||{},gap=o.gap??.5;let t=0,seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5};
  o.ph.forEach((ph,p)=>{ph.forEach(([m,b],n)=>{const d=b*.5,f=fx[p+','+n],nx=ph[n+1]?ph[n+1][0]:m,end=f==='slide'?d:f==='stop'?d-.5:d-.08;
    N.push({p,n,t0:t,t1:t+end,m});
    for(let x=0;x<d-1e-9;x+=.025){let v=null;if(x<end){v=m+(o.off||0)+rnd()*.06;
        if(f==='scoop'&&x<.18)v-=1-x/.18;if(f==='sag'&&x>end-.25)v-=.7*(x-(end-.25))/.25;if(f==='wob')v+=.4*Math.sin(2*Math.PI*6*x);if(f==='low')v-=.35;
        if(f==='slide'&&x>end-.06)v+=(nx-m)*(x-(end-.06))/.06}
      P.push({t:t+x,m:v})}t+=d});
    if(p<o.ph.length-1)for(let x=0;x<gap;x+=.025)P.push({t:t+x,m:null});t+=p<o.ph.length-1?gap:0});
  return{P,N}}"""
TW1=[[62,2],[62,2],[69,2],[69,2],[71,2],[71,2],[69,4]]
TW2=[[67,2],[67,2],[66,2],[66,2],[64,2],[64,2],[62,4]]
FOUR=lambda a,b,c,d:[[a,2],[b,2],[c,2],[d,2]]
bad=[]
def check(name,ok,info=''):
    print(('PASS ' if ok else 'FAIL ')+name,'' if ok else info)
    if not ok:bad.append(name)
async def run(pg,fn,arg=None):
    await pg.add_script_tag(content=f"try{{window.__r=({fn})({json.dumps(arg)})}}catch(e){{window.__r={{error:String(e)+' '+e.stack}}}}")
    r=await pg.evaluate('window.__r')
    if isinstance(r,dict) and 'error' in r:print('JS error:',r['error'][:300])
    return r
# note fields for each generated note (matched by start time and pitch)
NOTES="""(o)=>{const G=("""+PHR+""")(o),r=simTake(G.P,true),an=analyze(r);
  return G.N.map(g=>{const n=an.notes.find(x=>Math.abs(x.t0-g.t0)<.2&&x.k===g.m);return n?{p:g.p,n:g.n,wobM:n.wobM,sag:n.sag,c:n.c,shaky:!!(n.offc||n.hunt||(n.wobM!=null&&n.wobM>20))}:{p:g.p,n:g.n,missing:true}})}"""

async def measure(pg):
    r=await run(pg,NOTES,{'ph':[TW1,TW2]})
    if isinstance(r,dict):return check('measure runs',False,r)
    long=[x for x in r if not x.get('missing') and x['wobM'] is not None]
    check('measure clean: no wobble, no sag',len(long)>=10 and all(x['wobM']<12 and x['sag'] is False for x in long),r)
    r=await run(pg,NOTES,{'ph':[FOUR(62,64,66,67)],'fx':{'0,1':'wob'}})
    w=r[1];check('measure wobble: wobM over 20 and shaky',not w.get('missing') and (w['wobM'] or 0)>20 and w['shaky'],w)
    r=await run(pg,NOTES,{'ph':[FOUR(62,64,66,67)],'fx':{'0,2':'sag'}})
    s=r[2];check('measure sag detected, not wobbly',not s.get('missing') and s['sag'] is True and (s['wobM'] or 0)<=20,s)
    r=await run(pg,NOTES,{'ph':[FOUR(62,64,66,67)+[[69,2]]],'fx':{'0,0':'slide','0,1':'slide','0,2':'slide','0,3':'slide'}})
    check('measure slide_not_wobble',all(not x.get('missing') and (x['wobM'] or 0)<=20 and not x['sag'] for x in r[:4]),r)
    r=await run(pg,NOTES,{'ph':[[[67,2],[67,2],[66,2],[66,2],[64,2],[64,2],[62,4]]],'fx':{'0,1':'slide','0,3':'slide','0,5':'slide'}})
    check('measure legato step down a semitone is not a sag',isinstance(r,list) and not any(x.get('sag') for x in r),r)
    r=await run(pg,"(o)=>{const G=("+PHR+")(o),r=simTake(G.P,true);const c=takeCard(r);return{tip:c.tip,good:c.good.map(g=>g[0]),wob:analyze(r).wob}}",{'ph':[FOUR(62,64,66,67),FOUR(67,66,64,62)],'fx':{'0,0':'wob','0,2':'wob','1,1':'wob','1,3':'wob'}})
    check('measure card wobble tip',r['tip'][0] in('🕯️','🏹','🦉'),r)
    r=await run(pg,"(o)=>{const G=("+PHR+")(o),r=simTake(G.P,true);return{good:takeCard(r).good.map(g=>g[0]),wob:analyze(r).wob}}",{'ph':[TW1,TW2]})
    check('measure clean card has no wobble complaint',r['wob']<12,r)

LINES="(o)=>{const G=("+PHR+")(o),r=simTake(G.P,true),L=noteLines(r);return{L:L.map(l=>({n:l.notes.length,pics:l.notes.map(x=>x.pic),clean:l.clean,tip:l.tip,praise:l.praise,t0:l.t0,t1:l.t1})),sum:linesSummary(L)}}"
SAG=['🎈','Keep your air going to the end!'];FROG=['🐸','Land right on it, like a bird on a branch!'];UP=['🎈','Aim a little higher, like a floating balloon!']
async def lines(pg):
    r=await run(pg,LINES,{'ph':[FOUR(62,64,66,67),FOUR(69,67,66,64),FOUR(62,66,69,74)],'fx':{'1,2':'sag','1,3':'sag','2,1':'scoop','2,2':'scoop'}})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('lines three_lines: 3 lines',len(L)==3,[(l['n'],l['pics']) for l in L])
    if len(L)==3:
        check('lines line 1 clean with praise',L[0]['clean'] and L[0]['praise'] and not L[0]['tip'],L[0])
        check('lines line 2 sag tip',L[1]['tip']==SAG and L[1]['pics'][2:]==['sag','sag'],L[1])
        check('lines line 3 frog tip',L[2]['tip']==FROG and L[2]['pics'][1:3]==['frog','frog'],L[2])
        check('lines spans pad the notes',L[0]['t0']<=0.001 and L[0]['t1']>3.9,L[0])
    r=await run(pg,LINES,{'ph':[[[62,1],[62,1],[69,1],[69,1],[71,1],[71,1],[69,2],[67,1],[67,1],[66,1],[66,1],[64,1],[64,1],[62,2]]]})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('lines long_phrase: 2-8 notes a line, all 14 notes',L and all(2<=l['n']<=8 for l in L) and sum(l['n'] for l in L)==14,[l['n'] for l in L])
    r=await run(pg,LINES,{'ph':[FOUR(62,64,66,67),FOUR(69,67,66,64),FOUR(62,66,69,74),FOUR(71,69,67,66)],'fx':{'1,1':'low','1,2':'low'}})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('lines low_line: aim higher',len(L)==4 and L[1]['tip']==UP and L[1]['pics'][1:3]==['up','up'],[(l['pics'],l['tip']) for l in L])
    r=await run(pg,LINES,{'ph':[TW1,TW2]})
    check('lines summary clean',isinstance(r,dict) and r.get('sum')=='So many clean notes!',r.get('sum') if isinstance(r,dict) else r)
    txt=json.dumps(r,ensure_ascii=False)
    words=[l['tip'][1] if l['tip'] else l['praise'] for l in r.get('L',[])]+[r.get('sum','')] if isinstance(r,dict) else []
    check('lines no digits in words',words and not any(re.search(r'\d',w or '') for w in words),words)

KARA="""(o)=>{const g={n:'Cuckoo',p:[[[7,1],[4,2]],[[7,1],[4,2]],[[7,1],[4,1],[7,1],[4,2]]]},N=karaLine(g,60),P=[];let seed=5;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5};
  const last0=N.filter(x=>x.ph===0).pop(),end=N[N.length-1].t1+.5;
  for(let t=0;t<end;t+=.025){const n=N.find(x=>t>=x.t0+.08&&t<x.t1-.05);let m=null;
    if(n){m=n.m+rnd()*.06;if(o.low!=null&&n.ph===o.low)m-=2;if(o.stop&&n===last0&&t>n.t1-.55)m=null}P.push({t,m})}
  const r={pts:P,dur:end,kara:g.n,mel:N.map(n=>({m:n.m,t0:n.t0,t1:n.t1}))};r.ks=karaScore(r,N);if(o.old)delete r.ks.lines;
  const L=noteLines(r);return{L:L.map(l=>({n:l.notes.length,pics:l.notes.map(x=>x.pic),clean:l.clean,tip:l.tip,praise:l.praise})),sum:linesSummary(L),ph:g.p.length}}"""
async def kara(pg):
    r=await run(pg,KARA,{})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('kara perfect: a line per phrase, all clean stars',L and len(L)==r['ph'] and all(l['clean'] and set(l['pics'])=={'star'} for l in L),L)
    r=await run(pg,KARA,{'low':1})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('kara phrase sung low: reach up tip',len(L)>1 and L[1]['tip']==['⬆','This line goes higher. Reach up a little!'] and set(L[1]['pics'])=={'up'},L[1] if len(L)>1 else L)
    r=await run(pg,KARA,{'stop':True})
    L=r.get('L',[]) if isinstance(r,dict) else []
    check('kara stopped early: sag picture',L and L[0]['pics'][-1]=='sag',L[:1])

THREE={'ph':[FOUR(62,64,66,67),FOUR(69,67,66,64),FOUR(62,66,69,74)],'fx':{'1,2':'sag','1,3':'sag','2,1':'scoop','2,2':'scoop'}}
# shows a take on its card; with buf, the take gets a silent AudioBuffer as "her voice" (headless has no recorded audio)
SHOWIT="""(o)=>{const G=("""+PHR+""")(o.g),r=simTake(G.P,true);r.card=takeCard(r);const c=new AudioContext(),dur=G.P[G.P.length-1].t+.1;
  window.__show({r,blob:null,buf:o.buf?c.createBuffer(1,Math.ceil(c.sampleRate*dur),c.sampleRate):null});notesOpen();return noteLines(r).map(l=>[l.t0,l.t1,l.notes.map(x=>x.t0)])}"""
async def lines_page(pg,o,buf=True):
    r=await run(pg,SHOWIT,{'g':o,'buf':buf});await pg.wait_for_timeout(400);return r
async def page(pg,b):
    spans=await lines_page(pg,THREE)
    rows=await pg.locator('#winX .ln').count()
    check('page rows: one per line',rows==3,rows)
    pics=await pg.evaluate("[...document.querySelectorAll('#winX .ln')].map(r=>[...r.querySelectorAll('.lnb')].map(b=>b.textContent))")
    check('page pictures',len(pics)==3 and pics[1][2:]==['🎈','🎈'] and pics[2][1:3]==['🐸','🐸'] and set(pics[0])=={'⭐'},pics)
    t2=await pg.inner_text('#winX .ln:nth-child(2) .lnt')
    check('page row 2 tip text','Keep your air going to the end!' in t2,t2)
    check('page no digits',not re.search(r'\d',await pg.inner_text('#win')),await pg.inner_text('#win'))
    await pg.screenshot(path=f'{OUT}/lines-ipad.png')
    await pg.click('#winX .ln:nth-child(2) .lnp');await pg.wait_for_timeout(1500)
    mn=await pg.evaluate("window.__mn&&{li:window.__mn.li,t0:window.__mn.t0,t1:window.__mn.t1,src:window.__mn.src}")
    on=await pg.evaluate("[...document.querySelectorAll('#winX .ln')].map(r=>r.querySelectorAll('.lnb.on').length)")
    check('page play_line: voice, line span',mn and mn['li']==1 and mn['src']=='voice' and abs(mn['t0']-spans[1][0])<.01 and abs(mn['t1']-spans[1][1])<.01,[mn,spans[1][:2]])
    check('page pictures light in time',on[1]>=1 and on[0]==0 and on[2]==0,on)
    await pg.evaluate("document.querySelector('#winX .ln:nth-child(1) .lnp').click();document.querySelector('#winX .ln:nth-child(3) .lnp').click()");await pg.wait_for_timeout(1200)
    mn=await pg.evaluate("window.__mn.li");on=await pg.evaluate("[...document.querySelectorAll('#winX .ln')].map(r=>r.querySelectorAll('.lnb.on').length)")
    check('page play_switch',mn==2 and on[0]==0,[mn,on])
    await pg.click('#winX .ln:nth-child(3) .lnb:nth-child(2)');await pg.wait_for_timeout(300)
    t0=await pg.evaluate("window.__mn.t0");check('page tap_note plays from just before it',abs(t0-(spans[2][2][1]-.3))<.01,[t0,spans[2][2]])
    await lines_page(pg,THREE,False);await pg.click('#winX .ln:nth-child(1) .lnp');await pg.wait_for_timeout(400)
    check('page no_audio: piano',await pg.evaluate("window.__mn.src")=='piano')
    hs=await pg.evaluate("[...document.querySelectorAll('#win button')].filter(b=>b.offsetParent).map(b=>[b.className,b.getBoundingClientRect().height])")
    check('page buttons 60 px (pictures 56)',all(h>=(56 if 'lnb' in c else 60)-.5 for c,h in hs),[x for x in hs if x[1]<60][:5])
    # a take with nothing to show
    await run(pg,"(o)=>{const P=[];for(let t=0;t<2;t+=.025)P.push({t,m:t<.2?60:null});const r={pts:P,dur:2};window.__show({r,blob:null});notesOpen()}");await pg.wait_for_timeout(300)
    check('page empty_lines opens',await pg.is_visible('#win') and (await pg.inner_text('#winH'))=='🫧 My notes',await pg.inner_text('#win'))
    # Showtime: a card with My notes, a saved take without lines
    r=await run(pg,KARA.replace("return{L:","window.__show({r,blob:null});notesOpen();return{L:"),{'low':1,'old':True})
    await pg.wait_for_timeout(300);n=await pg.locator('#winX .ln').count()
    check('page old_showtime opens with rows',n==3,n)
    t2=await pg.inner_text('#winX .ln:nth-child(2) .lnt');check('page showtime reach-up tip','Reach up' in t2,t2)
    await pg.screenshot(path=f'{OUT}/lines-showtime-ipad.png')
    # phone
    ctx=await b.new_context(viewport={'width':390,'height':844});pp=await ctx.new_page();await pp.goto(URL);await pp.wait_for_timeout(300)
    await pp.click('[data-go=sing]');await pp.wait_for_timeout(500)
    await lines_page(pp,{'ph':[FOUR(62,64,66,67),FOUR(69,67,66,64),FOUR(62,66,69,74),FOUR(71,69,67,66),FOUR(62,64,66,67),FOUR(69,67,66,64)]})
    bx=await pp.locator('#winRow [data-w=home]').bounding_box();wb=await pp.locator('.winbox').bounding_box()
    check('page phone: buttons show without scrolling the card',bx and bx['y']+bx['height']<=wb['y']+wb['height']+1,[bx,wb])
    await pp.screenshot(path=f'{OUT}/lines-phone.png');await ctx.close()

async def grown(pg):
    await run(pg,"(o)=>{const G=("+PHR+")(o);simTake(G.P)}",THREE);await pg.wait_for_timeout(3800)
    await pg.click('#back');bb=await (await pg.query_selector('#gate')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(600)
    n=await pg.locator('#lines tr').count();check('grown lines table: 3 rows',n==3,n)
    t=await pg.inner_text('#lines');check('grown lines table names sag and slid in','sagged at the end' in t and 'slid in' in t,t)
    check('grown held notes mark sagged','sagged at the end' in await pg.inner_text('#notes'))
    ctx=pg.context;await ctx.grant_permissions(['clipboard-read','clipboard-write']);await pg.click('#copy');await pg.wait_for_timeout(400)
    rep=await pg.evaluate('navigator.clipboard.readText()');check('grown report Lines block','Lines (My notes' in rep and 'sagged at the end' in rep,rep[-600:])
    await pg.screenshot(path=f'{OUT}/grownups-lines.png',full_page=True)

async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        ctx=await b.new_context(viewport={'width':1024,'height':768});pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.evaluate("localStorage.setItem('pc.range',JSON.stringify({lo:55,hi:74}))")
        await pg.click('[data-go=sing]');await pg.wait_for_timeout(600)
        for g in GROUPS:
            await globals()[g](pg) if g!='page' else await page(pg,b)
        check('no page errors',not errs,errs[:3])
        await b.close()
    print('FAIL' if bad else 'PASS', 'mynotes_test', bad)
    sys.exit(1 if bad else 0)
asyncio.run(main())
