"""Vocal Coach. Run all groups, or name them: python3 tests/coach_test.py setup
Groups: setup (Backstage settings, key kept out of the backup, Home button, Test button),
engine (a streamed turn with play_notes then show_replies), errors (401, 529, no network, error event, refusal),
context-empty (coachContext on a fresh device),
screen (the coach screen from Home, Spotlight, Showtime and the shelf), fallback (typing), interrupt (mic cuts the coach off), quit (✕ mid-reply, the partial chat saved),
limits (daily minutes, turn cap, error line), flag (worry/throat pause, Backstage Resume), chats (transcripts, cap, report line),
flag-early (a flag saved before the reply finishes: ✕, the mic, a cut stream), fallback-block (a mid-output fallback echoed correctly; tool inputs clamped),
unlock (iOS audio unlock on the coach's taps),
takes (take ids in the context and the play_my_take tool),
go (open_activity and its confirm: Not now, an unknown song, Let's go! for each kind), back (Back to coach, #back, Take a bow, limits while away, one chat, a finished run kept after Encore!),
prac-go (start_practise: a saved Spotlight take drilled from the coach, Back to coach, ✕ mid-drill, error results)."""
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
def schema_bad(tools,where):
    """Strict tool schemas: no numeric or array-size limits (strict mode refuses them), additionalProperties:false on every object, minItems only 0/1."""
    bad=[]
    def walk(x,path):
        if isinstance(x,dict):
            for k in ('minimum','maximum','exclusiveMinimum','exclusiveMaximum','maxItems','multipleOf'):
                if k in x:bad.append(f'{where}: {path} has {k}')
            if x.get('type')=='object' and x.get('additionalProperties') is not False:bad.append(f'{where}: {path} object without additionalProperties:false')
            if 'minItems' in x and x['minItems'] not in (0,1):bad.append(f'{where}: {path} minItems {x["minItems"]}')
            for k,v in x.items():walk(v,path+'.'+k)
        elif isinstance(x,list):
            for i,v in enumerate(x):walk(v,f'{path}[{i}]')
    for t in tools:
        if t.get('strict') is not True:bad.append(f"{where}: {t.get('name')} not strict")
        walk(t.get('input_schema'),t.get('name'))
    return bad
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
        # the Test button checks the same tools a chat sends (strict schemas the API must accept)
        if not {'flag','play_notes','show_replies','play_my_take'}<={t.get('name') for t in body.get('tools') or []}:bad.append(f"Test request tools {[t.get('name') for t in body.get('tools') or []]}")
        else:bad+=schema_bad(body['tools'],'Test')
    await pg.unroute('https://api.anthropic.com/**')
    await pg.route('https://api.anthropic.com/**',lambda r:r.fulfill(status=401,content_type='application/json',body='{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'))
    await pg.click('#ckTest');await pg.wait_for_timeout(400)
    out=await pg.text_content('#ckOut')
    if '401' not in out or 'key' not in out:bad.append('test 401: '+out)
    if KEY in await pg.evaluate("document.body.innerText"):bad.append('key shown on page')
    # backup has coach, never the key, and never this device's grown-up pause (coachHold)
    await pg.evaluate("localStorage.setItem('pc.coachHold',JSON.stringify({why:'worry',t:1}))")
    async with pg.expect_download() as dl:await pg.click('#bkSave')
    d=await dl.value;f=os.path.join(tempfile.mkdtemp(),d.suggested_filename);await d.save_as(f);txt=open(f).read()
    if 'coach' not in json.loads(txt)['data']:bad.append('backup lacks coach')
    if KEY in txt or 'pck' in txt:bad.append('key in backup')
    if 'coachHold' in json.loads(txt)['data']:bad.append('coachHold in backup')
    # restoring keeps this device's hold, and never brings one back from the file
    o=json.loads(txt);o['data']['coachHold']={'why':'throat','t':2};f2=os.path.join(tempfile.mkdtemp(),'b.json');open(f2,'w').write(json.dumps(o))
    async def restore(path):
        await pg.set_input_files('#bkFile',path);await pg.wait_for_timeout(200);await pg.click('#bkGo');await pg.click('#bkGo');await pg.wait_for_timeout(200)
    await restore(f2)
    h=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachHold')||'null')")
    if h!={'why':'worry','t':1}:bad.append(f'restore changed the hold {h}')
    await pg.evaluate("localStorage.removeItem('pc.coachHold')");await restore(f2)
    if await pg.evaluate("localStorage.getItem('pc.coachHold')"):bad.append('restore brought a hold back')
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
        if not await pg.is_visible('#coachBtn') or 'sleep' not in (await pg.get_attribute('#coachBtn','class') or ''):bad.append(f'coachBtn not sleeping when {what}')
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
        if b[0]=='raw':
            ev.append(('content_block_start',{'type':'content_block_start','index':i,'content_block':b[1]}))
        elif b[0]=='text':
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
        if body.get('model')!='claude-opus-5-5' or body.get('stream') is not True or body.get('max_tokens')!=2048 or 'thinking' in body:bad.append('body basics '+json.dumps({k:v for k,v in body.items() if k not in('system','messages','tools')}))
        if body.get('output_config')!={'effort':'low'} or body.get('fallbacks')!='default':bad.append('output_config/fallbacks')
        sy=body.get('system') or []
        if not isinstance(sy,list) or not sy:bad.append('system not blocks')
        else:
            txt=' '.join(x.get('text','') for x in sy)
            if '40 words' not in txt:bad.append('system lacks 40 words')
            if 'except after a worry or a sore throat: then no question' not in txt:bad.append('system lacks the no-question exception for worries')
            if 'D4' not in txt or 'Piper' not in txt:bad.append('context lacks D4 home or name')
            if sy[-1].get('cache_control')!={'type':'ephemeral'}:bad.append('no cache_control on last system block')
        tn=sorted(t['name'] for t in body.get('tools',[]))
        if tn!=sorted(['flag','play_notes','show_replies','play_my_take','open_activity','start_practise']):bad.append(f'tools {tn}')
        if not all(t.get('strict') is True and t['input_schema'].get('additionalProperties') is False for t in body.get('tools',[])):bad.append('tools not strict')
        bad+=schema_bad(body.get('tools',[]),'chat')
        if not any(x.get('minItems')==1 for t in body.get('tools',[]) for x in t['input_schema']['properties'].values() if x.get('type')=='array'):bad.append('minItems:1 dropped')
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

# ---------- Task 3: the coach screen ----------
# Speech stubs: a fake SpeechRecognition (start() sends an interim result; stop() sends the final window.__heard, default
# "why do I go flat", then end) and speechSynthesis.speak/cancel wrapped to record texts and fire onend after window.__ttsMs.
SPEECH="""(()=>{window.__utt=[];window.__cancels=0;window.__ttsMs=50;window.__caps=[];
 const ss=window.speechSynthesis;
 if(ss){ss.speak=function(u){window.__utt.push(u.text);setTimeout(()=>{u.onstart&&u.onstart({})},0);setTimeout(()=>{u.onend&&u.onend({})},window.__ttsMs)};
  ss.cancel=function(){window.__cancels++}}
 const ev=(t,fin)=>{const r=[{transcript:t}];r.isFinal=fin;return{resultIndex:0,results:[r]}};
 class FakeSR{constructor(){this.lang='';this.interimResults=false;window.__sr=this;window.__srN=(window.__srN||0)+1}
  start(){this.on=true;if(window.__srFail){setTimeout(()=>{this.onerror&&this.onerror({error:'not-allowed'});this.onend&&this.onend({})},10);return}
   if(window.__heard!=='')setTimeout(()=>{if(this.on&&this.onresult)this.onresult(ev('why do',false))},40)}
  stop(){if(!this.on)return;this.on=false;setTimeout(()=>{const t=window.__heard??'why do I go flat';if(t&&this.onresult)this.onresult(ev(t,true));this.onend&&this.onend({})},30)}
  abort(){this.on=false;setTimeout(()=>{this.onend&&this.onend({})},0)}}
 if(window.__noSR){window.SpeechRecognition=undefined;window.webkitSpeechRecognition=undefined}else{window.SpeechRecognition=FakeSR;window.webkitSpeechRecognition=FakeSR}
 document.addEventListener('DOMContentLoaded',()=>{const c=document.querySelector('#ckCap');if(c)new MutationObserver(()=>window.__caps.push(c.textContent)).observe(c,{childList:true,characterData:true,subtree:true})})})();"""
def say_sse(text,replies=None):
    b=[('text',text)]
    if replies:b.append(('tool','toolu_r'+str(abs(hash(text))%999),'show_replies',{'replies':replies}))
    return sse(b,'tool_use' if replies else 'end_turn')
