"""Theater look (step 1): the home screen as a Broadway stage, theater names for the games, every kid button
big enough, dark in both system modes, the curtain call on finished games, and the theater sounds.
Run all checks, or name groups: python3 tests/theater_test.py home controls curtain sfx"""
import os, asyncio, pathlib, sys, re
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT='/tmp/theater';os.makedirs(OUT,exist_ok=True)
INIT="""
(()=>{const AC=window.AudioContext;window.__v={f:0,g:0};
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC();const o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 setInterval(()=>{const v=window.__v;if(v.f){o.frequency.value=v.f;o2.frequency.value=2*v.f}g.gain.setTargetAtTime(v.g,c.currentTime,.01)},10);
 return dst.stream};})();
"""
NAMES=['Audition','Vocal Warm-up','Spotlight','Catch the Star','Rehearsal','Showtime!']
GO=['rocket','warm','sing','game','song','kara']
bad=[]
def check(name,ok,detail=''):
    print(('ok   ' if ok else 'FAIL ')+name,detail)
    if not ok:bad.append(name)
def lum(rgb):
    def ch(c):
        c=c/255;return c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4
    r,g,b=rgb[:3];return .2126*ch(r)+.7152*ch(g)+.0722*ch(b)
def parse(c):
    n=[float(x) for x in re.findall(r'[\d.]+',c)];return n[:3]+[n[3] if len(n)>3 else 1]
def ratio(a,b):
    la,lb=sorted([lum(a),lum(b)],reverse=True);return (la+.05)/(lb+.05)
async def open_page(b,w,h,scheme='dark'):
    pg=await b.new_page(viewport={'width':w,'height':h},color_scheme=scheme)
    pg.on('pageerror',lambda e:bad.append('page error: '+str(e)))
    await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(500);return pg
BG_JS="""el=>{let e=el;while(e){const c=getComputedStyle(e).backgroundColor;if(c&&!c.endsWith(', 0)')&&c!=='transparent')return c;e=e.parentElement}return 'rgb(255,255,255)'}"""

async def home(b):
    pg=await open_page(b,1024,768)
    order=await pg.evaluate("[...document.querySelectorAll('#home .card')].map(c=>[c.dataset.go,c.querySelector('b').textContent.trim()])")
    want=dict(zip(GO,NAMES));check('home_names',len(order)==6 and all(want.get(g)==n for g,n in order),order)
    check('home_playbill','Playbill' in (await pg.text_content('#bookBtn')))
    check('home_marquee',(await pg.evaluate("(document.querySelector('#home .marq')||{}).textContent||''")).strip()=="PIPER'S STAGE")
    check('home_gate','Backstage' in (await pg.text_content('#gate')))
    txt=await pg.evaluate("(()=>{const h=document.querySelector('#home').cloneNode(true);h.querySelectorAll('.starN').forEach(e=>e.remove());return h.innerText})()")
    check('home_no_digits',not re.search(r'\d',txt))
    acc=await pg.evaluate("[...document.querySelectorAll('#home .card svg')].map(s=>getComputedStyle(s).color)")
    check('card_accent',len(set(acc))==6,acc)
    await pg.screenshot(path=f'{OUT}/home_1024.png');await pg.close()
    for w,h in [(1024,768),(768,1024),(390,844)]:
        pg=await open_page(b,w,h)
        r=await pg.evaluate("""(()=>{const R=e=>e.getBoundingClientRect(),cs=[...document.querySelectorAll('#home .card'),document.querySelector('#bookBtn')].map(R),
          cu=[...document.querySelectorAll('#home .curtain')].map(R),m=document.querySelector('#home .marq');
          const hit=(a,c)=>a.left<c.right&&a.right>c.left&&a.top<c.bottom&&a.bottom>c.top;
          const mq=m&&R(m),pills=[R(document.querySelector('#bookBtn')),R(document.querySelector('#home .starpill'))];
          return{hdr:!!mq&&pills.every(a=>!hit(a,mq)),inside:cs.every(a=>a.left>=0&&a.right<=innerWidth+.5),clear:cs.every(a=>cu.every(c=>!hit(a,c))),cur:cu.length,marq:m?R(m).width<=innerWidth:false}})()""")
        check(f'home_layout_{w}x{h}',r['hdr'] and r['inside'] and r['clear'] and r['cur']==2 and r['marq'],r)
        await pg.screenshot(path=f'{OUT}/home_{w}x{h}.png');await pg.close()
    for sc in ['light','dark']:
        pg=await open_page(b,1024,768,sc)
        bg=parse(await pg.evaluate("getComputedStyle(document.querySelector('#home')).backgroundColor"))
        img=await pg.evaluate("getComputedStyle(document.querySelector('#home')).backgroundImage")
        dark=lum(bg)<.1 if bg[3]>0 and img=='none' else 'gradient' in img
        tc=await pg.evaluate("(()=>{const b=document.querySelector('#home .card b');return getComputedStyle(b).color})()")
        cb=await pg.evaluate(f"({BG_JS})(document.querySelector('#home .card'))")
        rt=ratio(parse(tc),parse(cb));check(f'home_colours_{sc}',dark and rt>=4.5,f'bg {bg} {img[:40]} contrast {rt:.1f}')
        await pg.close()

