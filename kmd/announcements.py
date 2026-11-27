"""Opt-in local announcements, driven by the live bridge's received PCM activity."""
import json, re, time, subprocess, uuid
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from .weather_audio import atomic_json
BASE=Path('/var/lib/kmd-hotspot'); RULES=BASE/'user-announcements.json'; HISTORY=BASE/'announcement-history.json'

def read(path, default):
    return json.loads(path.read_text()) if path.exists() else default

def validate(d, profiles):
    profile=d.get('profile'); kind=d.get('kind'); message=str(d.get('message','')).strip()
    if profile not in profiles or kind not in ('manual','daily','weekly','idle'): raise ValueError('Select a configured destination and announcement type')
    if not 1<=len(message)<=500: raise ValueError('Enter 1–500 characters (destination name for idle)')
    clock=str(d.get('clock','00:00')); day=d.get('day',0)
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',clock) or type(day)!=int or not 0<=day<=6: raise ValueError('Invalid schedule')
    return dict(id=uuid.uuid4().hex,profile=profile,target=profiles[profile],kind=kind,message=message,clock=clock,day=day,enabled=True,created=time.time())

def due(r, now, quiet, history):
    if not r['enabled']: return None
    kind=r['kind']; prev=history.get(r['id'],{}); dt=datetime.fromtimestamp(now)
    if kind=='manual': return 'once' if now-r['created']<=120 and not prev else None
    if kind=='idle': return str(int(now)) if quiet>=600 and now-prev.get('at',0)>=600 else None
    if dt.strftime('%H:%M')!=r['clock'] or (kind=='weekly' and dt.weekday()!=r['day']): return None
    key=dt.strftime('%Y-%m-%d')
    return key if prev.get('key')!=key else None

def synth(message):
    wav=subprocess.run(['espeak','--stdout','--stdin'],input=message.encode(),stdout=subprocess.PIPE,check=True,timeout=20).stdout
    return subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-f','s16le','-ac','1','-ar','8000','pipe:1'],input=wav,stdout=subprocess.PIPE,check=True,timeout=20).stdout

class Announcer:
    def __init__(self, targets):
        self.targets=targets; self.pool=ThreadPoolExecutor(max_workers=1); self.last=time.monotonic(); self.future=None; self.job=None; self.pcm=b''; self.offset=0; self.next=0; self.poll=0
        self.history=read(HISTORY,{})
    def activity(self, now):
        self.last=now
        if self.pcm or self.future: self.pcm=b''; self.job=None
    def tick(self, sock, now):
        if self.future and self.future.done():
            try: self.pcm=self.future.result() if self.job and now-self.last>=2 and any(r['id']==self.job['id'] and r['enabled'] for r in read(RULES,[])) else b''
            except Exception: self.pcm=b''
            self.future=None; self.offset=0; self.next=now
            if not self.pcm: self.job=None
        if now-self.poll>=1:
            self.poll=now; self.rules=read(RULES,[])
            if self.job and not any(r['id']==self.job['id'] and r['enabled'] for r in self.rules):
                self.pcm=b''; self.job=None
            if not self.future and not self.pcm and now-self.last>=2:
                for r in self.rules:
                    target=self.targets.get(r['profile']); key=due(r,time.time(),now-self.last,self.history)
                    if not target or target[1]!=r['target'] or not key: continue
                    if r['kind']=='idle' and not target[2]: continue
                    # Persist before dispatch: no replay after restart; delivery not confirmed.
                    self.history[r['id']]={'key':key,'at':time.time()}; atomic_json(HISTORY,self.history)
                    self.job=r; self.future=self.pool.submit(synth,r['message']); break
        if self.pcm and self.job and now>=self.next:
            port=self.targets[self.job['profile']][0]
            sock.sendto(self.pcm[self.offset:self.offset+320].ljust(320,b'\0'),('127.0.0.1',port)); self.offset+=320; self.next=now+.02
            if self.offset>=len(self.pcm): self.pcm=b''; self.job=None; self.last=now
        elif self.pcm and not self.job: self.pcm=b''
    def close(self): self.pool.shutdown(wait=False,cancel_futures=True)