async def coachpage(b,w=1024,h=768,init=None,noSR=False,state=STATE):
    ctx=await b.new_context(viewport={'width':w,'height':h});pg=await ctx.new_page()
    pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    if noSR:await pg.add_init_script('window.__noSR=1')
    await pg.add_init_script(init or INIT);await pg.add_init_script(SPEECH);await pg.goto(URL);await pg.wait_for_timeout(300)
    await pg.evaluate("([s,k])=>{for(const x in s)localStorage.setItem('pc.'+x,JSON.stringify(s[x]));localStorage.setItem('pck.key',k);localStorage.setItem('pc.coach',JSON.stringify({on:true,name:'Piper',mins:15,turns:20,model:'claude-opus-5-5'}))}",[state,KEY])
    await pg.reload();await pg.wait_for_timeout(300);return pg
async def api(pg,replies,delay=None):
    """Mock the API: replies[i] answers request i (the last one repeats). delay[i] seconds before answering. Returns the request bodies."""
    seen=[];pg.failed=[]
    pg.on('requestfailed',lambda r:pg.failed.append(r.url) if 'anthropic' in r.url else None)
    async def h(route):
        i=len(seen);seen.append(json.loads(route.request.post_data or '{}'))
        d=(delay or {}).get(i,0)
        if d:await asyncio.sleep(d)
        try:await route.fulfill(status=200,content_type='text/event-stream',body=replies[min(i,len(replies)-1)])
        except Exception:pg.failed.append('handler:aborted')
    await pg.route('https://api.anthropic.com/**',h);return seen
def last_text(body):
    c=body['messages'][-1]['content'];return ' '.join(x.get('text','') for x in c if x.get('type')=='text')
def sys_text(body):return ' '.join(x.get('text','') for x in body.get('system',[]))
async def utts(pg):return [u for u in await pg.evaluate('window.__utt') if u and u.strip()]
async def kid_checks(pg,bad,where):
    if re.search(r'\d',await pg.inner_text('#coach')):bad.append(f'{where}: digits on the coach screen')
    for bb in await pg.locator('#coach button:visible').evaluate_all('e=>e.map(x=>[x.id||x.className,x.getBoundingClientRect().height])'):
        if bb[1]<60:bad.append(f'{where}: button {bb[0]} {bb[1]:.0f}px tall')
async def hold(pg,sel,ms=500):
    bb=await (await pg.query_selector(sel)).bounding_box()
    await pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2);await pg.mouse.down();await pg.wait_for_timeout(ms);await pg.mouse.up()
async def screen(b):
    bad=[];os.makedirs('/tmp/coach',exist_ok=True)
    pg=await coachpage(b)
    seen=await api(pg,[say_sse('Hi Piper! Your singing has been lovely. What would you like to work on?',['Why do I go flat?','Show me!',"What's a key?"]),
                       say_sse('Going flat means a note sinks a little low. Want to hear it?',['Yes please!','No thanks']),
                       say_sse('Here it is. Ready to try?')])
    await pg.click('#coachBtn');await pg.wait_for_timeout(900)
    if not await pg.is_visible('#coach'):bad.append('coach screen not shown');return bad
    t=await pg.inner_text('#coach h2')
    if 'Vocal Coach' not in t:bad.append(f'title {t!r}')
    if not await pg.is_visible('#ckOwl'):bad.append('owl hidden')
    if len(seen)!=1:bad.append(f'{len(seen)} opening requests')
    else:
        lt=last_text(seen[0])
        if not lt.startswith('(') or 'Home' not in lt:bad.append(f'opening text {lt!r}')
    cap=await pg.inner_text('#ckCap');u=await utts(pg)
    if 'What would you like to work on?' not in cap:bad.append(f'caption {cap!r}')
    if u!=['Hi Piper!','Your singing has been lovely.','What would you like to work on?']:bad.append(f'utterances {u}')
    if 'Home' in ' '.join(await pg.evaluate('window.__caps')):bad.append('opening stage direction captioned')
    rs=await pg.locator('#ckReplies .ckr').all_inner_texts()
    if rs!=['Why do I go flat?','Show me!',"What's a key?"]:bad.append(f'replies {rs}')
    if not await pg.is_visible('#ckMic') or await pg.is_visible('#ckType'):bad.append('mic not shown (or Type shown) with recognition')
    await kid_checks(pg,bad,'home open')
    await pg.screenshot(path='/tmp/coach/coach-ipad.png')
    await hold(pg,'#ckMic',500);await pg.wait_for_timeout(800)
    if len(seen)<2 or 'why do I go flat' not in last_text(seen[1]):bad.append(f'mic turn {[last_text(x) for x in seen]}')
    if (await pg.evaluate('window.__sr.lang'))!='en-US' or not await pg.evaluate('window.__sr.interimResults'):bad.append('recognition settings')
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(700)
    if len(seen)<3 or last_text(seen[2])!='Yes please!':bad.append(f'reply tap {[last_text(x) for x in seen]}')
    if 'Ready to try?' not in await pg.inner_text('#ckCap'):bad.append('third caption')
    await kid_checks(pg,bad,'after turns')
    # empty transcript: a gentle caption and no request
    await pg.evaluate("window.__heard=''");n=len(seen)
    await hold(pg,'#ckMic',300);await pg.wait_for_timeout(500)
    if len(seen)!=n:bad.append('empty transcript sent a request')
    if "didn't catch that" not in (await pg.inner_text('#ckCap')).replace('’',"'"):bad.append('no gentle caption for silence')
    await pg.click('#ckX');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#home'):bad.append('✕ did not go home')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    # phone layout
    ph=await coachpage(b,390,844);await api(ph,[say_sse('Hi Piper! What would you like to work on today?',['Why do I go flat?','Show me!',"What's a key?"])])
    await ph.click('#coachBtn');await ph.wait_for_timeout(900);await kid_checks(ph,bad,'phone')
    for sel in ('#ckMic','#ckReplies .ckr >> nth=2','#ckX'):
        bb=await ph.locator(sel).bounding_box()
        if not bb or bb['x']<0 or bb['x']+bb['width']>390 or bb['y']+bb['height']>844:bad.append(f'phone: {sel} off screen {bb}')
    await ph.screenshot(path='/tmp/coach/coach-phone.png')
    # from the Spotlight card: the take's tip is in the first request's context
    sg=await coachpage(b);seen=await api(sg,[say_sse('That was a lovely song! Want to practise one note?',['Yes!'])])
    await sg.click('[data-go=sing]');await sg.wait_for_timeout(800)
    await sg.add_script_tag(content="simTake(("+MAKE+")({low:[2,3,11]}))")
    try:await sg.wait_for_selector('#winRow [data-w=coach]',timeout=8000)
    except Exception:bad.append('no coach button on the Spotlight card')
    else:
        lb=await sg.inner_text('#winRow [data-w=coach]')
        if lb!='🦉 Talk to my coach':bad.append(f'card button label {lb!r}')
        await sg.add_script_tag(content="window.__tip=lastTake().card.tip[1]");tip=await sg.evaluate('window.__tip')
        await sg.click('#winRow [data-w=coach]');await sg.wait_for_timeout(900)
        if not await sg.is_visible('#coach'):bad.append('card button did not open the coach')
        if not seen:bad.append('no request from the card')
        else:
            if tip not in sys_text(seen[0]):bad.append(f'tip {tip!r} not in context')
            if 'Spotlight' not in last_text(seen[0]) or await sg.evaluate('window.__coach.from')!='sing':bad.append(f'from sing: {last_text(seen[0])!r}')
        await sg.click('#ckX');await sg.wait_for_timeout(300)
        if not await sg.is_visible('#home'):bad.append('✕ from card did not go home')
    if sg.errs:bad.append('sing errors: '+'; '.join(sg.errs))
    # from the Showtime card
    from karaoke_test import INIT as KINIT, finish
    kp=await coachpage(b,init=KINIT);seen=await api(kp,[say_sse('What a show! Want to try the high notes?',['Yes!'])])
    await kp.click('[data-go=kara]');await kp.wait_for_timeout(800);await kp.click('[data-w=kara0]')
    if not await finish(kp):bad.append('karaoke never finished')
    try:await kp.wait_for_selector('#winRow [data-w=coach]',timeout=8000)
    except Exception:bad.append('no coach button on the Showtime card')
    else:
        await kp.add_script_tag(content="window.__tip=lastTake().card.tip[1]");tip=await kp.evaluate('window.__tip')
        await kp.click('#winRow [data-w=coach]');await kp.wait_for_timeout(900)
        if await kp.evaluate('window.__coach.from')!='kara':bad.append('from kara')
        if not seen or tip not in sys_text(seen[0]) or 'Showtime' not in last_text(seen[0]):bad.append(f'kara context/opening {seen and last_text(seen[0])!r}')
    if kp.errs:bad.append('kara errors: '+'; '.join(kp.errs))
    # the shelf card (My recordings) gets it too
    await kp.click('#ckX');await kp.wait_for_timeout(300);await kp.click('[data-go=sing]');await kp.wait_for_timeout(600)
    await kp.click('#shelfB');await kp.wait_for_timeout(600)
    await kp.click('#winRow [data-w^=tk] >> nth=0');await kp.wait_for_timeout(500)
    if not await kp.locator('#winRow [data-w=coach]').count():bad.append('no coach button on the shelf card')
    return bad