MAKE="""()=>{const mel=[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]],P=[];let t=0;
  for(const[off,b]of mel){const d=b*.5;for(let x=0;x<d;x+=.025)P.push({t:t+x,m:x<d-.08?62+off:null});t+=d}return P}"""
async def inject(pg,js):
    await pg.add_script_tag(content=f"try{{window.__r=({js})()}}catch(e){{window.__r={{error:String(e)}}}}");return await pg.evaluate('window.__r')
async def sing_card(pg):
    await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
    await inject(pg,"()=>simTake(("+MAKE+")())");await pg.wait_for_timeout(3800)
SMALL="""(()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&!b.closest('#grown')&&!b.classList.contains('gate')).map(b=>[b.id||b.dataset.w||b.dataset.go||b.textContent.trim().slice(0,14),Math.round(b.getBoundingClientRect().height)]).filter(x=>x[1]<60))()"""
async def controls(b):
    pg=await open_page(b,1024,768)
    want={'rocket':'Audition','warm':'Vocal Warm-up','sing':'Spotlight','game':'Catch the Star','song':'Rehearsal','kara':'Showtime!'}
    small=[]
    for g,n in want.items():
        await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click(f'[data-go={g}]');await pg.wait_for_timeout(900)
        t=(await pg.text_content('#title')).strip();check(f'title_{g}',t==n,t)
        if g in('song','kara'):m=(await pg.text_content('#msg')).strip();check(f'picker_{g}',m==n,m)
        small+=await pg.evaluate(SMALL)
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('#bookBtn');await pg.wait_for_timeout(400);small+=await pg.evaluate(SMALL)
    await pg.goto(URL);await pg.wait_for_timeout(300);await sing_card(pg);small+=await pg.evaluate(SMALL)
    await pg.screenshot(path=f'{OUT}/sing_card.png')
    check('button_heights',not small,small)
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('[data-go=warm]');await pg.wait_for_timeout(1500)
    for i in range(12):
        if await pg.is_visible('#win'):break
        if await pg.is_visible('#wnext'):await pg.click('#wnext')
        await pg.wait_for_timeout(700)
    labels=await pg.evaluate("[...document.querySelectorAll('#winRow button')].map(b=>b.textContent.trim())")
    check('buttons_renamed','Rehearsal' in labels and 'Echo Songs' not in labels,labels)
    await pg.close()
    pg=await open_page(b,1024,768,'light');await pg.click('[data-go=sing]');await pg.wait_for_timeout(1200)
    box=await pg.locator('#cv').bounding_box();await pg.screenshot(path=f'{OUT}/sing_light.png',clip={'x':box['x']+box['width']*.6,'y':box['y']+box['height']*.7,'width':4,'height':4})
    px=await pg.evaluate("(()=>{const c=document.querySelector('#cv'),g=c.getContext('2d'),d=g.getImageData(c.width*.6|0,c.height*.7|0,1,1).data;return[d[0],d[1],d[2]]})()")
    check('no_light_canvas',lum(px)<.15,px);await pg.close()

