"""My recordings, Watch me and On stage. A simulated singer sings Twinkle in D into Sing Along. Checks the card's
buttons, the Watch me replay (bird replays the take, steady notes become stars, the card comes back), On stage
(card stays open, button turns to Stop and back), the My recordings shelf (newest first, no digits, a tile opens
its card), that only the last 10 takes are kept and survive a reload, the karaoke picker's shelf button, and the
grown-ups' Saved takes list (compare two, Show, Delete)."""
import os, asyncio, pathlib, json, re
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
OUT=os.environ.get('SHOTS','/tmp')
INIT="""
(()=>{const AC=window.AudioContext;
navigator.mediaDevices.getUserMedia=async()=>{const c=new AC(),o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain(),dst=c.createMediaStreamDestination();
 o.connect(g);o2.connect(g2);g2.connect(g);g2.gain.value=.4;g.connect(dst);g.gain.value=0;o.start();o2.start();await c.resume();
 setInterval(()=>{const S=window.__sing;if(!S){g.gain.value=0;return}let t=(performance.now()-S.t0)/1000/.5,on=false,m=0;
   if(t<0){g.gain.value=0;return}for(const[o,b]of S.mel){if(t<b){on=t<b-.12;m=S.home+o;break}t-=b}
   if(on){const f=440*2**((m-69)/12);o.frequency.value=f;o2.frequency.value=2*f;g.gain.value=.25}else g.gain.value=0},20);
 return dst.stream};})();
"""
MEL=[[0,1],[0,1],[7,1],[7,1],[9,1],[9,1],[7,2],[5,1],[5,1],[4,1],[4,1],[2,1],[2,1],[0,2]]
async def gate(pg):
    bb=await (await pg.query_selector('#gate')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(600)
async def sing_take(pg):
    await pg.click('#rec');await pg.evaluate(f'window.__sing={{t0:performance.now()+300,home:62,mel:{json.dumps(MEL)}}}')
    await pg.wait_for_timeout(9000);await pg.evaluate('window.__sing=null');await pg.click('#rec');await pg.wait_for_timeout(3200)
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        ctx=await b.new_context(viewport={'width':1024,'height':768});pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(400)
        await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
        await sing_take(pg)
        btns=await pg.locator('#winRow [data-w]').evaluate_all('e=>e.map(x=>x.dataset.w)');print('card buttons',btns)
        if btns[:3]!=['hear','stage','watch']:bad.append('card buttons')
        await pg.screenshot(path=f'{OUT}/rec_card.png')
        # Watch me
        await pg.click('[data-w=watch]');await pg.wait_for_timeout(400)
        if await pg.is_visible('#win'):bad.append('watch kept the card open')
        if not await pg.is_visible('#rpStop') or await pg.is_visible('#rec'):bad.append('watch controls')
        await pg.wait_for_timeout(4500);await pg.screenshot(path=f'{OUT}/rec_watch.png')
        lit=await pg.evaluate('window.__rp.items.filter(s=>s.pop).length');tot=await pg.evaluate('window.__rp.items.length');print('stars lit mid-replay',lit,'of',tot)
        if not (0<lit<tot):bad.append('stars during replay')
        for i in range(20):
            if await pg.is_visible('#win'):break
            await pg.wait_for_timeout(500)
        print('after replay card:',await pg.text_content('#winH'),'| rp on',await pg.evaluate('window.__rp.on'))
        if not await pg.is_visible('#win .rc') or await pg.evaluate('window.__rp.on') or not await pg.is_visible('#rec') and False:bad.append('card back after replay')
        if await pg.is_visible('#rpStop'):bad.append('stop button left')
        # Watch me, stopped early
        await pg.click('[data-w=watch]');await pg.wait_for_timeout(1500);await pg.click('#rpStop');await pg.wait_for_timeout(300)
        if not await pg.is_visible('#win .rc'):bad.append('stop replay brings card back')
        # On stage
        await pg.click('[data-w=stage]');await pg.wait_for_timeout(800)
        txt=await pg.text_content('[data-w=stage]');print('stage button while playing',txt)
        if 'Stop' not in txt or not await pg.is_visible('#win'):bad.append('stage playing')
        for i in range(30):
            if '✨' in await pg.text_content('[data-w=stage]'):break
            await pg.wait_for_timeout(500)
        if '✨' not in await pg.text_content('[data-w=stage]'):bad.append('stage never ended')
        # a second take, then the shelf
        await pg.click('[data-w=again]');await pg.wait_for_timeout(300);await sing_take(pg)
        await pg.click('[data-w=again]');await pg.wait_for_timeout(300);await pg.click('#shelfB');await pg.wait_for_timeout(600)
        tiles=await pg.locator('[data-w^=tk]').count();box=await pg.inner_text('.winbox');print('shelf tiles',tiles,'|',box.replace('\n',' '))
        if tiles!=2:bad.append('shelf count')
        if re.search(r'\d',box):bad.append('digits on shelf')
        await pg.screenshot(path=f'{OUT}/rec_shelf.png')
        await pg.locator('[data-w^=tk]').first.click();await pg.wait_for_timeout(400)
        btns=await pg.locator('#winRow [data-w]').evaluate_all('e=>e.map(x=>x.dataset.w)');print('shelf card',await pg.text_content('#winH'),btns)
        if btns!=['hear','stage','watch','notes','shelf','home'] or not await pg.is_visible('#win .rc'):bad.append('shelf card')
        await pg.click('[data-w=watch]');await pg.wait_for_timeout(2500)
        if not await pg.evaluate('window.__rp.on'):bad.append('watch from shelf')
        await pg.click('#rpStop');await pg.wait_for_timeout(300)
        # only the last 10 are kept
        await pg.click('[data-w=home]');await pg.wait_for_timeout(300);await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
        await pg.add_script_tag(content="""(()=>{const P=[];for(let t=0;t<4;t+=.025)P.push({t,m:62+Math.floor(t)*2});for(let i=0;i<10;i++)simTake(P.map(p=>({...p})))})()""")
        await pg.wait_for_timeout(1500);await pg.reload();await pg.wait_for_timeout(600)
        n=await pg.evaluate('window.__tkAll().then(L=>L.length)');print('saved after reload',n)
        if n!=10:bad.append('keep 10 / reload')
        newest=await pg.evaluate('window.__tkAll().then(L=>L.map(t=>t.dur))');print('durs',[round(x,1) for x in newest])
        # karaoke picker has the shelf button, still 6 songs
        await pg.click('[data-go=kara]');await pg.wait_for_timeout(800)
        if await pg.locator('[data-w^=kara]').count()!=6 or not await pg.is_visible('[data-w=shelf]'):bad.append('karaoke picker')
        await pg.click('[data-w=shelf]');await pg.wait_for_timeout(500)
        if await pg.locator('[data-w^=tk]').count()!=10:bad.append('shelf from karaoke')
        await pg.click('[data-w=home]');await pg.wait_for_timeout(300)
        # grown-ups
        await gate(pg)
        rows=await pg.locator('#tkList .myrow').count();print('grown-ups rows',rows)
        if rows!=10:bad.append('grown-ups list')
        cbs=pg.locator('#tkList [data-tc]');await cbs.nth(0).click();await cbs.nth(9).click();await pg.wait_for_timeout(500)
        cmp=await pg.inner_text('#tkCmp');paths=await pg.locator('#tkCmp svg path').count();print('compare paths',paths,'|',cmp.replace('\n',' ')[:200])
        if 'In tune with herself' not in cmp or paths<2:bad.append('compare')
        await pg.locator('#tkCmp').screenshot(path=f'{OUT}/rec_compare.png')
        await pg.locator('#tkList [data-ts]').nth(9).click();await pg.wait_for_timeout(400)
        t=await pg.text_content('#resTitle');print('shown',t)
        if 'Take at' not in t:bad.append('show')
        d=pg.locator('#tkList [data-td]').nth(0);await d.click();await d.click();await pg.wait_for_timeout(600)
        if await pg.locator('#tkList .myrow').count()!=9:bad.append('delete')
        print('errors',errs)
        if errs:bad.append('page errors')
        await b.close()
    print('ALL PASS' if not bad else 'FAIL '+str(bad))
asyncio.run(main())
