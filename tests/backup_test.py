"""Backup and restore (grown-ups' room): save every pc.* key to a file, wipe, restore it, and reject a file that isn't a backup."""
import os, asyncio, json, pathlib, sys, tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from songs_test import INIT, URL
from playwright.async_api import async_playwright
OUT=os.environ.get('SHOTS','/tmp')
async def grown(pg):
    bb=await (await pg.query_selector('#gate')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(300)
STATE={'stars':14,'seen':3,'range':{'lo':56,'hi':74,'home':62,'clo':62,'chi':71},'diff':'hard','songs':{'0':3,'my7':2},
       'keys':{'1':-2,'my7':1},'kara':{'0':3},'hist':[{'d':'12/6','a':'Echo Songs','r':'★★★'}],
       'mysongs':[{'id':7,'n':'Test Song','e':'🏰','p':[[[60,1],[64,1],[67,2]]],'w':['la la la']}],'warm':{'streak':2}}
async def main():
    bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        ctx=await b.new_context(viewport={'width':1024,'height':768},accept_downloads=True);pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(300)
        await pg.evaluate("s=>{for(const k in s)localStorage.setItem('pc.'+k,JSON.stringify(s[k]));localStorage.setItem('other','keep')}",STATE)
        await pg.reload();await pg.wait_for_timeout(300);await grown(pg)
        async with pg.expect_download() as dl:await pg.click('#bkSave')
        d=await dl.value;tmp=tempfile.mkdtemp();f=os.path.join(tmp,d.suggested_filename);await d.save_as(f)
        bk=json.load(open(f));print('file',d.suggested_filename,'|',await pg.text_content('#bkOut'))
        if not d.suggested_filename.startswith('pitch-coach-backup-') or bk.get('app')!='pitch-coach' or bk['data']!=STATE:bad.append('save')
        # a different child's state on a "new iPad"
        await pg.evaluate("()=>{localStorage.clear();localStorage.setItem('pc.stars','1');localStorage.setItem('pc.junk','5');localStorage.setItem('other','keep')}")
        await pg.reload();await pg.wait_for_timeout(300);await grown(pg)
        bf=os.path.join(tmp,'not.json');open(bf,'w').write('{"hello":1}')
        await pg.set_input_files('#bkFile',bf);await pg.wait_for_timeout(200)
        print('bad file:',await pg.text_content('#bkOut'))
        if "isn't a Pitch Coach backup" not in await pg.text_content('#bkOut') or await pg.is_visible('#bkAsk'):bad.append('reject')
        await pg.set_input_files('#bkFile',f);await pg.wait_for_timeout(200)
        what=await pg.text_content('#bkWhat');print('ask:',what)
        if not all(s in what for s in ('14 stars','G♯3–D5','song key D','1 made song','1 progress entry')):bad.append('summary')
        await pg.locator('#bkAsk').scroll_into_view_if_needed();await pg.screenshot(path=f'{OUT}/bk_ask.png')
        await pg.click('#bkGo')
        if await pg.evaluate("localStorage.getItem('pc.stars')")!='1':bad.append('needs confirm')
        await pg.click('#bkGo');await pg.wait_for_timeout(200)
        got=await pg.evaluate("()=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=localStorage.getItem(k)}return o}")
        data={k[3:]:json.loads(v) for k,v in got.items() if k.startswith('pc.')}
        print('restored',sorted(data),'|',await pg.text_content('#bkOut'))
        if data!=STATE or got.get('other')!='keep':bad.append('restore')
        if 'Test Song' not in await pg.text_content('#myList'):bad.append('made song list')
        if 'G♯3' not in await pg.text_content('#rangeTxt'):bad.append('range shown')
        await pg.click('#gBack');await pg.wait_for_timeout(200)
        n=await pg.text_content('.starN');print('home stars',n)
        if n!='14':bad.append('home stars')
        if errs:bad.append('errors: '+'; '.join(errs))
        await b.close()
    print('FAIL '+', '.join(bad) if bad else 'ALL OK')
if __name__=='__main__':asyncio.run(main())