CC="(window.__cc?{closed:window.__cc.closed,count:window.__cc.count}:null)"
async def labels(pg):return await pg.evaluate("[...document.querySelectorAll('#winRow button')].map(b=>b.textContent.trim())")
async def curtain(b):
    pg=await open_page(b,1024,768)
    await sing_card(pg);await pg.wait_for_timeout(900)   # stars 0->3 unlocks a sticker first, so the card waits for the pop-up
    cc=await pg.evaluate(CC);check('curtain_after_sticker',bool(cc) and cc['count']==1 and await pg.is_hidden('#stkPop'),cc)
    box=await pg.evaluate("(()=>{const c=document.querySelector('#win .curtain.l');if(!c||!c.getClientRects().length)return null;const r=c.getBoundingClientRect(),w=document.querySelector('#win').getBoundingClientRect();return[r.left-w.left,r.width]})()")
    check('curtain_end',bool(cc) and cc['closed'] and box is not None and abs(box[0])<2 and box[1]>40,[cc,box])
    L=await labels(pg);check('curtain_buttons','Encore!' in L and 'Take a bow' in L and not any(x in L for x in ['Again!','Again','Home']),L)
    await pg.screenshot(path=f'{OUT}/curtain_card.png')
    await pg.click('[data-w=notes]');await pg.wait_for_timeout(500);c1=await pg.evaluate(CC)
    await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(900);c2=await pg.evaluate(CC)
    check('curtain_reopen_notes',c1 and c2 and not c1['closed'] and not c2['closed'] and c2['count']==1,[c1,c2])
    await pg.click('[data-w=watch]');await pg.wait_for_timeout(200);c3=await pg.evaluate(CC)
    check('curtain_opens_on_tap',c3 and not c3['closed'],c3)
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800);await pg.click('#shelfB');await pg.wait_for_timeout(600)
    n=await pg.locator('[data-w^=tk]').count()
    if n:
        await pg.locator('[data-w^=tk]').first.click();await pg.wait_for_timeout(900);c4=await pg.evaluate(CC)
        check('curtain_reopen_shelf',await pg.is_visible('#win .rc') and c4 and not c4['closed'] and c4['count']==0,c4)
    else:check('curtain_reopen_shelf',False,'no saved take on the shelf')
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('[data-go=warm]');await pg.wait_for_timeout(1500)
    for i in range(12):
        if await pg.is_visible('#win'):break
        if await pg.is_visible('#wnext'):await pg.click('#wnext')
        await pg.wait_for_timeout(700)
    await pg.wait_for_timeout(800);cw=await pg.evaluate(CC)
    await pg.click('#winRow [data-w=again]');await pg.wait_for_timeout(600)
    check('encore',cw and cw['closed'] and await pg.is_hidden('#win') and await pg.evaluate("(document.querySelector('#title')||{}).textContent")=='Vocal Warm-up',cw)
    for i in range(12):
        if await pg.is_visible('#win'):break
        if await pg.is_visible('#wnext'):await pg.click('#wnext')
        await pg.wait_for_timeout(700)
    await pg.click('#winRow [data-w=home]');await pg.wait_for_timeout(500)
    check('take_a_bow',await pg.is_visible('#home') and not (await pg.evaluate(CC) or {'closed':1})['closed'])
    await pg.close()

SFX="(window.__sfx||[]).map(e=>e.n)"
async def wait_turn(pg,txt='Your turn!',n=40):
    for i in range(n):
        if (await pg.text_content('#msg'))==txt:return True
        await pg.wait_for_timeout(250)
    return False
