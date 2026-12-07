"""Grown-ups' room layout: nothing in a two-column band may spill into its neighbour. Long history lines (Karaoke, Practise it!)
used to push the Progress table over Settings on a landscape iPad because the Result column could not wrap."""
import os, asyncio, pathlib, json
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
H=[{'d':'12/7','a':'Practise it','r':'A4 (a little low): 2 of 3 hits, notes 3 of 3','lo':57,'hi':69},
   {'d':'12/7','a':'Sing Along','r':'97% in tune, a little pitchy','lo':55,'hi':72},
   {'d':'12/7','a':'Karaoke','r':"Twinkle: 12/14 notes, a little pitchy (stopped early)",'lo':55,'hi':72},
   {'d':'12/6','a':'Warm-ups','r':'3 breaths, hum held, 2 slides, 5 stars','lo':55,'hi':72}]
CHECK="""()=>{const bad=[];document.querySelectorAll('.wrap.two').forEach(w=>{const cols=[...w.children].map(c=>c.getBoundingClientRect());
  [...w.children].forEach((c,i)=>{const cr=cols[i];c.querySelectorAll('*').forEach(e=>{const r=e.getBoundingClientRect();if(!r.width)return;
    if(r.right>cr.right+1&&getComputedStyle(e).position!=='absolute')bad.push((c.querySelector('h2')||{}).textContent+': '+e.tagName+' sticks out '+Math.round(r.right-cr.right)+'px')})})});return bad.slice(0,6)}"""
# Progress and Settings used to sit only ~40px apart, so the table's text looked like it touched Settings: keep a clear gutter between them
GAP="""()=>{const w=document.querySelector('.prog').closest('.wrap.two'),[a,b]=[...w.children].map(c=>c.getBoundingClientRect());if(b.top>=a.bottom-1)return null;
  const t=document.querySelector('.prog').getBoundingClientRect();return Math.round(b.left-t.right)}"""
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}))
        for vw,vh in [(1024,768),(1180,820),(1366,1024),(820,1180),(390,844)]:
            pg=await b.new_page(viewport={'width':vw,'height':vh})
            await pg.add_init_script("localStorage.setItem('pc.hist',%s)"%json.dumps(json.dumps(H)))
            await pg.goto(URL);await pg.wait_for_timeout(300)
            bb=await (await pg.query_selector('#gate')).bounding_box()
            await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(500)
            r=await pg.evaluate(CHECK);print(vw,vh,r)
            if r:bad.append(f'{vw}x{vh}: {r}')
            gap=await pg.evaluate(GAP);print('  gap between Progress and Settings',gap)
            if gap is not None and gap<64:bad.append(f'{vw}x{vh}: Progress/Settings gutter only {gap}px')
            await pg.screenshot(path=f'{OUT}/grown_layout_{vw}.png',full_page=True);await pg.close()
        await b.close()
    print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
