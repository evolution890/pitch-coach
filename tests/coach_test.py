"""Vocal Coach. Run all groups, or name them: python3 tests/coach_test.py setup
Groups: setup (Backstage settings, key kept out of the backup, Home button, Test button),
engine (a streamed turn with play_notes then show_replies), errors (401, 529, no network, error event, refusal),
context-empty (coachContext on a fresh device)."""
import os, asyncio, json, pathlib, sys, tempfile, re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from songs_test import INIT, URL
from playwright.async_api import async_playwright
from backup_test import STATE
OUT=os.environ.get('SHOTS','/tmp')
KEY='sk-test-123'
async def grown(pg):
    bb=await (await pg.query_selector('#gate')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+10);await pg.mouse.down();await pg.wait_for_timeout(1700);await pg.mouse.up();await pg.wait_for_timeout(300)
async def newpage(b,w=1024,h=768):
    ctx=await b.new_context(viewport={'width':w,'height':h},accept_downloads=True);pg=await ctx.new_page()
    pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    await pg.add_init_script(INIT);await pg.goto(URL);await pg.wait_for_timeout(300);return pg
async def setup(b):
    bad=[];pg=await newpage(b)
    if await pg.is_visible('#coachBtn'):bad.append('coachBtn visible on a fresh page')
    await grown(pg)
    seen=[]
    async def api(route):
        req=route.request;seen.append((req.headers,json.loads(req.post_data or '{}')))
        await route.fulfill(status=200,content_type='application/json',body='{"id":"m","type":"message","role":"assistant","content":[{"type":"text","text":"Hi!"}]}')
    await pg.route('https://api.anthropic.com/**',api)
    await pg.fill('#ckKey',KEY);await pg.click('#ckSave');await pg.click('#ckOn');await pg.wait_for_timeout(150)
    if await pg.get_attribute('#ckKey','type')!='password':bad.append('key not masked')
    if await pg.evaluate("localStorage.getItem('pck.key')")!=KEY:bad.append('key not stored')
    cfg=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coach')||'null')")
    if not cfg or cfg.get('on') is not True:bad.append(f'on not saved {cfg}')
    await pg.fill('#ckName','Piper');await pg.select_option('#ckMins','10');await pg.select_option('#ckTurns','30');await pg.select_option('#ckModel','claude-sonnet-5-5')
    cfg=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coach'))")
    if (cfg['name'],cfg['mins'],cfg['turns'],cfg['model'])!=('Piper',10,30,'claude-sonnet-5-5'):bad.append(f'settings {cfg}')
    await pg.click('#ckTest');await pg.wait_for_timeout(400)
    out=await pg.text_content('#ckOut')
    if 'Works' not in out:bad.append('test ok: '+out)
    if not seen:bad.append('no request')
    else:
        h,body=seen[0]
        if h.get('x-api-key')!=KEY or h.get('anthropic-version')!='2023-06-01' or h.get('anthropic-dangerous-direct-browser-access')!='true' or h.get('anthropic-beta')!='server-side-fallback-2026-07-01':bad.append(f'headers {h}')
        if body.get('model')!='claude-sonnet-5-5' or body.get('max_tokens')!=16 or body.get('stream') or 'thinking' in body:bad.append(f'body {body}')
    await pg.unroute('https://api.anthropic.com/**')
    await pg.route('https://api.anthropic.com/**',lambda r:r.fulfill(status=401,content_type='application/json',body='{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'))
    await pg.click('#ckTest');await pg.wait_for_timeout(400)
    out=await pg.text_content('#ckOut')
    if '401' not in out or 'key' not in out:bad.append('test 401: '+out)
    if KEY in await pg.evaluate("document.body.innerText"):bad.append('key shown on page')
    # backup has coach, never the key
    async with pg.expect_download() as dl:await pg.click('#bkSave')
    d=await dl.value;f=os.path.join(tempfile.mkdtemp(),d.suggested_filename);await d.save_as(f);txt=open(f).read()
    if 'coach' not in json.loads(txt)['data']:bad.append('backup lacks coach')
    if KEY in txt or 'pck' in txt:bad.append('key in backup')
    await pg.click('#gBack');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#coachBtn'):bad.append('coachBtn hidden when ready')
    else:
        bb=await (await pg.query_selector('#coachBtn')).bounding_box()
        if bb['height']<60:bad.append(f"coachBtn height {bb['height']}")
        if re.search(r'\d',await pg.text_content('#coachBtn')):bad.append('digits on coachBtn')
    await pg.screenshot(path=f'{OUT}/coach_home.png')
    # paused or minutes used up: not ready
    for what,js in (('paused',"localStorage.setItem('pc.coachHold',JSON.stringify({why:'worry',t:Date.now()}))"),('minutes used',"localStorage.setItem('pc.coachDay',JSON.stringify({d:new Date().toLocaleDateString('en-CA'),s:600}))")):
        await pg.evaluate(js);await pg.reload();await pg.wait_for_timeout(300)
        if await pg.is_visible('#coachBtn'):bad.append(f'coachBtn visible when {what}')
        await pg.evaluate("localStorage.removeItem('pc.coachHold');localStorage.removeItem('pc.coachDay')")
    # on but no key: hidden
    await pg.evaluate("localStorage.removeItem('pck.key')");await pg.reload();await pg.wait_for_timeout(300)
    if await pg.is_visible('#coachBtn'):bad.append('coachBtn visible with no key')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