async def sfx(b):
    pg=await open_page(b,1024,768)
    await sing_card(pg);await pg.wait_for_timeout(900)
    L=await pg.evaluate("window.__sfx||[]");claps=[e for e in L if e['n']=='clap'];fan=[e for e in L if e['n']=='fanfare']
    check('sfx_curtain',len(claps)==1 and 1.5<=(claps[0]['until']-claps[0]['t'])/1000<=2.2,L)
    check('sfx_sticker',len(fan)==1,L)
    await pg.click('[data-w=hear]');await pg.wait_for_timeout(100)
    m=await pg.evaluate("window.__mute()<=performance.now()+50");check('sfx_stop',m)
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('[data-go=song]');await pg.wait_for_timeout(800)
    await pg.click('[data-w=song0]');await pg.wait_for_timeout(150)
    early=await pg.evaluate("[(window.__sfx||[]).map(e=>e.n),window.__song.playing,window.__song.state]")
    ok=await wait_turn(pg);n1=await pg.evaluate(SFX)
    check('sfx_swoosh_rehearsal','swoosh' in early[0] and early[2]!='listen' and ok and n1.count('swoosh')==1,[early,n1])
    await inject(pg,"()=>stickerPop('🎭')");await pg.wait_for_timeout(300);n2=await pg.evaluate(SFX)
    check('sfx_not_while_singing',n2.count('fanfare')==0 and await pg.is_visible('#stkPop'),n2)
    await pg.goto(URL);await pg.wait_for_timeout(300);await pg.click('[data-go=kara]');await pg.wait_for_timeout(800)
    await pg.click('[data-w=kara0]');await pg.wait_for_timeout(150)
    k=await pg.evaluate("[(window.__sfx||[]).map(e=>e.n),window.__kara&&window.__kara.t0-performance.now()]")
    check('sfx_swoosh_showtime','swoosh' in k[0] and k[1] is not None and k[1]>3600,k)
    await pg.goto(URL);await pg.wait_for_timeout(300)
    await pg.evaluate("localStorage.setItem('pc.sfx','false')");await pg.goto(URL);await pg.wait_for_timeout(300)
    await sing_card(pg);await pg.wait_for_timeout(900);n3=await pg.evaluate(SFX)
    check('sfx_off',n3==[] and await pg.evaluate(CC+".closed"),n3)
    await pg.goto(URL);await pg.wait_for_timeout(300)
    await pg.evaluate("document.querySelector('#gate').dispatchEvent(new PointerEvent('pointerdown'))");await pg.wait_for_timeout(1800)
    t=pg.locator('#sfxOn')
    if await t.count():
        await t.click();a=await pg.evaluate("localStorage.getItem('pc.sfx')");await t.click();c=await pg.evaluate("localStorage.getItem('pc.sfx')")
        check('sfx_toggle',a=='true' and c=='false',[a,c])
    else:check('sfx_toggle',False,'no #sfxOn')
    await pg.close()

WATCH="""(()=>{window.__cl=[];const w=document.querySelector('#win');new MutationObserver(()=>{if(!w.classList.contains('closed'))return;const t0=performance.now();
  (function f(){const c=w.querySelector('.curtain.l'),r=c.getBoundingClientRect(),W=w.getBoundingClientRect();window.__cl.push(r.left-W.left);if(performance.now()-t0<900)requestAnimationFrame(f)})()}).observe(w,{attributes:true,attributeFilter:['class']})})()"""
async def review(b):
    pg=await open_page(b,1024,768);await pg.evaluate(WATCH)
    await sing_card(pg);await pg.wait_for_timeout(1200)
    cl=await pg.evaluate("window.__cl");check('fix_curtain_slides',len(cl)>3 and min(cl)<-40 and abs(cl[-1])<2,[round(x) for x in cl[:4]]+['…',round(cl[-1]) if cl else None])
    px=await pg.evaluate("""(async()=>{document.querySelector('#win .winbox').style.visibility='hidden';await new Promise(r=>requestAnimationFrame(r));const w=document.querySelector('#win').getBoundingClientRect();return [w.left+w.width/2-30,w.top+w.height/2]})()""")
    shot=await pg.screenshot(clip={'x':px[0]-1,'y':px[1]-1,'width':2,'height':2})
    from PIL import Image;from io import BytesIO
    c=Image.open(BytesIO(shot)).convert('RGB').getpixel((1,1));check('fix_curtain_no_gap',c[0]>90 and c[0]>2*c[1],c);await pg.evaluate("document.querySelector('#win .winbox').style.visibility=''")
    st=parse(await pg.evaluate("getComputedStyle(document.querySelector('#winSt')).color"))
    check('fix_star_contrast',ratio(st,parse('rgb(251,238,221)'))>=3,st)
    await pg.click('#rec');await pg.wait_for_timeout(150)
    r=await pg.evaluate("[window.__cc.closed,window.__mute()<=performance.now()+50]")
    check('fix_leave_by_ctl',r==[False,True],r)
    await pg.close()

