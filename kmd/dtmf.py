"""Optional three-digit analog DTMF control via an ALSA audio capture device.

NOT a decoder for DMR/YSF/P25/NXDN digital frames. Audio input must be an
external, already-demodulated, authorized analog receiver audio source.
"""
import math
import subprocess
import sys
import time
import struct
from .config import load, save, activate

SAMPLE_RATE=8000
FRAME_SAMPLES=640  # 80 ms
LOW=(697,770,852,941)
HIGH=(1209,1336,1477,1633)
KEYS=(('1','2','3','A'),('4','5','6','B'),('7','8','9','C'),('*','0','#','D'))

def power(samples,freq):
    coeff=2*math.cos(2*math.pi*freq/SAMPLE_RATE)
    a=b=0.0
    for s in samples:
        a,b=(s+coeff*a-b),a
    return a*a+b*b-coeff*a*b

def detect(samples):
    if len(samples)!=FRAME_SAMPLES:return None
    low=[power(samples,f) for f in LOW];high=[power(samples,f) for f in HIGH]
    li=max(range(4),key=lambda i:low[i]);hi=max(range(4),key=lambda i:high[i])
    if low[li]<1e10 or high[hi]<1e10:return None
    if low[li]<max(v for i,v in enumerate(low) if i!=li)*5:return None
    if high[hi]<max(v for i,v in enumerate(high) if i!=hi)*5:return None
    ratio=low[li]/high[hi]
    if not 0.1<ratio<10:return None
    return KEYS[li][hi]

class Decoder:
    def __init__(self,callback):
        self.callback=callback;self.pending=None;self.frames=0;self.released=True
        self.sequence='';self.last_digit=0;self.last_switch=0
    def feed(self, samples, now=None):
        now=now if now is not None else time.monotonic()
        key=detect(samples)
        if key is None:
            self.pending=None;self.frames=0;self.released=True
            if self.sequence and now-self.last_digit>2.0:self.sequence=''
            return
        if key!=self.pending:self.pending=key;self.frames=1
        else:self.frames+=1
        if self.frames<2 or not self.released or key not in '0123456789':return
        self.released=False
        if now-self.last_digit>2.0:self.sequence=''
        self.sequence=(self.sequence+key)[-3:];self.last_digit=now
        if len(self.sequence)==3 and now-self.last_switch>8:
            code=self.sequence;self.sequence='';self.last_switch=now
            self.callback(code)

def switch(code):
    c=load()
    if not c.get('dtmf_enabled') or c.get('must_change_password'):return
    target=next((p for p in c['profiles'] if p.get('dtmf')==code),None)
    if not target:return
    original=load();activate(c,target['id']);save(c)
    try:
        r=subprocess.run(['sudo','-n','/usr/local/sbin/kmd-radioctl','apply'],capture_output=True,text=True,timeout=35)
        if r.returncode:raise RuntimeError(r.stdout[:200])
        print(f'DTMF switch to {target["id"]}',flush=True)
    except Exception as e:
        save(original)
        print('DTMF switch failed: '+str(e)[:150],file=sys.stderr,flush=True)

def main():
    while True:
        c=load()
        if not c.get('dtmf_enabled'):
            time.sleep(3);continue
        device=c.get('dtmf_device','default')
        args=['arecord','-q','-D',device,'-f','S16_LE','-r',str(SAMPLE_RATE),'-c','1','-t','raw']
        try:
            with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as p:
                decoder=Decoder(switch)
                while p.poll() is None:
                    raw=p.stdout.read(FRAME_SAMPLES*2)
                    if len(raw)!=FRAME_SAMPLES*2:break
                    samples=struct.unpack('<'+str(FRAME_SAMPLES)+'h',raw)
                    decoder.feed(samples)
        except (OSError,ValueError) as e:
            print('ALSA capture unavailable: '+str(e),file=sys.stderr,flush=True)
        time.sleep(5)

if __name__=='__main__':main()