def sse(blocks,stop='end_turn'):
    """A Messages API stream: blocks are ('text',str) or ('tool',id,name,input)."""
    ev=[('message_start',{'type':'message_start','message':{'id':'msg_1','type':'message','role':'assistant','content':[],'model':'claude-opus-5-5','stop_reason':None,'usage':{'input_tokens':5,'output_tokens':1}}}),('ping',{'type':'ping'})]
    for i,b in enumerate(blocks):
        if b[0]=='text':
            ev.append(('content_block_start',{'type':'content_block_start','index':i,'content_block':{'type':'text','text':''}}))
            t=b[1];parts=[t[j:j+7] for j in range(0,len(t),7)]
            for q in parts:ev.append(('content_block_delta',{'type':'content_block_delta','index':i,'delta':{'type':'text_delta','text':q}}))
        else:
            ev.append(('content_block_start',{'type':'content_block_start','index':i,'content_block':{'type':'tool_use','id':b[1],'name':b[2],'input':{}}}))
            js=json.dumps(b[3]);h=len(js)//2
            for q in (js[:h],js[h:]):ev.append(('content_block_delta',{'type':'content_block_delta','index':i,'delta':{'type':'input_json_delta','partial_json':q}}))
        ev.append(('content_block_stop',{'type':'content_block_stop','index':i}))
    if stop:
        ev.append(('message_delta',{'type':'message_delta','delta':{'stop_reason':stop,'stop_sequence':None},'usage':{'output_tokens':20}}))
        ev.append(('message_stop',{'type':'message_stop'}))
    return ''.join(f'event: {e}\ndata: {json.dumps(d)}\n\n' for e,d in ev)
async def seeded(b,state=STATE):
    pg=await newpage(b)
    await pg.evaluate("([s,k])=>{for(const x in s)localStorage.setItem('pc.'+x,JSON.stringify(s[x]));localStorage.setItem('pck.key',k);localStorage.setItem('pc.coach',JSON.stringify({on:true,name:'Piper',mins:15,turns:20,model:'claude-opus-5-5'}))}",[state,KEY])
    await pg.reload();await pg.wait_for_timeout(300);return pg