PX="""async([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),d=devicePixelRatio,g=c.getContext('2d');return [...g.getImageData(Math.round(x*d),Math.round(y*d),1,1).data].slice(0,3)}"""
async def px(pg,x,y):return await pg.evaluate(PX,[x,y])
async def stage(b):
    for w,h in [(1024,768),(390,844)]:
        pg=await open_page(b,w,h);await pg.click('[data-go=sing]');await pg.wait_for_timeout(700)
        S=await pg.evaluate("window.__scene||null")
        if not S:check(f'stage_exists_{w}',False,'no __stage');await pg.close();continue
        W,H=await pg.evaluate("[document.querySelector('#cv').clientWidth,document.querySelector('#cv').clientHeight]")
        check(f'stage_curtain_w_{w}',12<=S['cw']<=40,S['cw'])
        c=await px(pg,S['cw']/2,H/2);check(f'stage_velvet_{w}',c[0]>90 and c[0]>2*c[1],c)
        f=await px(pg,W/2,H-4);check(f'stage_floor_{w}',f[0]>f[1]>f[2] and f[0]<200 and f[0]>40,f)
        await pg.evaluate("window.__v={f:293.66,g:.3}");await pg.wait_for_timeout(700)
        B=await pg.evaluate("window.__bird");S=await pg.evaluate("window.__scene")
        sx=S['spot'];yy=S['floor']-30
        if sx is None:check(f'stage_spot_{w}',False,'no spot')
        else:
            a=await px(pg,sx,yy);o=await px(pg,W*.3 if abs(W*.3-sx)>W*.15 else W*.5,yy)
            check(f'stage_spot_{w}',sum(a)>sum(o)+20 and abs(sx-B.get('x',-99))<2,[a,o,sx,B.get('x')])
        n0=S['builds'];await pg.wait_for_timeout(1000);n1=await pg.evaluate("window.__scene.builds");check(f'stage_cached_{w}',n1==n0,[n0,n1])
        await pg.set_viewport_size({'width':w-40,'height':h});await pg.wait_for_timeout(400)
        n2=await pg.evaluate("window.__scene.builds");check(f'stage_rebuild_resize_{w}',n2==n1+1,[n1,n2])
        await pg.close()
    pg=await open_page(b,390,844);await pg.click('[data-go=rocket]');await pg.wait_for_timeout(800)
    S=await pg.evaluate("window.__scene||{}");check('stage_rocket_nospot',S.get('spot',1) is None and S.get('rocket') is True,S)
    await pg.close()
    for w,h in [(1024,768),(390,844)]:
        pg=await open_page(b,w,h);await pg.click('[data-go=song]');await pg.wait_for_timeout(500);await pg.click('[data-w=song0]');await pg.wait_for_timeout(2500)
        S=await pg.evaluate("window.__scene||{}");W=await pg.evaluate("document.querySelector('#cv').clientWidth")
        ns=S.get('notes') or []
        check(f'stage_notes_clear_{w}',len(ns)>0 and all(x-r>S['cw'] and x+r<W-S['cw'] for x,r,*_ in ns),[S.get('cw'),ns[:2],ns[-1:]])
        if ns and len(ns[-1])>2:
            cs=[await px(pg,n[0],n[2]) for n in ns];check(f'bubble_cream_{w}',any(c[0]>235 and 190<c[2]<240 and c[0]-c[2]>=12 for c in cs),cs[:4])
        else:check(f'bubble_cream_{w}',False,'no y')
        check(f'stage_labels_clear_{w}',S.get('lab',0)>=S.get('cw',99),S.get('lab'))
        await pg.close()
    pg=await open_page(b,1024,768);await pg.click('[data-go=kara]');await pg.wait_for_timeout(500);await pg.click('[data-w=kara0]');await pg.wait_for_timeout(2500)
    S=await pg.evaluate("window.__scene||{}");W=await pg.evaluate("document.querySelector('#cv').clientWidth")
    check('stage_kara_spot',S.get('spot') is not None and abs(S['spot']-W*.28)<2,[S.get('spot'),W*.28])
    await pg.screenshot(path=f'{OUT}/stage_kara.png');await pg.close()

