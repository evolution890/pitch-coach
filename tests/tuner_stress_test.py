"""Feeds the live tuner realistic voice-like signals (harmonics, vibrato, breath noise)
at several loudness levels and reports how often it shows the right note.
iPad mics with auto-gain off are quiet, so the low levels matter most."""
import asyncio, pathlib, wave, sys, os
import numpy as np
from playwright.async_api import async_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/'index.html').as_uri()
TMP=os.environ.get('TMPDIR','/tmp')
NAMES=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B']
def nm(m):return f"{NAMES[m%12]}{m//12-1}"
def voice(midi,rms,path,seed=1,room=0.0):
    rng=np.random.default_rng(seed);sr=48000;t=np.arange(sr*8)/sr
    f0=440*2**((midi-69)/12)*2**((0.25*np.sin(2*np.pi*5.5*t)+0.05*np.sin(2*np.pi*1.3*t+rng.uniform(0,6)))/12)
    ph=2*np.pi*np.cumsum(f0)/sr
    amps=[1,.7,.5,.35,.2,.12,.08]   # child voice: strong low harmonics
    x=sum(a*np.sin((k+1)*ph+k) for k,a in enumerate(amps))
    x=x*(1+0.15*np.sin(2*np.pi*0.7*t))+0.15*rng.standard_normal(len(t))*np.std(x)  # breathiness
    x=x/np.sqrt(np.mean(x**2))*rms if rms else 0*t
    x=x+room*rng.standard_normal(len(t))  # room/hiss, independent of the voice
    w=wave.open(path,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes());w.close()
async def run(midi,rms,room=0.0):
    path=f'{TMP}/voice_{midi}_{rms}_{room}.wav';voice(midi,rms,path,room=room)
    async with async_playwright() as p:
        b=await p.chromium.launch(**({"executable_path":"/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}),args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream",f"--use-file-for-fake-audio-capture={path}","--autoplay-policy=no-user-gesture-required"])
        pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL)
        await pg.evaluate("document.querySelectorAll('.screen').forEach(s=>s.hidden=s.id!=='grown')")
        await pg.click('#tune');await pg.wait_for_timeout(1000)
        seen=[]
        for _ in range(40):
            seen.append((await pg.text_content('#tuneBox')).split()[0] if (await pg.text_content('#tuneBox')).strip() else '');await pg.wait_for_timeout(100)
        await b.close()
    ok=sum(s==nm(midi) for s in seen)/len(seen);dots=sum(s=='…' for s in seen)/len(seen)
    return ok,dots,errs,sorted(set(seen))
async def main():
    bad=0
    for midi in (57,62,67,72):           # A3, D4, G4, C5
        for rms in (0.002,0.005,0.02,0.1):
            ok,dots,errs,seen=await run(midi,rms)
            print(f"{nm(midi):4} rms {rms:<6} right {ok:4.0%}  silent {dots:4.0%}  saw {seen} {errs or ''}")
            if ok<0.8 or errs:bad+=1
    for midi,rms in ((62,0.004),(72,0.004)):   # quiet voice over room noise
        ok,dots,errs,seen=await run(midi,rms,room=0.001)
        print(f"{nm(midi):4} rms {rms:<6} +room right {ok:4.0%}  silent {dots:4.0%}  saw {seen} {errs or ''}")
        if ok<0.8 or errs:bad+=1
    ok,dots,errs,seen=await run(62,0,room=0.002)          # room noise alone: must show no note
    print(f"room noise only: silent {dots:4.0%}  saw {seen}")
    if dots<0.9:bad+=1
    print('PASS' if not bad else f'FAIL ({bad} cases under 80%)');sys.exit(1 if bad else 0)
asyncio.run(main())