async def engine(b):
    bad=[];pg=await seeded(b);seen=[]
    replies=[sse([('text','Great singing today! Listen to this.'),('tool','toolu_1','play_notes',{'notes':['D4','E4']})],'tool_use'),
             sse([('text',"That was your home note and the next one. Want to try?"),('tool','toolu_2','show_replies',{'replies':['Yes!',"What's a key?"]})],'tool_use'),
             sse([('text','A key is a family of notes that belong together. Want to hear your home note?')])]
    async def api(route):
        req=route.request;seen.append((req.headers,json.loads(req.post_data or '{}')))
        await route.fulfill(status=200,content_type='text/event-stream',body=replies[min(len(seen),len(replies))-1])
    await pg.route('https://api.anthropic.com/**',api)
    await pg.evaluate("window.__played=[]")
    await pg.evaluate("window.coachTurn('hi')")
    ck=await pg.evaluate("({...window.__coach,ctl:null})")
    if len(seen)!=2:bad.append(f'{len(seen)} requests, want 2')
    if seen:
        h,body=seen[0]
        if h.get('x-api-key')!=KEY or h.get('anthropic-version')!='2023-06-01' or h.get('anthropic-dangerous-direct-browser-access')!='true' or h.get('anthropic-beta')!='server-side-fallback-2026-07-01' or 'application/json' not in h.get('content-type',''):bad.append(f'headers {h}')
        if body.get('model')!='claude-opus-5-5' or body.get('stream') is not True or body.get('max_tokens')!=1024 or 'thinking' in body:bad.append('body basics '+json.dumps({k:v for k,v in body.items() if k not in('system','messages','tools')}))
        if body.get('output_config')!={'effort':'low'} or body.get('fallbacks')!='default':bad.append('output_config/fallbacks')
        sy=body.get('system') or []
        if not isinstance(sy,list) or not sy:bad.append('system not blocks')
        else:
            txt=' '.join(x.get('text','') for x in sy)
            if '40 words' not in txt:bad.append('system lacks 40 words')
            if 'D4' not in txt or 'Piper' not in txt:bad.append('context lacks D4 home or name')
            if sy[-1].get('cache_control')!={'type':'ephemeral'}:bad.append('no cache_control on last system block')
        tn=sorted(t['name'] for t in body.get('tools',[]))
        if tn!=['flag','play_notes','show_replies']:bad.append(f'tools {tn}')
        if not all(t.get('strict') is True and t['input_schema'].get('additionalProperties') is False for t in body.get('tools',[])):bad.append('tools not strict')
        m0=body.get('messages',[])
        if len(m0)!=1 or m0[0]['role']!='user' or 'hi' not in json.dumps(m0[0]['content']):bad.append(f'first messages {m0}')
    if len(seen)>=2:
        ms=seen[1][1]['messages'];roles=[m['role'] for m in ms]
        if roles!=['user','assistant','user']:bad.append(f'request 2 roles {roles}')
        else:
            a=ms[1]['content']
            if not any(x.get('type')=='tool_use' and x.get('id')=='toolu_1' and x.get('input')=={'notes':['D4','E4']} for x in a):bad.append(f'assistant turn kept wrong {a}')
            if not any(x.get('type')=='text' and x.get('text')=='Great singing today! Listen to this.' for x in a):bad.append('assistant text not kept')
            u=ms[2]['content']
            if not any(x.get('type')=='tool_result' and x.get('tool_use_id')=='toolu_1' for x in u):bad.append(f'no tool_result for play_notes {u}')
    pl=await pg.evaluate("window.__played")
    if len(pl)!=2 or abs(pl[0]-293.66)>1 or abs(pl[1]-329.63)>1:bad.append(f'played {pl}')
    if ck['replies']!=['Yes!',"What's a key?"]:bad.append(f"replies {ck['replies']}")
    if re.search(r'\d',ck['caption']):bad.append('digits in caption '+ck['caption'])
    if 'Want to try?' not in ck['caption']:bad.append('caption '+ck['caption'])
    if ck['state']!='idle' or ck['busy']:bad.append(f"state {ck['state']} busy {ck['busy']}")
    # the terminal show_replies result goes first in the next user message
    await pg.evaluate("window.coachTurn(\"What's a key?\")")
    if len(seen)!=3:bad.append(f'{len(seen)} requests after turn 2')
    else:
        ms=seen[2][1]['messages'];last=ms[-1]['content']
        if [m['role'] for m in ms]!=['user','assistant','user','assistant','user']:bad.append('turn 2 roles')
        elif not(last[0].get('type')=='tool_result' and last[0].get('tool_use_id')=='toolu_2' and last[-1].get('type')=='text' and last[-1].get('text')=="What's a key?"):bad.append(f'turn 2 content {last}')
        if seen[2][1]['system']!=seen[0][1]['system']:bad.append('system changed between turns (breaks the cache)')
    ck=await pg.evaluate("({...window.__coach,ctl:null})")
    if ck['replies']:bad.append('replies not cleared by a reply without them')
    if ck['turns']!=2:bad.append(f"turns {ck['turns']}")
    # a digit from the model never reaches the caption
    await pg.unroute('https://api.anthropic.com/**')
    await pg.route('https://api.anthropic.com/**',lambda r:r.fulfill(status=200,content_type='text/event-stream',body=sse([('text','You sang 12 notes in 3 songs! Want more?')])))
    await pg.evaluate("window.coachTurn('ok')")
    cap=await pg.evaluate("window.__coach.caption")
    if re.search(r'\d',cap) or 'notes in' not in cap:bad.append('digit caption '+cap)
    # context for a take: report card, key and held notes
    ctx=await pg.evaluate("""()=>{const P=[];let t=0;for(const m of [62,64,66,67,69,67,66,64,62]){for(let i=0;i<24;i++){P.push({t,m:m+(i<3?-.3:0)});t+=.025}for(let i=0;i<4;i++){P.push({t,m:null});t+=.025}}
      return window.coachContext('sing',{r:{pts:P,dur:t}})}""")
    for w in ('D4','Try this next','Held notes','Key:'):
        if w not in ctx:bad.append(f'take context lacks {w}')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