async def bird2(b):
    pg=await open_page(b,1024,768);await pg.click('[data-go=sing]');await pg.wait_for_timeout(600)
    await pg.evaluate("window.__v={f:293.66,g:.3}");await pg.wait_for_timeout(900)
    B=await pg.evaluate("window.__bird");h=await px(pg,B['x'],B['y']-B['r']*1.3)
    check('bird_top_hat',max(h)<60,[h,B])
    B=await pg.evaluate("window.__bird");r=B['r']
    ts=[await px(pg,B['x']+r*dx,B['y']+r*dy) for dx in (-.05,.2,.45) for dy in (.9,1.0,1.1)]
    check('bird_bow_tie',sum(1 for t in ts if t[0]>150 and t[1]<80)>=3,ts)
    await pg.close()
    pg=await open_page(b,1024,768)
    cs=await pg.evaluate("(()=>{const sp=document.createElement('span');document.querySelector('#stage').appendChild(sp);const o={};for(const k of ['ok','near','off']){sp.style.color=`var(--${k})`;o[k]=getComputedStyle(sp).color}sp.remove();return o})()")
    rs={k:round(ratio(parse(v),[61,13,26]),1) for k,v in cs.items()}
    check('trail_contrast',all(r>=4.5 for r in rs.values()) and len(set(cs.values()))==3,[cs,rs])
    await pg.close()

async def words(b):
    for w,h in [(1024,768),(390,844)]:
        pg=await open_page(b,w,h);await pg.click('[data-go=song]');await pg.wait_for_timeout(500);await pg.click('[data-w=song4]');await pg.wait_for_timeout(2500)
        S=await pg.evaluate("window.__scene||{}");R=S.get('words');ns=S.get('notes') or []
        ok=bool(R) and R['h']>0 and ns and R['y']>max(n[2] for n in ns)
        if ok:
            a=await px(pg,R['x']+R['w']/2,R['y']+3);o=await px(pg,R['x']+R['w']/2,R['y']-8)
            ok=sum(a)<sum(o)
        check(f'words_strip_{w}',ok,[R,a if R else None])
        await pg.screenshot(path=f'{OUT}/words_song_{w}.png');await pg.close()
    for w,h in [(1024,768),(390,844)]:
        pg=await open_page(b,w,h);await pg.click('[data-go=kara]');await pg.wait_for_timeout(500);await pg.click('[data-w=kara4]');await pg.wait_for_timeout(5000)
        S=await pg.evaluate("window.__scene||{}");R=S.get('words');W=await pg.evaluate("document.querySelector('#cv').clientWidth")
        ok=bool(R) and R['h']>0 and 'base' in R
        if ok:
            a=await px(pg,W*.5,R['y']+4);o=await px(pg,W*.5,R['y']-6)
            ok=sum(a)<sum(o) and R['y']<R['base'][0]-R['fs']*.8 and R['y']+R['h']>=R['base'][1]+R['fs']*.7*.3 and R['tw']<=R['w']-8
        check(f'words_surtitle_{w}',ok,[R])
        await pg.screenshot(path=f'{OUT}/words_kara_{w}.png');await pg.close()

LOWMAKE="""()=>{const mel=[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]],P=[];let t=0,i=0;
  for(const[off,b]of mel){const d=b*.5;for(let x=0;x<d;x+=.025)P.push({t:t+x,m:x<d-.08?62+off+([2,3,11].includes(i)?-.35:0):null});t+=d;i++}return P}"""
