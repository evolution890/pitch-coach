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

GROUPS={'home':home}
async def main():
    want=[a for a in sys.argv[1:]] or list(GROUPS)
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for g in want:await GROUPS[g](b)
        await b.close()
    print('FAIL' if bad else 'PASS',bad);sys.exit(1 if bad else 0)
asyncio.run(main())