async def errors(b):
    bad=[];pg=await seeded(b)
    async def one(name,handler,state='resting',status='skip'):
        await pg.unroute('https://api.anthropic.com/**');await pg.route('https://api.anthropic.com/**',handler)
        await pg.evaluate("localStorage.removeItem('pc.coachErr');window.__coach.state='idle';window.__coach.err=''")
        await pg.evaluate("window.coachTurn('hi')")
        ck=await pg.evaluate("({...window.__coach,ctl:null})");e=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachErr')||'null')")
        if ck['state']!=state:bad.append(f"{name}: state {ck['state']}")
        if ck['busy']:bad.append(f'{name}: still busy')
        if status!='skip' and (not e or e.get('status')!=status):bad.append(f'{name}: coachErr {e}')
        if state=='resting' and (not ck['err'] or not e or not e.get('msg') or not e.get('t')):bad.append(f"{name}: err {ck['err']!r} {e}")
        if ck['msgs']:bad.append(f"{name}: failed turn kept in msgs ({len(ck['msgs'])})")
        return ck
    await one('401',lambda r:r.fulfill(status=401,content_type='application/json',body='{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'),status=401)
    await one('529',lambda r:r.fulfill(status=529,content_type='application/json',body='{"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'),status=529)
    await one('abort',lambda r:r.abort(),status=None)
    body=sse([('text','Hello there friend, ')],None)+'event: error\ndata: {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}\n\n'
    await one('error event',lambda r:r.fulfill(status=200,content_type='text/event-stream',body=body))
    ck=await one('refusal',lambda r:r.fulfill(status=200,content_type='text/event-stream',body=sse([('text','I ')],'refusal')),state='idle')
    if ck['caption']!="Let's try that another way!":bad.append('refusal caption '+ck['caption'])
    if await pg.evaluate("localStorage.getItem('pc.coachErr')"):bad.append('refusal stored as error')
    # after the refusal the next request is a clean conversation
    seen=[]
    async def ok(route):
        seen.append(json.loads(route.request.post_data));await route.fulfill(status=200,content_type='text/event-stream',body=sse([('text','Sure! Want to sing?')]))
    await pg.unroute('https://api.anthropic.com/**');await pg.route('https://api.anthropic.com/**',ok)
    await pg.evaluate("window.coachTurn('sing with me')")
    if not seen or [m['role'] for m in seen[0]['messages']]!=['user']:bad.append(f"after refusal {seen and seen[0]['messages']}")
    if await pg.evaluate("window.__coach.state")!='idle':bad.append('not idle after good turn')
    # a reply cut off by max_tokens mid tool_use: the next turn must still answer every tool_use id
    parts=sse([('text','Let me give you choices. '),('tool','toolu_cut','show_replies',{'replies':['Yes!','No thanks']})],'max_tokens').split('\n\n')
    del parts[-5]  # drop the second half of the tool JSON
    cut='\n\n'.join(parts)
    seen2=[]
    async def cutter(route):
        seen2.append(json.loads(route.request.post_data));await route.fulfill(status=200,content_type='text/event-stream',body=cut if len(seen2)==1 else sse([('text','Okay, tell me more!')]))
    await pg.unroute('https://api.anthropic.com/**');await pg.route('https://api.anthropic.com/**',cutter)
    await pg.evaluate("window.__coach.msgs=[];window.__coach.pend=[]")
    await pg.evaluate("window.coachTurn('give me choices')");await pg.evaluate("window.coachTurn('ok')")
    if len(seen2)!=2:bad.append(f'cutoff: {len(seen2)} requests')
    else:
        ms=seen2[1]['messages']
        for i,m in enumerate(ms):
            ids=[x['id'] for x in m['content'] if x.get('type')=='tool_use'] if m['role']=='assistant' and isinstance(m['content'],list) else []
            if ids:
                got=[x for x in (ms[i+1]['content'] if i+1<len(ms) else []) if x.get('type')=='tool_result']
                if sorted(x['tool_use_id'] for x in got)!=sorted(ids):bad.append(f'cutoff: tool_use {ids} unmatched ({got})')
                if not all(x.get('is_error') for x in got):bad.append('cutoff: results not errors')
    if await pg.evaluate("window.__coach.state")!='idle':bad.append('cutoff: not idle')
    if KEY in json.dumps(await pg.evaluate("localStorage.getItem('pc.coachErr')")):bad.append('key in coachErr')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
async def context_empty(b):
    bad=[];pg=await newpage(b)
    ctx=await pg.evaluate("window.coachContext('home')")
    if not isinstance(ctx,str) or 'not measured' not in ctx:bad.append(f'context {ctx!r}')
    elif 'friend' not in ctx:bad.append('no friend fallback')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
GROUPS={'setup':setup,'engine':engine,'errors':errors,'context-empty':context_empty}
async def main():
    names=sys.argv[1:] or list(GROUPS);fails=0
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--autoplay-policy=no-user-gesture-required"])
        for n in names:
            try:bad=await GROUPS[n](b)
            except Exception as e:bad=[f'exception {type(e).__name__}: {str(e)[:200]}']
            print(f'FAIL {n}: '+'; '.join(bad) if bad else f'PASS {n}');fails+=bool(bad)
        await b.close()
    sys.exit(1 if fails else 0)
if __name__=='__main__':asyncio.run(main())