async def step3(b):
    pg=await open_page(b,1024,768);await pg.click('[data-go=warm]');await pg.wait_for_timeout(1200)
    S=await pg.evaluate("window.__scene||{}")
    check('dress_look',S.get('look')=='dress' and S.get('spot') is None and not S.get('notes') and not S.get('words'),{k:S.get(k) for k in ['look','spot','notes','words']})
    M=S.get('mirror')
    if M:
        f=await px(pg,M['x']+M['w']/2,M['y']+2);bl=await px(pg,M['bulbs'][0][0],M['bulbs'][0][1])
        check('dress_mirror',f[0]>150 and f[1]>100 and f[2]<120 and min(bl)>200,[f,bl])
    else:check('dress_mirror',False,'no mirror')
    n0=S.get('builds',0);await pg.wait_for_timeout(1000);check('dress_cached',await pg.evaluate("window.__scene.builds")==n0)
    await pg.close()
    pg=await open_page(b,1024,768);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
    await inject(pg,"()=>simTake(("+LOWMAKE+")())");await pg.wait_for_timeout(3800)
    if await pg.locator('.rc-try [data-w=prac]').count():
        await pg.click('.rc-try [data-w=prac]');await pg.wait_for_timeout(900)
        S=await pg.evaluate("window.__scene||{}");B=await pg.evaluate("window.__bird||{}")
        check('prac_stage',S.get('look')=='stage' and S.get('spot') is not None and abs(S['spot']-B.get('x',-99))<2,[S.get('look'),S.get('spot'),B.get('x')])
        lab=await pg.evaluate("window.__scene.labX");check("prac_labels",bool(lab) and lab>S.get("cw",99),lab)
        await pg.click('#pquit');await pg.wait_for_timeout(400)
    else:check('prac_stage',False,'no practise button')
    await pg.click('[data-w=watch]');await pg.wait_for_timeout(1200)
    S=await pg.evaluate("window.__scene||{}");B=await pg.evaluate("window.__bird||{}")
    check('watch_stage',S.get('look')=='stage' and S.get('spot') is not None and abs(S['spot']-B.get('x',-99))<2,[S.get('look'),S.get('spot'),B.get('x')])
    await pg.screenshot(path=f'{OUT}/step3_watch.png');await pg.close()

async def step3b(b):
    pg=await open_page(b,1024,768);await pg.click('#bookBtn');await pg.wait_for_timeout(400)
    st=await pg.evaluate("(()=>{const p=getComputedStyle(document.querySelector('#book .page'));return[p.backgroundColor,p.borderTopColor,p.borderTopWidth]})()")
    check('playbill_page',st[0]=='rgb(251, 238, 221)' and float(st[2][:-2])>=10,st)
    await pg.evaluate("document.querySelector('#stkPop').hidden=false")
    pp=await pg.evaluate("(()=>{const d=getComputedStyle(document.querySelector('#stkPop>div'));return[d.backgroundColor,d.borderTopColor,!!document.querySelector('#stkPop .burst')]})()")
    check('sticker_pop',pp[0]=='rgb(251, 238, 221)' and pp[1]=='rgb(217, 164, 65)' and pp[2],pp)
    await pg.screenshot(path=f'{OUT}/step3_pop.png');await pg.close()
    pg=await open_page(b,1024,768);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
    await pg.click('#rec');await pg.wait_for_timeout(300)
    for f in [293.66,293.66,440,440,392,293.66]:
        await pg.evaluate(f"window.__v={{f:{f},g:.3}}");await pg.wait_for_timeout(500)
    await pg.evaluate("window.__v={f:0,g:0}");await pg.wait_for_timeout(300);await pg.click('#rec');await pg.wait_for_timeout(3500)
    await inject(pg,"()=>{window.__wb=[];const w=document.querySelector('#win');new MutationObserver(()=>window.__wb.push(w.classList.contains('spot'))).observe(w,{attributes:true,attributeFilter:['class']})}")
    await pg.click('[data-w=stage]');await pg.wait_for_timeout(600);on=await pg.evaluate("document.querySelector('#win').classList.contains('spot')")
    z=await pg.evaluate("[getComputedStyle(document.querySelector('#win'),'::after').zIndex,getComputedStyle(document.querySelector('.winbox')).zIndex]")
    check('onstage_glow_behind_card',z[0]!='auto' and int(z[0])<int(z[1]),z)
    await pg.click('[data-w=stage]');await pg.wait_for_timeout(300);off=await pg.evaluate("document.querySelector('#win').classList.contains('spot')")
    check('onstage_flash',on and not off,[on,off,await pg.evaluate("window.__wb")])
    if await pg.locator('[data-w=notes]').count():await pg.click('[data-w=notes]');await pg.wait_for_timeout(400)
    bc=await pg.evaluate("[...document.querySelectorAll('#winX .lnb')].map(b=>getComputedStyle(b).borderTopColor)")
    check('note_pictures_gold_ring',len(bc)>0 and all(c in('rgb(217, 164, 65)','rgb(240, 138, 36)','rgb(224, 161, 0)') for c in bc),bc[:6])
    await pg.close()
    pg=await open_page(b,1024,768);await pg.evaluate("document.querySelector('#grown').hidden=false")
    f=await pg.evaluate("getComputedStyle(document.querySelector('#grown h2.t')).fontFamily");check('backstage_font','Limelight' in f,f)
    await pg.close()