async def fallback(b):
    bad=[];pg=await coachpage(b,noSR=True);seen=await api(pg,[say_sse('Hi Piper! What shall we do?',['Show me!']),say_sse('Sure thing!')])
    await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    if await pg.is_visible('#ckMic'):bad.append('mic shown with no recognition')
    if not await pg.is_visible('#ckType'):bad.append('Type hidden with no recognition')
    if not await pg.locator('#ckReplies .ckr').count():bad.append('replies hidden in fallback')
    await pg.click('#ckType');await pg.fill('#ckIn','how do I sing high');await pg.click('#ckSend');await pg.wait_for_timeout(600)
    if len(seen)<2 or last_text(seen[1])!='how do I sing high':bad.append(f'typed turn {[last_text(x) for x in seen]}')
    if await pg.input_value('#ckIn'):bad.append('text box not cleared')
    await pg.wait_for_timeout(400)
    if await pg.is_visible('#ckType'):bad.append('Type button still shown with the box open')
    await pg.fill('#ckIn','I am 8');await pg.click('#ckSend');await pg.wait_for_timeout(300)
    if re.search(r'\d',await pg.inner_text('#coach')):bad.append('digit shown in her typed words')
    if len(seen)<3 or last_text(seen[2])!='I am 8':bad.append(f'real words not sent {[last_text(x) for x in seen]}')
    await kid_checks(pg,bad,'fallback')
    await pg.screenshot(path='/tmp/coach/coach-type.png')
    # recognition fails: same fallback
    p2=await coachpage(b);s2=await api(p2,[say_sse('Hi Piper! What shall we do?',['Show me!'])])
    await p2.evaluate('window.__srFail=1');await p2.click('#coachBtn');await p2.wait_for_timeout(800)
    await hold(p2,'#ckMic',300);await p2.wait_for_timeout(400)
    if await p2.is_visible('#ckMic') or not await p2.is_visible('#ckType'):bad.append('no fallback after a recognition error')
    if len(s2)!=1:bad.append('recognition error sent a request')
    for q in (pg,p2):
        if q.errs:bad.append('errors: '+'; '.join(q.errs))
    return bad
async def interrupt(b):
    bad=[];pg=await coachpage(b)
    seen=await api(pg,[say_sse('Hi Piper! What shall we do?',['Tell me more']),say_sse('OLDREPLY this should never show. OLDREPLY again.'),say_sse('Good question! Flat means a bit low.')],delay={1:1.5})
    await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(300)
    c0=await pg.evaluate('window.__cancels')
    bb=await (await pg.query_selector('#ckMic')).bounding_box()
    await pg.mouse.move(bb['x']+20,bb['y']+20);await pg.mouse.down();await pg.wait_for_timeout(100)
    if await pg.evaluate('window.__cancels')<=c0:bad.append('speechSynthesis.cancel not called on mic press')
    await pg.wait_for_timeout(300);await pg.mouse.up();await pg.wait_for_timeout(2500)
    caps=' '.join(await pg.evaluate('window.__caps'));u=' '.join(await utts(pg))
    if 'OLDREPLY' in caps or 'OLDREPLY' in u:bad.append('old reply captioned or spoken')
    if len(seen)!=3 or 'why do I go flat' not in last_text(seen[2]):bad.append(f'requests {[last_text(x) for x in seen]}')
    if 'Flat means a bit low' not in await pg.inner_text('#ckCap'):bad.append('new reply not captioned')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
async def quit_(b):
    bad=[];pg=await coachpage(b)
    seen=await api(pg,[say_sse('Hi Piper! What shall we do?',['Tell me more']),say_sse('Slow reply.'),say_sse('Hi again Piper! What shall we do?',['Tell me more']),
                       say_sse('One. Two is next. Three comes after. Four is here. Five is last.')],delay={1:1.5})
    await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(400)
    await pg.click('#ckX');await pg.wait_for_timeout(1800)
    if not await pg.is_visible('#home') or await pg.is_visible('#coach'):bad.append('✕ mid-stream did not go home')
    if not pg.failed:bad.append('fetch not aborted')
    ck=await pg.evaluate("({state:window.__coach.state,busy:window.__coach.busy})")
    if ck!={'state':'idle','busy':False}:bad.append(f'state {ck}')
    if 'Slow reply' in ' '.join(await utts(pg)):bad.append('reply spoken after quitting')
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if len(ch)!=1 or not any(l['who']=='her' and l['t']=='Tell me more' for l in ch[0]['lines']):bad.append(f'partial chat not saved {ch}')
    # quitting while it talks: the rest of the sentences are never spoken
    await pg.evaluate('window.__ttsMs=400');await pg.click('#coachBtn');await pg.wait_for_timeout(700)
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(600)
    await pg.click('#ckX');n=len(await utts(pg))
    left=await pg.evaluate('window.__mute()-performance.now()')
    if left>50:bad.append(f'detector still muted {left:.0f} ms after quitting')
    await pg.wait_for_timeout(2000)
    u=await utts(pg)
    if len(u)!=n or 'Five is last.' in u:bad.append(f'utterances after quitting {u[n:]}')
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if len(ch)!=2 or ch[0]['id']<=ch[1]['id']:bad.append(f'second partial chat not saved first ({len(ch)})')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad

# ---------- Task 4: limits, the grown-up pause, transcripts ----------
TODAY="new Date().toLocaleDateString('en-CA')"
async def cfgpage(b,cfg,extra=''):
    pg=await coachpage(b)
    await pg.evaluate("([c,e])=>{localStorage.setItem('pc.coach',JSON.stringify({on:true,name:'Piper',mins:15,turns:20,model:'claude-opus-5-5',...c}));if(e)eval(e)}",[cfg,extra])
    await pg.reload();await pg.wait_for_timeout(300);return pg
def norm(t):return (t or '').replace('’',"'")
async def ended(pg,bad,where,line):
    cap=norm(await pg.inner_text('#ckCap'))
    if line not in cap:bad.append(f'{where}: caption {cap!r}')
    if await pg.is_visible('#ckMic') or await pg.is_visible('#ckType'):bad.append(f'{where}: mic/Type still shown')
    if await pg.locator('#ckReplies .ckr').count():bad.append(f'{where}: replies still shown')
    vb=await pg.locator('#coach button:visible').all_inner_texts()
    if len(vb)!=1 or 'Take a bow' not in vb[0]:bad.append(f'{where}: buttons {vb}')
    await kid_checks(pg,bad,where)
