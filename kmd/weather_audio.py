"""Opt-in NWS spoken alerts and administrator-provisioned weather audio feeds."""
import json, time, subprocess, socket, io, wave, re
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import os, tempfile
def atomic_json(path,data):
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f: json.dump(data,f)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
BASE=Path('/var/lib/kmd-hotspot'); SETTINGS=BASE/'weather-audio.json'; STATUS=BASE/'weather-status.json'; SEEN=BASE/'weather-seen.json'
REGISTRY=Path('/etc/kmd-hotspot/weather-streams.json')
EVENTS={'Tornado Warning':'tornado','Severe Thunderstorm Warning':'severe'}
def catalog():
    rows=json.loads(REGISTRY.read_text()) if REGISTRY.exists() else []
    return [r for r in rows if re.fullmatch(r'[a-zA-Z0-9_-]{1,60}',r['id']) and r['id'] not in ('tornado','severe','all-warnings') and r['url'].startswith('https://')]
def settings():
    return json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {'rooms':[]}
def validate(data):
    rooms=data.get('rooms'); allowed={'tornado','severe','all-warnings'}|{r['id'] for r in catalog()}
    if not isinstance(rooms,list) or len(rooms)>len(allowed) or len(set(rooms))!=len(rooms) or not set(rooms)<=allowed: raise ValueError('Unknown weather room')
    return {'rooms':rooms}
def select(features, enabled, seen, now):
    out=[]; selected=set()
    for row in features:
        p=row.get('properties') or {}; ident=row.get('id') or p.get('id'); room=EVENTS.get(p.get('event'))
        if room not in enabled and 'all-warnings' in enabled and isinstance(p.get('event'),str) and p['event'].endswith(' Warning'):
            room='all-warnings'
        if not ident or ident in seen or ident in selected or room not in enabled or p.get('status')!='Actual' or p.get('messageType') not in ('Alert','Update'): continue
        try: expiry=datetime.fromisoformat(p['expires'].replace('Z','+00:00')).timestamp()
        except (ValueError,KeyError,TypeError): continue
        if expiry<=now: continue
        selected.add(ident)
        out.append((ident,room,p,expiry))
    return sorted(out,key=lambda x:(x[1]!='tornado',x[2].get('sent','')))
def fetch():
    req=Request('https://api.weather.gov/alerts/active',headers={'User-Agent':'KMD-Hotspot/4.3 (weather announcement client)','Accept':'application/geo+json'})
    with urlopen(req,timeout=20) as r: return json.load(r)['features']
def speech(p):
    msg='National Weather Service announcement. '+p['event']+'. '+p.get('senderName','')+'. '+p.get('areaDesc','')+'. '+(p.get('description') or '')+' '+(p.get('instruction') or '')
    wav=subprocess.run(['espeak','--stdout','--stdin'],input=msg.encode(),stdout=subprocess.PIPE,check=True,timeout=30).stdout
    return subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-f','s16le','-ac','1','-ar','8000','pipe:1'],input=wav,stdout=subprocess.PIPE,check=True,timeout=30).stdout

def send_pcm(data,room,expiry=None):
    # Dedicated localhost input to livebridge; no radio protocol impersonation.
    reg=json.loads(Path('/etc/kmd-hotspot/voice-adapters.json').read_text()); port=reg['weather_port']
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1',port))
        for i in range(0,len(data),320):
            if room not in settings()['rooms'] or (expiry and time.time()>=expiry): return False
            frame=data[i:i+320].ljust(320,b'\0'); s.sendto(frame,('127.0.0.1',reg['listen'])); time.sleep(.02)
    return bool(data)

def main():
    # Stream rooms play bounded excerpts, round robin, between NWS polls.
    seen=json.loads(SEEN.read_text()) if SEEN.exists() else {}; cursor=0
    while True:
        start=time.monotonic()
        try:
            enabled=settings()['rooms']; now=time.time(); seen={k:v for k,v in seen.items() if v>now}
            if set(enabled)&{'tornado','severe','all-warnings'}:
                for ident,room,p,expiry in select(fetch(),enabled,seen,now):
                    if room not in settings()['rooms'] or expiry<=time.time(): continue
                    if send_pcm(speech(p),room,expiry):
                        seen[ident]=expiry; atomic_json(SEEN,seen)
            streams=[r for r in catalog() if r['id'] in enabled]
            if streams:
                r=streams[cursor%len(streams)]; cursor+=1
                pcm=subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-protocol_whitelist','https,tls,tcp,crypto','-i',r['url'],'-t','15','-f','s16le','-ac','1','-ar','8000','pipe:1'],stdout=subprocess.PIPE,check=True,timeout=25).stdout
                send_pcm(pcm,r['id'])
            atomic_json(STATUS,{'state':'Poll cycle completed; delivery unverified','updated':time.time()})
        except Exception as e: atomic_json(STATUS,{'state':'Weather audio error: '+type(e).__name__,'updated':time.time()})
        time.sleep(max(1,60-(time.monotonic()-start)))
if __name__=='__main__': main()