async def step3c(b):
    for w,h in [(1024,768),(768,1024),(390,844)]:
        for name,mk in [('steady',MAKE),('low',LOWMAKE)]:
            pg=await open_page(b,w,h);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
            await inject(pg,"()=>simTake(("+mk+")())");await pg.wait_for_timeout(3800)
            r=await pg.evaluate("(()=>{const x=document.querySelector('.winbox');return[x.scrollHeight,x.clientHeight,document.querySelectorAll('#winRow button,#winX button').length]})()")
            if w==390:
                q=await pg.evaluate("(()=>{const x=document.querySelector('.winbox');x.scrollTop=x.scrollHeight;const bs=[...document.querySelectorAll('#winRow button')],l=bs[bs.length-1].getBoundingClientRect(),X=x.getBoundingClientRect();return[l.bottom,X.bottom,l.top,X.top]})()")
                check(f'card_fits_{w}_{name}',q[0]<=q[1]+1 and q[2]>=q[3],q)
            else:check(f'card_fits_{w}_{name}',r[0]<=r[1]+1,r)
            if name=='steady' and w==1024:
                q=await pg.evaluate("(()=>{const g=document.querySelectorAll('#winX .rc-good');if(g.length<2)return null;g[1].remove();const a=g[0].getBoundingClientRect().width,t=document.querySelector('#winX .rc-try').getBoundingClientRect().width;return[a,t]})()")
                check('card_one_good_row_full',q is not None and abs(q[0]-q[1])<2,q)
            if name=='steady' and w==1024:
                await pg.goto(URL);await pg.wait_for_timeout(500);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
                await inject(pg,"()=>simTake(("+mk+")())");await pg.wait_for_timeout(3800)
                await pg.screenshot(path=f'{OUT}/step3_card_{w}.png')
                await pg.click('[data-w=notes]');await pg.wait_for_timeout(400)
                t=await pg.evaluate("[...document.querySelectorAll('#winRow button')].map(b=>b.textContent.trim())")
                check('notes_take_a_bow','Take a bow' in t and 'Home' not in t,t)
            await pg.close()
    pg=await open_page(b,1024,768);await pg.click('[data-go=sing]');await pg.wait_for_timeout(600)
    await pg.click('#shelfB')
    await pg.wait_for_timeout(600)
    t=await pg.evaluate("[...document.querySelectorAll('#winRow > button')].map(b=>b.textContent.trim())")
    check('shelf_take_a_bow','Take a bow' in t and 'Home' not in t,t)
    await pg.close()
    pg=await open_page(b,1024,768);await pg.click('[data-go=sing]');await pg.wait_for_timeout(600)
    await pg.evaluate("window.__v={f:220,g:.3}");await pg.wait_for_timeout(2500)
    await pg.evaluate("window.__v={f:1400,g:.3}");ys=[]
    hit=False
    for i in range(8):
        await pg.wait_for_timeout(60);B=await pg.evaluate("window.__bird");ys.append(round(B['y']-B['r']*1.62,1))
        if B['m'] is not None and B['m']>70 and abs(B['y']-B['r']*1.7)<1:hit=True
    check('hat_on_screen',min(ys)>=0 and hit,[ys,hit,B])
    await pg.close()

GROUPS={'home':home,'controls':controls,'curtain':curtain,'sfx':sfx,'review':review,'stage':stage,'bird2':bird2,'words':words,'step3':step3,'step3b':step3b,'step3c':step3c}
async def main():
    want=[a for a in sys.argv[1:]] or list(GROUPS)
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for g in want:await GROUPS[g](b)
        await b.close()
    print('FAIL' if bad else 'PASS',bad);sys.exit(1 if bad else 0)
asyncio.run(main())