async def limits(b):
    bad=[];os.makedirs('/tmp/coach',exist_ok=True)
    pg=await cfgpage(b,{'mins':5},"localStorage.setItem('pc.coachDay',JSON.stringify({d:"+TODAY+",s:299}))")
    seen=await api(pg,[say_sse('Hi Piper! What shall we do?',['Tell me more'])])
    await pg.click('#coachBtn');await pg.wait_for_timeout(2500)
    await ended(pg,bad,'limit',"That's our time for today! See you tomorrow, superstar!")
    u=await utts(pg)
    if not u or norm(u[-1])!="That's our time for today! See you tomorrow, superstar!" or 'What shall we do?' not in u:bad.append(f'limit: utterances {u}')
    d=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachDay'))")
    if d['s']<300:bad.append(f'limit: seconds {d}')
    if 'sleep' not in (await pg.get_attribute('#ckOwl','class') or ''):bad.append('limit: owl not asleep')
    await pg.screenshot(path='/tmp/coach/coach-limit.png')
    await pg.click('#coach button:visible');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#home'):bad.append('limit: bow did not go home')
    if not await pg.is_visible('#coachBtn') or 'sleep' not in (await pg.get_attribute('#coachBtn','class') or ''):bad.append('limit: home button not sleeping')
    if re.search(r'\d',await pg.inner_text('#coachBtn')):bad.append('digits on the sleeping button')
    n=len(seen);await pg.click('#coachBtn');await pg.wait_for_timeout(600)
    if not await pg.is_visible('#coach'):bad.append('sleeping button did not open the coach screen')
    else:
        await ended(pg,bad,'limit again','Your coach is resting. See you tomorrow!')
        if len(seen)!=n:bad.append('sleeping coach sent a request')
        s0=(await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachDay'))"))['s'];await pg.wait_for_timeout(1000)
        if (await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachDay'))"))['s']!=s0:bad.append('time counted while asleep')
        await pg.click('#coach button:visible');await pg.wait_for_timeout(300)
    # the next day it wakes up
    await pg.evaluate("localStorage.setItem('pc.coachDay',JSON.stringify({d:new Date(Date.now()-864e5).toLocaleDateString('en-CA'),s:999}))");await pg.reload();await pg.wait_for_timeout(300)
    if not await pg.is_visible('#coachBtn') or 'sleep' in (await pg.get_attribute('#coachBtn','class') or ''):bad.append('next day: not ready')
    n=len(seen);await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    if len(seen)!=n+1 or not await pg.is_visible('#ckMic'):bad.append('next day: coach did not start')
    await pg.click('#ckX');await pg.wait_for_timeout(300)
    # turn cap: the last turn carries a hidden wrap-up instruction, then See you next time!
    tp=await cfgpage(b,{'turns':2})
    seen=await api(tp,[say_sse('Hi Piper! What shall we do?',['Tell me more']),say_sse('Sure! Want more?',['Yes please']),say_sse('What a lovely chat. Bye for now!')])
    await tp.click('#coachBtn');await tp.wait_for_timeout(800)
    await tp.click('#ckReplies .ckr >> nth=0');await tp.wait_for_timeout(800)
    if not await tp.is_visible('#ckMic'):bad.append('turns: mic hidden after one send')
    if '(' in last_text(seen[1]):bad.append('turns: wrap-up sent too early')
    await tp.click('#ckReplies .ckr >> nth=0');await tp.wait_for_timeout(1500)
    if len(seen)!=3:bad.append(f'turns: {len(seen)} requests')
    else:
        lt=last_text(seen[2])
        if not lt.startswith('Yes please') or '(' not in lt or 'wrap' not in lt.lower():bad.append(f'turns: last text {lt!r}')
    await ended(tp,bad,'turns','See you next time!')
    if 'sleep' in (await tp.get_attribute('#ckOwl','class') or ''):bad.append('turns: owl asleep')
    if 'wrap' in (await tp.inner_text('#coach')).lower():bad.append('turns: instruction shown')
    ch=await tp.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    her=[l['t'] for l in (ch[0]['lines'] if ch else []) if l['who']=='her']
    if her!=['Tell me more','Yes please']:bad.append(f'turns: her saved lines {her}')
    await tp.click('#coach button:visible');await tp.wait_for_timeout(300)
    if not await tp.is_visible('#coachBtn') or 'sleep' in (await tp.get_attribute('#coachBtn','class') or ''):bad.append('turns: a fresh chat is not ready')
    # an API error: the resting owl with the kind line
    ep=await coachpage(b)
    await ep.route('https://api.anthropic.com/**',lambda r:r.fulfill(status=401,content_type='application/json',body='{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'))
    await ep.click('#coachBtn');await ep.wait_for_timeout(800)
    await ended(ep,bad,'error','Your coach is resting. Ask a grown-up to check Backstage.')
    for q in (pg,tp,ep):
        if q.errs:bad.append('errors: '+'; '.join(q.errs))
    return bad
FLAGLINE="Let's go find a grown-up to talk to."
async def flag_(b):
    bad=[];pg=await coachpage(b)
    seen=await api(pg,[say_sse('Hi Piper! What shall we do?',['I feel sad today']),
                       sse([('text',"I'm sorry you feel sad. Please tell a grown-up you trust."),('tool','toolu_f','flag',{'why':'worry'})],'tool_use')])
    await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(1500)
    await ended(pg,bad,'flag',FLAGLINE)
    u=[norm(x) for x in await utts(pg)]
    if "I'm sorry you feel sad." not in u or u[-1]!=FLAGLINE:bad.append(f'flag: utterances {u}')
    h=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachHold')||'null')")
    if not h or h.get('why')!='worry' or not h.get('t'):bad.append(f'flag: hold {h}')
    await pg.screenshot(path='/tmp/coach/coach-flag.png')
    await pg.click('#coach button:visible');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#coachBtn') or 'sleep' not in (await pg.get_attribute('#coachBtn','class') or ''):bad.append('flag: home button not sleeping')
    n=len(seen);await pg.click('#coachBtn');await pg.wait_for_timeout(600)
    await ended(pg,bad,'flag again',FLAGLINE)
    if len(seen)!=n:bad.append('flag: paused coach sent a request')
    await pg.click('#coach button:visible');await pg.wait_for_timeout(300)
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if not ch or not any(l['who']=='her' and l.get('flag')=='worry' and l['t']=='I feel sad today' for l in ch[0]['lines']):bad.append(f'flag: line not marked {ch}')
    await grown(pg)
    if not await pg.is_visible('#ckHoldBox') or 'I feel sad today' not in await pg.inner_text('#ckHoldBox'):bad.append('flag: hold box not shown')
    else:
        y=(await pg.locator('#ckHoldBox').bounding_box())['y']
        if y>400:bad.append(f'flag: hold box not at the top ({y})')
    first=pg.locator('#ckChats .ckchat').first
    if not await first.count() or 'flag' not in (await first.get_attribute('class') or '') or 'I feel sad today' not in await first.inner_text():bad.append('flag: flagged chat not first')
    if not await pg.is_visible('#ckResume'):bad.append('flag: no Resume button')
    else:
        await pg.click('#ckResume');await pg.wait_for_timeout(200)
        if await pg.evaluate("localStorage.getItem('pc.coachHold')"):bad.append('flag: hold not cleared')
        if await pg.is_visible('#ckResume') or await pg.is_visible('#ckHoldBox'):bad.append('flag: Resume still shown')
    await pg.click('#gBack');await pg.wait_for_timeout(300)
    if not await pg.is_visible('#coachBtn') or 'sleep' in (await pg.get_attribute('#coachBtn','class') or ''):bad.append('flag: not ready after Resume')
    # a throat flag pauses it the same way
    tp=await coachpage(b)
    await api(tp,[say_sse('Hi Piper!',['My throat hurts']),sse([('text','Please stop singing and rest your voice.'),('tool','toolu_t','flag',{'why':'throat'})],'tool_use')])
    await tp.click('#coachBtn');await tp.wait_for_timeout(800);await tp.click('#ckReplies .ckr >> nth=0');await tp.wait_for_timeout(1500)
    h=await tp.evaluate("JSON.parse(localStorage.getItem('pc.coachHold')||'null')")
    if not h or h.get('why')!='throat':bad.append(f'throat: hold {h}')
    await ended(tp,bad,'throat',FLAGLINE)
    for q in (pg,tp):
        if q.errs:bad.append('errors: '+'; '.join(q.errs))
    return bad
async def chats(b):
    bad=[];pg=await coachpage(b)
    A=say_sse('Hi Piper! What shall we do?',['Tell me more','Sing with me']);B=say_sse('Lovely! Want to try a song?')
    await api(pg,[A,B,A,B,A,A,B])
    for i in range(2):
        await pg.click('#coachBtn');await pg.wait_for_timeout(800)
        await pg.click(f'#ckReplies .ckr >> nth={i}');await pg.wait_for_timeout(700);await pg.click('#ckX');await pg.wait_for_timeout(300)
    # opened and closed without a word from her: not saved
    await pg.click('#coachBtn');await pg.wait_for_timeout(800);await pg.click('#ckX');await pg.wait_for_timeout(300)
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if len(ch)!=2:bad.append(f'{len(ch)} chats saved, want 2')
    else:
        if ch[0]['id']<=ch[1]['id']:bad.append('not newest first')
        if ch[0]['from']!='home':bad.append(f"from {ch[0]['from']}")
        her=[l['t'] for l in ch[0]['lines'] if l['who']=='her'];co=' '.join(l['t'] for l in ch[0]['lines'] if l['who']=='coach')
        if her!=['Sing with me'] or 'Hi Piper! What shall we do?' not in co or 'Lovely!' not in co:bad.append(f'lines {ch[0]["lines"]}')
        if any(l['t'].startswith('(') for l in ch[0]['lines']):bad.append('hidden opening saved')
    # only the last 30 stay
    await pg.evaluate("localStorage.setItem('pc.chats',JSON.stringify(Array.from({length:30},(_,i)=>({id:Date.now()-864e5*(i+1),from:i%3?'home':'sing',lines:[{who:'her',t:'old chat '+i},{who:'coach',t:'Hello!'}]}))))")
    await pg.click('#coachBtn');await pg.wait_for_timeout(800);await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(700);await pg.click('#ckX');await pg.wait_for_timeout(300)
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if len(ch)!=30 or ch[0]['lines'][0]['t']=='old chat 0' or ch[-1]['lines'][0]['t']!='old chat 28':bad.append(f'cap: {len(ch)} chats')
    # Backstage: the list and the last error
    await pg.evaluate("localStorage.setItem('pc.coachErr',JSON.stringify({t:Date.now(),status:401,msg:'invalid x-api-key'}))")
    await grown(pg)
    n=await pg.locator('#ckChats .ckchat').count()
    if n!=30:bad.append(f'{n} chats listed')
    t=await pg.text_content('#ckChats')  # closed <details> keep their lines out of innerText
    if 'Spotlight' not in t or 'old chat 5' not in t:bad.append('chat list lacks where or lines')
    e=await pg.inner_text('#ckErr') if await pg.locator('#ckErr').count() else ''
    if '401' not in e or 'invalid x-api-key' not in e:bad.append(f'error not shown {e!r}')
    await pg.context.grant_permissions(['clipboard-read','clipboard-write']);await pg.click('#copy');await pg.wait_for_timeout(400)
    rep=await pg.evaluate('navigator.clipboard.readText()')
    ln=[l for l in rep.split('\n') if l.startswith('Vocal Coach:')]
    if not ln or not re.match(r'Vocal Coach: \d+ chats this week, \d+ flagged',ln[0]):bad.append(f'report line {ln}')
    elif not ln[0].startswith('Vocal Coach: 7 chats this week, 0 flagged'):bad.append(f'report counts {ln[0]}')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
# ---------- final review fixes ----------
SLOW="""(()=>{const of=window.fetch;window.__slow=null;
 // window.__slow=[head,tail]: the next API call streams head now and tail only when window.__go() runs (tail null: the stream just ends)
 window.fetch=function(u,o){const s=window.__slow;if(!s||!String(u).includes('api.anthropic.com'))return of.apply(this,arguments);window.__slow=null;window.__slowN=(window.__slowN||0)+1;
  const enc=new TextEncoder();const body=new ReadableStream({start(c){c.enqueue(enc.encode(s[0]));
   window.__go=()=>{try{if(s[1])c.enqueue(enc.encode(s[1]));c.close()}catch(e){}};
   o&&o.signal&&o.signal.addEventListener('abort',()=>{try{c.error(new DOMException('aborted','AbortError'))}catch(e){}})}});
  return Promise.resolve(new Response(body,{status:200,headers:{'content-type':'text/event-stream'}}))}})();"""
def split_at_stop(x):
    k=x.index('event: message_delta');return [x[:k],x[k:]]
async def flag_early(b):
    """A flag is saved the moment its tool_use block is complete, even if the turn never finishes."""
    bad=[]
    FL=sse([('text',"I'm sorry you feel sad. Please tell a grown-up you trust."),('tool','toolu_f','flag',{'why':'worry'})],'tool_use')
    # 1) ✕ before message_stop: she left, the hold is saved and her line marked in the saved chat
    pg=await coachpage(b,init=INIT+SLOW)
    await api(pg,[say_sse('Hi Piper! What shall we do?',['I feel sad today'])])
    await pg.click('#coachBtn');await pg.wait_for_timeout(800)
    await pg.evaluate("s=>window.__slow=s",split_at_stop(FL))
    await pg.click('#ckReplies .ckr >> nth=0');await pg.wait_for_timeout(500)
    if await pg.evaluate("window.__slowN")!=1:bad.append('x: slow stream not used')
    await pg.click('#ckX');await pg.wait_for_timeout(300)
    h=await pg.evaluate("JSON.parse(localStorage.getItem('pc.coachHold')||'null')")
    if not h or h.get('why')!='worry':bad.append(f'x: hold {h}')
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    if not ch or not any(l['who']=='her' and l.get('flag')=='worry' and l['t']=='I feel sad today' for l in ch[0]['lines']):bad.append(f'x: line not marked {ch}')
    if not await pg.is_visible('#coachBtn') or 'sleep' not in (await pg.get_attribute('#coachBtn','class') or ''):bad.append('x: home button not sleeping')
    # 2) the mic pressed before message_stop: she is still there, so the chat ends with the grown-up card
    for how in ('mic','cut'):
        q=await coachpage(b,init=INIT+SLOW)
        await api(q,[say_sse('Hi Piper! What shall we do?',['I feel sad today'])])
        await q.click('#coachBtn');await q.wait_for_timeout(800)
        await q.evaluate("s=>window.__slow=s",split_at_stop(FL) if how=='mic' else [split_at_stop(FL)[0],None])
        await q.click('#ckReplies .ckr >> nth=0');await q.wait_for_timeout(500)
        if how=='mic':await hold(q,'#ckMic',300)
        else:await q.evaluate('window.__go()')  # the stream ends with no message_stop: the turn fails
        await q.wait_for_timeout(1500)
        h=await q.evaluate("JSON.parse(localStorage.getItem('pc.coachHold')||'null')")
        if not h or h.get('why')!='worry':bad.append(f'{how}: hold {h}')
        await ended(q,bad,how,FLAGLINE)
        await q.click('#coach button:visible');await q.wait_for_timeout(300)
        ch=await q.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
        if not ch or not any(l['who']=='her' and l.get('flag')=='worry' and l['t']=='I feel sad today' for l in ch[0]['lines']):bad.append(f'{how}: line not marked {ch}')
        if q.errs:bad.append('errors: '+'; '.join(q.errs))
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
async def fallback_block(b):
    """A mid-output fallback: thinking and tool_use before the last fallback block are dropped from the echoed turn (and the tool is not run)."""
    bad=[];pg=await seeded(b);seen=[]
    FB={'type':'fallback','from':{'model':'claude-opus-5-5'},'to':{'model':'claude-opus-4-8'}}
    replies=[sse([('raw',{'type':'thinking','thinking':'hmm','signature':'sig1'}),('text','Great singing! '),('tool','toolu_x','play_notes',{'notes':['D4']}),
                  ('raw',FB),('raw',{'type':'thinking','thinking':'ok','signature':'sig2'}),('text','Want to try?'),('tool','toolu_s','show_replies',{'replies':['Yes!']})],'tool_use'),
             sse([('text','Lovely! Shall we sing?')])]
    async def h(route):
        seen.append(json.loads(route.request.post_data or '{}'))
        await route.fulfill(status=200,content_type='text/event-stream',body=replies[min(len(seen),len(replies))-1])
    await pg.route('https://api.anthropic.com/**',h)
    await pg.evaluate("window.__played=[]")
    await pg.evaluate("window.coachTurn('hi')")
    if await pg.evaluate("window.__played.length"):bad.append('play_notes before the fallback was run')
    if await pg.evaluate("window.__coach.replies")!=['Yes!']:bad.append('replies after the fallback not shown')
    await pg.evaluate("window.coachTurn('yes')")
    if len(seen)!=2:bad.append(f'{len(seen)} requests')
    else:
        a=seen[1]['messages'][1]['content'];ty=[x['type'] for x in a]
        if ty!=['text','fallback','thinking','text','tool_use']:bad.append(f'echoed blocks {ty}')
        elif a[1]!=FB or a[2].get('signature')!='sig2' or a[4].get('id')!='toolu_s':bad.append(f'echoed content {a}')
        u=seen[1]['messages'][2]['content']
        if [x.get('tool_use_id') for x in u if x.get('type')=='tool_result']!=['toolu_s']:bad.append(f'tool results {u}')
    # strict schemas lost their limits, so the code clamps: notes to eight, detune to a quarter tone, beats to half a beat, replies to three
    await pg.unroute('https://api.anthropic.com/**');seen.clear()
    replies[:]=[sse([('tool','toolu_p','play_notes',{'notes':['A4']*10,'detune_cents':-300,'beats':.1})],'tool_use'),
                sse([('tool','toolu_q','show_replies',{'replies':['One','Two','Three','Four','Five']})],'tool_use')]
    await pg.route('https://api.anthropic.com/**',h)
    await pg.evaluate("window.__played=[]");t0=await pg.evaluate("performance.now()")
    await pg.evaluate("window.coachTurn('play')");dt=await pg.evaluate("performance.now()")-t0
    pl=await pg.evaluate("window.__played")
    if len(pl)!=8 or any(abs(f-440*2**(-.5/12))>.5 for f in pl):bad.append(f'clamped notes {pl}')
    if dt>4000:bad.append(f'beats not clamped ({dt:.0f} ms)')
    if await pg.evaluate("window.__coach.replies")!=['One','Two','Three']:bad.append('replies not clamped to three')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
AUDIO="""(()=>{window.__unlock=[];const P=(window.AudioContext||window.webkitAudioContext).prototype;
 const cb=P.createBuffer;P.createBuffer=function(ch,n,sr){if(n===1)window.__unlock.push('buf');return cb.apply(this,arguments)};
 const rs=P.resume;P.resume=function(){window.__unlock.push('resume');return rs.apply(this,arguments)}})();"""
async def unlock(b):
    """iOS: the coach's taps resume the audio engine and play a one-sample silent buffer, so play_notes is heard later."""
    bad=[];pg=await coachpage(b,init=INIT+AUDIO)
    await api(pg,[say_sse('Hi Piper! What shall we do?',['Tell me more']),say_sse('Lovely!',['Again'])])
    for what,act in (('open',lambda:pg.click('#coachBtn')),('reply',lambda:pg.click('#ckReplies .ckr >> nth=0')),('mic',lambda:hold(pg,'#ckMic',200))):
        await pg.evaluate("window.__unlock=[]");await act();await pg.wait_for_timeout(800)
        u=await pg.evaluate("window.__unlock")
        if 'buf' not in u or 'resume' not in u:bad.append(f'{what}: {u}')
    # the sleeping owl opens from a tap too
    await pg.click('#ckX');await pg.evaluate("localStorage.setItem('pc.coachHold',JSON.stringify({why:'worry',t:1}))");await pg.reload();await pg.wait_for_timeout(300)
    await pg.evaluate("window.__unlock=[]");await pg.click('#coachBtn');await pg.wait_for_timeout(300)
    u=await pg.evaluate("window.__unlock")
    if 'buf' not in u or 'resume' not in u:bad.append(f'sleep open: {u}')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad

TAKEJS="""async()=>{const mk=(id,aud)=>{const t={id,kind:'sing',name:'My song',e:'🐦',stars:2,card:{stars:2,good:[['🎯','x']],tip:['🕯️','steady']},dur:8,
    pts:[{t:0,m:62},{t:1,m:62},{t:2,m:64}]};
  if(aud){const n=8000*8,b=new ArrayBuffer(44+n*2),v=new DataView(b),w=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
    w(0,'RIFF');v.setUint32(4,36+n*2,true);w(8,'WAVEfmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,8000,true);v.setUint32(28,16000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);w(36,'data');v.setUint32(40,n*2,true);
    for(let i=0;i<n;i++)v.setInt16(44+i*2,Math.sin(i/8000*2*Math.PI*294)*9000,true);t.audio=b;t.mime='audio/wav'}return t};
  await window.__tkPut(mk(1700000000000,true));await window.__tkPut(mk(1700000100000,false))}"""
async def takes(b):
    """take ids in the context; play_my_take clamps, plays her own audio, and reports unknown ids and silent takes."""
    bad=[];pg=await seeded(b);await pg.evaluate(TAKEJS)
    ctx=await pg.evaluate("window.coachContext('home',null)")
    for w in ('id 1700000000000','id 1700000100000'):
        if w not in ctx:bad.append(f'context lacks {w}')
    if not re.search(r'id 1700000000000[^;]*8\.0 ?s',ctx) and 'id 1700000000000' in ctx:bad.append('context lacks the take length')
    seen=[]
    replies=[sse([('text','Listen to this part.'),('tool','toolu_a','play_my_take',{'take':'1700000000000','start_s':1,'length_s':30})],'tool_use'),
             sse([('text','Now another.'),('tool','toolu_b','play_my_take',{'take':'42','start_s':0,'length_s':2})],'tool_use'),
             sse([('text','Another one.'),('tool','toolu_c','play_my_take',{'take':'1700000100000','start_s':0,'length_s':2})],'tool_use'),
             sse([('text','Lovely, want to try?')])]
    async def h(route):
        seen.append(json.loads(route.request.post_data or '{}'))
        await route.fulfill(status=200,content_type='text/event-stream',body=replies[min(len(seen),len(replies))-1])
    await pg.route('https://api.anthropic.com/**',h)
    await pg.evaluate("window.coachTurn('hi')")
    if len(seen)!=4:bad.append(f'{len(seen)} requests, want 4');return bad
    if not any(t['name']=='play_my_take' for t in seen[0]['tools']):bad.append('no play_my_take tool')
    bad+=schema_bad(seen[0]['tools'],'takes')
    if 'id 1700000000000' not in ' '.join(x.get('text','') for x in seen[0]['system']):bad.append('system lacks id')
    def res(i):
        c=seen[i]['messages'][-1]['content'];return next(x for x in c if x.get('type')=='tool_result')
    r1=res(1)
    if r1.get('is_error') or r1['tool_use_id']!='toolu_a':bad.append(f'play result {r1}')
    pl=await pg.evaluate("window.__ckPlay")
    if not pl or str(pl.get('take'))!='1700000000000' or abs(pl['start']-1)>.01 or abs(pl['len']-6)>.01:bad.append(f'played {pl}')
    r2=res(2)
    if not r2.get('is_error') or 'not found' not in str(r2['content']):bad.append(f'unknown id {r2}')
    r3=res(3)
    if not r3.get('is_error') or 'no sound' not in str(r3['content']):bad.append(f'no audio {r3}')
    cap=await pg.evaluate("window.__coach.caption")
    if re.search(r'\d',cap):bad.append('digits in caption')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
# ---------- Step 2, Task 2: open_activity, the confirm, Back to coach ----------
def act_sse(tid,kind,song='',text='Shall we go?'):
    return sse([('text',text),('tool',tid,'open_activity',{'kind':kind,'song':song})],'tool_use')
def first_block(body):return body['messages'][-1]['content'][0]
async def wait_for(pg,js,secs=10):
    for _ in range(int(secs*10)):
        if await pg.evaluate(js):return True
        await pg.wait_for_timeout(100)
    return False
async def go_yes(pg,bad,where,label,kind,title):
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append(f'{where}: no confirm');return False
    t=await pg.inner_text('#ckGoT')
    if label not in t:bad.append(f'{where}: confirm text {t!r}')
    if await pg.is_visible('#ckMic') or await pg.locator('#ckReplies .ckr').count():bad.append(f'{where}: mic or replies shown with the confirm')
    await kid_checks(pg,bad,where)
    await pg.click('#ckGoYes');await pg.wait_for_timeout(900)
    if not await pg.is_visible('#stage') or await pg.is_visible('#coach'):bad.append(f'{where}: stage not shown');return False
    if await pg.inner_text('#title')!=title:bad.append(f"{where}: title {await pg.inner_text('#title')!r}")
    k=await pg.evaluate("window.__cka&&window.__cka.kind")
    if k!=kind:bad.append(f'{where}: __cka.kind {k}')
    return True
async def back_to(pg,bad,where,seen,n,words):
    await pg.click('#back');await pg.wait_for_timeout(900)
    if not await pg.is_visible('#coach'):bad.append(f'{where}: #back did not return to the coach');return
    if await pg.evaluate("window.__cka"):bad.append(f'{where}: __cka not cleared')
    if len(seen)!=n+1:bad.append(f'{where}: {len(seen)-n} requests on return');return
    lt=last_text(seen[n])
    for w in words:
        if w not in lt:bad.append(f'{where}: return text lacks {w!r}: {lt!r}')
async def go_(b):
    bad=[];pg=await coachpage(b)
    seen=await api(pg,[act_sse('toolu_g1','rehearsal','twinkle twinkle!','Want to sing Twinkle?'),
                       act_sse('toolu_g2','rehearsal','Baby Shark','How about this one?'),
                       say_sse("That one isn't here. How about Twinkle?",['Okay!']),
                       act_sse('toolu_g3','rehearsal','Twinkle'),
                       act_sse('toolu_g4','catch_star',''),act_sse('toolu_g5','warmup',''),act_sse('toolu_g6','showtime','ode to joy!'),
                       say_sse('Welcome back! Want to talk about it?')])
    await pg.click('#coachBtn');await pg.wait_for_timeout(900)
    if not await pg.is_visible('#ckGo'):bad.append('confirm not shown');return bad
    t=await pg.inner_text('#ckGoT')
    if 'Rehearsal' not in t or 'Twinkle' not in t:bad.append(f'confirm text {t!r}')
    if await pg.is_visible('#ckMic'):bad.append('mic shown with the confirm')
    for sel in ('#ckGoYes','#ckGoNo'):
        if not await pg.is_visible(sel):bad.append(f'{sel} hidden')
    await kid_checks(pg,bad,'confirm')
    os.makedirs('/tmp/coach',exist_ok=True);await pg.screenshot(path='/tmp/coach/coach-go.png')
    ck=await pg.evaluate("window.__coach.go")
    if not ck or ck.get('kind')!='rehearsal':bad.append(f'CK.go {ck}')
    # Not now: the parked tool_result goes first, then her choice as a stage direction
    await pg.click('#ckGoNo');await pg.wait_for_timeout(900)
    if len(seen)<3:bad.append(f'{len(seen)} requests after Not now');return bad
    fb=first_block(seen[1])
    if fb.get('type')!='tool_result' or fb.get('tool_use_id')!='toolu_g1' or fb.get('is_error'):bad.append(f'Not now: first block {fb}')
    elif 'Asked her' not in str(fb.get('content')):bad.append(f'Not now: result text {fb}')
    if last_text(seen[1])!='(She tapped Not now.)':bad.append(f'Not now text {last_text(seen[1])!r}')
    # an unknown song: an error result listing her songs, no confirm
    fb=first_block(seen[2])
    if fb.get('type')!='tool_result' or fb.get('tool_use_id')!='toolu_g2' or not fb.get('is_error') or 'Twinkle' not in str(fb.get('content')):bad.append(f'Baby Shark result {fb}')
    if await pg.is_visible('#ckGo'):bad.append('confirm shown for an unknown song')
    if await pg.evaluate("window.__coach.go"):bad.append('CK.go set for an unknown song')
    if not await pg.locator('#ckReplies .ckr').count():bad.append('replies hidden after Not now')
    await pg.click('#ckReplies .ckr >> nth=0')
    if await go_yes(pg,bad,'rehearsal','Rehearsal','rehearsal',"Rehearsal"):
        if (await pg.evaluate("window.__song.g&&window.__song.g.n"))!='Twinkle':bad.append(f"song {await pg.evaluate('window.__song.g&&window.__song.g.n')}")
        if (await pg.evaluate("window.__cka.label")).find('Twinkle')<0:bad.append('label lacks Twinkle')
        await pg.wait_for_timeout(1200)
        if len(seen)!=4:bad.append(f'{len(seen)-4} requests sent while away')
        await back_to(pg,bad,'rehearsal back',seen,4,['back','stopped early','Twinkle'])
    if await go_yes(pg,bad,'catch','Catch the Star','catch_star','Catch the Star'):
        await back_to(pg,bad,'catch back',seen,5,['back','Catch the Star'])
    if await go_yes(pg,bad,'warmup','Vocal Warm-up','warmup','Vocal Warm-up'):
        if await pg.evaluate("window.__warm.state")=='idle':bad.append('warm-up not started')
        await back_to(pg,bad,'warmup back',seen,6,['back','Warm-up','stopped early'])
    if await go_yes(pg,bad,'showtime','Showtime!','showtime','Showtime!'):
        await pg.wait_for_timeout(600)
        k=await pg.evaluate("window.__kara")
        if not k:bad.append('Showtime not playing')
        if (await pg.evaluate("window.__cka.label")).find('Ode to Joy')<0:bad.append('showtime label lacks Ode to Joy')
        await back_to(pg,bad,'showtime back',seen,7,['back','Showtime','stopped early'])
        if await pg.evaluate("window.__kara"):bad.append('Showtime still running after return')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
async def sing_to_card(pg,secs=60):
    """The songs_test singer echoes each phrase; wait for the end card (after any sticker pop-up)."""
    return await wait_for(pg,"!document.querySelector('#win').hidden&&document.querySelector('#stkPop').hidden&&!document.querySelector('.winbox').classList.contains('wide')&&/Encore/.test(document.querySelector('#winRow').innerText)",secs)
async def card_btns(pg):return await pg.locator('#winRow button').all_inner_texts()
async def back_(b):
    bad=[];os.makedirs('/tmp/coach',exist_ok=True)
    # (a) Rehearsal from the coach, sung to the end; Back to coach; (f) one chat across the trip
    pg=await coachpage(b)
    seen=await api(pg,[say_sse('Hi Piper! What shall we sing?',['Cuckoo!']),act_sse('toolu_b1','rehearsal','Cuckoo','Cuckoo it is!'),
                       say_sse('Welcome back, superstar! Want to try another?',['Yes!'])])
    await pg.click('#coachBtn');await pg.wait_for_timeout(900)
    await pg.click('#ckReplies .ckr >> nth=0')
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append('a: no confirm');return bad
    cid=await pg.evaluate("window.__coach.id");n0=len(seen);m0=seen[-1]['messages']
    await pg.click('#ckGoYes');await pg.wait_for_timeout(500)
    if not await sing_to_card(pg):bad.append('a: no end card');return bad
    bt=await card_btns(pg)
    if not bt or bt[0]!='🦉 Back to coach':bad.append(f'a: buttons {bt}')
    if 'Encore!' not in bt or 'Take a bow' not in bt:bad.append(f'a: Encore/Take a bow missing {bt}')
    if any('Talk to my coach' in x for x in bt):bad.append('a: Talk to my coach on a coach-started card')
    await pg.screenshot(path='/tmp/coach/coach-back-card.png')
    if len(seen)!=n0:bad.append('a: request sent while away')
    await pg.click('[data-w=ckback]');await pg.wait_for_timeout(1000)
    if not await pg.is_visible('#coach'):bad.append('a: Back to coach did not open the coach')
    if len(seen)!=n0+1:bad.append(f'a: {len(seen)-n0} requests on return')
    else:
        ms=seen[n0]['messages']
        if ms[:len(m0)]!=m0:bad.append('a: earlier messages not kept')
        if ms[len(m0)]['role']!='assistant' or not any(x.get('type')=='tool_use' and x.get('id')=='toolu_b1' for x in ms[len(m0)]['content']):bad.append('a: open_activity turn not kept')
        fb=first_block(seen[n0])
        if fb.get('type')!='tool_result' or fb.get('tool_use_id')!='toolu_b1':bad.append(f'a: first block {fb}')
        lt=last_text(seen[n0])
        for w in ('back','stars','Cuckoo','finished'):
            if w not in lt:bad.append(f'a: return text lacks {w!r}: {lt!r}')
    if await pg.evaluate("window.__coach.id")!=cid:bad.append('a: chat id changed')
    await pg.wait_for_timeout(600)
    ch=await pg.evaluate("JSON.parse(localStorage.getItem('pc.chats')||'[]')")
    mine=[c for c in ch if c['id']==cid]
    if len(ch)!=1 or len(mine)!=1:bad.append(f'f: {len(ch)} chats, {len(mine)} with the id')
    else:
        txt=' | '.join(l['t'] for l in mine[0]['lines'])
        for w in ('What shall we sing?','Cuckoo!','Welcome back'):
            if w not in txt:bad.append(f'f: transcript lacks {w!r}: {txt}')
        if 'is back' in txt:bad.append('f: hidden return turn in the transcript')
    await kid_checks(pg,bad,'a: coach after return')
    if pg.errs:bad.append('a errors: '+'; '.join(pg.errs))
    # (d) Rehearsal by hand: no Back to coach, #back goes Home; then (b) Catch the Star from the coach, (c) Take a bow
    # (the singer holds a one-note phrase, Catch the Star's star, instead of singing it for one beat)
    hold_init=INIT.replace("const i=Math.floor((performance.now()-t0)/600)","const i=phrase.length===1?0:Math.floor((performance.now()-t0)/600)")
    if hold_init==INIT:bad.append('b: singer patch did not apply')
    pg=await coachpage(b,init=hold_init)
    seen=await api(pg,[act_sse('toolu_c1','catch_star','','Let us catch a star!'),act_sse('toolu_c2','rehearsal','cuckoo','Now Cuckoo?'),say_sse('Hello again! What shall we do?')])
    await pg.click('[data-go=song]');await pg.wait_for_timeout(800);await pg.click('[data-w=song0]')
    if not await sing_to_card(pg):bad.append('d: no end card')
    else:
        bt=await card_btns(pg)
        if any('Back to coach' in x for x in bt):bad.append(f'd: buttons {bt}')
    await pg.click('#back');await pg.wait_for_timeout(500)
    if not await pg.is_visible('#home'):bad.append('d: #back did not go home')
    if seen:bad.append('d: a request was sent')
    await pg.click('#coachBtn')
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append('b: no confirm');return bad
    await pg.click('#ckGoYes')
    if not await wait_for(pg,"/caught/.test(document.querySelector('#msg').textContent)",25):bad.append('b: no star caught')
    await pg.click('#back');await pg.wait_for_timeout(900)
    if not await pg.is_visible('#coach'):bad.append('b: #back did not return to the coach')
    elif len(seen)!=2:bad.append(f'b: {len(seen)} requests')
    else:
        lt=last_text(seen[1])
        if 'caught' not in lt or 'back' not in lt:bad.append(f'b: return text {lt!r}')
        if 'one star' not in lt and '1 star' not in lt:bad.append(f'b: star count {lt!r}')
    # (c) Take a bow on a coach-started end card ends the away state; the next coach is a fresh chat
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append('c: no confirm');return bad
    old=await pg.evaluate("window.__coach.id")
    await pg.click('#ckGoYes')
    if not await sing_to_card(pg):bad.append('c: no end card')
    else:
        bt=await card_btns(pg)
        if not bt or bt[0]!='🦉 Back to coach':bad.append(f'c: buttons {bt}')
        await pg.click('#winRow [data-w=home]');await pg.wait_for_timeout(500)
        if not await pg.is_visible('#home'):bad.append('c: Take a bow did not go home')
        if await pg.evaluate("window.__cka") is not None:bad.append('c: __cka not null')
        n=len(seen);await pg.click('#coachBtn');await pg.wait_for_timeout(900)
        if len(seen)!=n+1 or len(seen[n]['messages'])!=1:bad.append('c: next coach is not a fresh chat')
        if await pg.evaluate("window.__coach.id")==old:bad.append('c: same chat id')
    if pg.errs:bad.append('bc errors: '+'; '.join(pg.errs))
    # (g) a finished run is kept: finish Rehearsal, tap Encore!, then #back: the coach hears the finished stars and the new start
    pg=await coachpage(b)
    seen=await api(pg,[act_sse('toolu_g1','rehearsal','Cuckoo','Cuckoo it is!'),say_sse('Welcome back!',['Yes!'])])
    await pg.click('#coachBtn')
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append('g: no confirm');return bad
    await pg.click('#ckGoYes');await pg.wait_for_timeout(500)
    if not await sing_to_card(pg):bad.append('g: no end card')
    else:
        await pg.click('#winRow [data-w=again]');await pg.wait_for_timeout(1500)
        await pg.click('#back');await pg.wait_for_timeout(900)
        if not await pg.is_visible('#coach'):bad.append('g: #back did not return to the coach')
        elif len(seen)!=2:bad.append(f'g: {len(seen)} requests')
        else:
            lt=last_text(seen[1])
            for w in ('finished','3 of 3 stars','started again','stopped early'):
                if w not in lt:bad.append(f'g: return text lacks {w!r}: {lt!r}')
    if pg.errs:bad.append('g errors: '+'; '.join(pg.errs))
    # (e) minutes used up while away: Back opens the sleeping owl, nothing is sent
    pg=await coachpage(b)
    seen=await api(pg,[act_sse('toolu_e1','catch_star','')])
    await pg.click('#coachBtn')
    if not await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):bad.append('e: no confirm');return bad
    await pg.click('#ckGoYes');await pg.wait_for_timeout(800)
    await pg.evaluate("localStorage.setItem('pc.coachDay',JSON.stringify({d:"+TODAY+",s:900}))")
    await pg.click('#back');await pg.wait_for_timeout(800)
    if not await pg.is_visible('#coach'):bad.append('e: coach screen not shown')
    elif 'sleep' not in (await pg.get_attribute('#ckOwl','class') or ''):bad.append('e: owl not asleep')
    if len(seen)!=1:bad.append(f'e: {len(seen)} requests')
    if await pg.evaluate("window.__cka"):bad.append('e: __cka not cleared')
    # switched off while away: Back goes Home
    await pg.click('#coach button:visible');await pg.wait_for_timeout(300)
    await pg.evaluate("localStorage.removeItem('pc.coachDay')")
    await pg.click('#coachBtn')
    if await wait_for(pg,"!document.querySelector('#ckGo').hidden",5):
        await pg.click('#ckGoYes');await pg.wait_for_timeout(800)
        await pg.evaluate("localStorage.setItem('pc.coach',JSON.stringify({on:false,name:'Piper',mins:15,turns:20,model:'claude-opus-5-5'}))")
        n=len(seen);await pg.click('#back');await pg.wait_for_timeout(600)
        if not await pg.is_visible('#home'):bad.append('e: coach off: not Home')
        if len(seen)!=n:bad.append('e: coach off: a request was sent')
    else:bad.append('e: second confirm missing')
    if pg.errs:bad.append('e errors: '+'; '.join(pg.errs))
    return bad
def _make(name='MAKE'):
    # practise_test runs on import, so read its synthetic-take maker (Twinkle in D) and its singer straight from the source
    import ast
    for n in ast.parse((pathlib.Path(__file__).resolve().parent/'practise_test.py').read_text()).body:
        if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')==name:return n.value.value
MAKE=_make();PINIT=_make('INIT')
# ---------- Step 2, Task 3: start_practise ----------
def prac_sse(tid,take,text='Shall we practise that note?'):
    return sse([('text',text),('tool',tid,'start_practise',{'take':take})],'tool_use')
# the practise_test singer: sings the drill's note (or the pattern note she is on) while the drill wants her to sing
PDRIVE="""setInterval(()=>{const P=window.__prac;if(!P||P.state!=='sing'||document.querySelector('#stage').hidden){window.__voice=null;return}
  window.__voice={m:P.step==='note'?P.k:P.nb[Math.min(P.pi,P.nb.length-1)]}},30)"""
async def prac_go(b):
    """start_practise: a pitchy saved Spotlight take drilled from the coach and back; ✕ mid-drill; bad takes give error results."""
    bad=[];pg=await coachpage(b,init=PINIT)
    await pg.click('[data-go=sing]');await pg.wait_for_timeout(800)
    await pg.add_script_tag(content="simTake(("+MAKE+")({}))");await pg.wait_for_timeout(3800)
    await pg.add_script_tag(content="simTake(("+MAKE+")({low:[2,3,11]}))");await pg.wait_for_timeout(3800)
    T=await pg.evaluate("window.__tkAll().then(L=>L.map(t=>({id:t.id,kind:t.kind})))")
    if len(T)<2:bad.append(f'takes not saved {T}');return bad
    pid,gid=str(T[0]['id']),str(T[1]['id']);kid=str(T[0]['id']+5)
    await pg.evaluate("async([id,k])=>{const t=(await window.__tkAll()).find(x=>x.id===id);await window.__tkPut(Object.assign({},t,{id:k,kind:'kara',name:'Cuckoo',mel:[{m:62,t0:0,t1:1}]}))}",[T[1]['id'],T[0]['id']+5])
    await pg.click('#back');await pg.wait_for_timeout(500)
    seen=await api(pg,[prac_sse('toolu_p1',pid),prac_sse('toolu_p2',pid,'Welcome back! Once more?'),
                       prac_sse('toolu_p3',kid,'How about this one?'),prac_sse('toolu_p4',gid,'Or this one?'),prac_sse('toolu_p5','42','Or that one?'),
                       say_sse('Okay! What shall we do?',['Sing!'])])
    await pg.add_script_tag(content=PDRIVE)
    await pg.click('#coachBtn')
    if not await go_yes(pg,bad,'prac','Practise it!','prac','Practise it!'):return bad
    if await pg.evaluate("window.__prac.step")=='idle':bad.append('drill not running')
    if not await wait_for(pg,"!document.querySelector('#win').hidden&&/Encore/.test(document.querySelector('#winRow').innerText)",80):bad.append('drill never finished');return bad
    bt=await card_btns(pg)
    if not bt or bt[0]!='🦉 Back to coach':bad.append(f'done card buttons {bt}')
    if re.search(r'\d',await pg.inner_text('#win')):bad.append('digits on the done card')
    if len(seen)!=1:bad.append(f'{len(seen)-1} requests while away')
    # My notes, then Back: the take's own card, with Back to coach first
    await pg.click('#winRow [data-w=notes]');await pg.wait_for_timeout(400);await pg.click('#winRow [data-w=card]');await pg.wait_for_timeout(400)
    bt=await card_btns(pg)
    if not bt or bt[0]!='🦉 Back to coach' or any('Talk to my coach' in x for x in bt):bad.append(f'take card buttons {bt}')
    await pg.click('[data-w=ckback]');await pg.wait_for_timeout(1000)
    if not await pg.is_visible('#coach'):bad.append('Back to coach did not open the coach');return bad
    if len(seen)<2:bad.append('no return request');return bad
    lt=last_text(seen[1]);fb=first_block(seen[1])
    if fb.get('type')!='tool_result' or fb.get('tool_use_id')!='toolu_p1' or fb.get('is_error'):bad.append(f'first block {fb}')
    for w in ('back','Practise it','3 of 3 tries'):
        if w not in lt:bad.append(f'return text lacks {w!r}: {lt!r}')
    # again, and ✕ in the middle of a try
    if not await go_yes(pg,bad,'prac2','Practise it!','prac','Practise it!'):return bad
    if not await wait_for(pg,"window.__prac.state==='sing'",15):bad.append('second drill never reached sing')
    n=len(seen);await pg.click('#pquit');await pg.wait_for_timeout(1500)
    if not await pg.is_visible('#coach'):bad.append('✕ did not return to the coach');return bad
    if await pg.evaluate("window.__cka"):bad.append('__cka not cleared after ✕')
    if await pg.evaluate("window.__prac.state")!='idle':bad.append('drill still running')
    if len(seen)<n+1:bad.append('no request after ✕');return bad
    lt=last_text(seen[n])
    if 'stopped early' not in lt or 'Practise it' not in lt:bad.append(f'✕ return text {lt!r}')
    # a Showtime take, an in-tune take and an unknown id: error results, no confirm
    for _ in range(50):
        if len(seen)>=n+4:break
        await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(500)
    if len(seen)<n+4:bad.append(f'{len(seen)-n} requests after the errors');return bad
    for i,tid,w in ((n+1,'toolu_p3','not a Spotlight take'),(n+2,'toolu_p4','no note to practise'),(n+3,'toolu_p5','not found')):
        fb=first_block(seen[i])
        if fb.get('tool_use_id')!=tid or not fb.get('is_error') or w not in str(fb.get('content')):bad.append(f'{w}: {fb}')
    if await pg.is_visible('#ckGo'):bad.append('confirm shown after error results')
    await kid_checks(pg,bad,'prac errors')
    if pg.errs:bad.append('errors: '+'; '.join(pg.errs))
    return bad
GROUPS={'setup':setup,'engine':engine,'errors':errors,'context-empty':context_empty,'screen':screen,'fallback':fallback,'interrupt':interrupt,'quit':quit_,'limits':limits,'flag':flag_,'chats':chats,'flag-early':flag_early,'fallback-block':fallback_block,'unlock':unlock,'takes':takes,'go':go_,'back':back_,'prac-go':prac_go}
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
