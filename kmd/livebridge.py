"""Supervise explicitly provisioned PCM gateway processes; never infer RF readiness."""
import json, os, re, socket, subprocess, time
from pathlib import Path
from .multicast import destinations, Fanout
from array import array
import sys
from .audio_enhancement import VoiceProcessor

REGISTRY=Path('/etc/kmd-hotspot/voice-adapters.json')
STATUS=Path('/var/lib/kmd-hotspot/livebridge-status.json')

def plan(rows, registry):
    rows=destinations(rows)
    if not rows: raise ValueError('Select at least one destination')
    specs=[('rf',registry['rf'],None)]
    for row in rows:
        key=row['profile']; spec=registry['profiles'][key]
        if row['mode'] not in spec['modes']: raise ValueError('Adapter mode mismatch: '+key)
        specs.append((key,spec,row))
    used=set(); result=[]
    for name,spec,row in specs:
        port=spec['port']
        if not isinstance(port,int) or not 1024<=port<=65535 or port in used or port==registry['listen']: raise ValueError('Each endpoint needs a distinct port and profile instance')
        used.add(port)
        argv=spec['argv']
        if not isinstance(argv,list) or not argv or not all(isinstance(a,str) for a in argv) or not argv[0].startswith('/'): raise ValueError('Absolute adapter executable required')
        vals={**(row or {}),'port':port,'listen':registry['listen']}
        result.append((name,port,[a.format(**vals) for a in argv]))
    return result

def run(rows,registry):
    specs=plan(rows,registry); children=[]; announcer=None
    enhancement=registry.get('pcm_enhancement',{})
    profile=enhancement.get('profile','original') if isinstance(enhancement,dict) else 'original'
    # Local PCM adapter streams only. Encrypted or digital frames are never decoded here.
    try: pcm=VoiceProcessor(rate=8000,profile=profile)
    except (ValueError,TypeError):
        profile='original'; pcm=VoiceProcessor(rate=8000,profile=profile)
    overloaded=False
    pcm_frames=pcm_bypassed=0
    pcm_budget_ms=8.0
    from .config import atomic_json
    def status(state):
        nonlocal pcm_frames,pcm_bypassed
        atomic_json(STATUS,{'state':state,'updated':time.time(),'endpoints':[{'profile':n,'port':p,'process_running':c.poll() is None} for (n,p,_),c in zip(specs,children)],
                            'pcm_enhancement':{'profile':profile,'enhanced_frames':pcm_frames,'bypassed_frames':pcm_bypassed}})
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.bind(('127.0.0.1',registry['listen'])); s.settimeout(.01)
            for _,_,argv in specs: children.append(subprocess.Popen(argv,stdin=subprocess.DEVNULL))
            weather=registry.get("weather_port"); ports=[p for _,p,_ in specs]
            if weather is not None and (weather in ports or weather==registry["listen"]): raise ValueError("Weather port must be distinct")
            f=Fanout(ports+([weather] if weather is not None else [])); last=0
            from .announcements import Announcer
            announcer=Announcer({r['profile']:(registry['profiles'][r['profile']]['port'],r,registry['profiles'][r['profile']].get('rx_activity_verified') is True) for r in destinations(rows)})
            while True:
                if any(c.poll() is not None for c in children): raise RuntimeError('Adapter exited; all routes stopped')
                if time.monotonic()-last>1: status('processes running; network and RF unverified'); last=time.monotonic()
                announcer.tick(s,time.monotonic())
                try: data,addr=s.recvfrom(2048)
                except socket.timeout: continue
                if addr[1] in f.ports and len(data)==320: announcer.activity(time.monotonic())
                now=time.monotonic()
                new_call=f.owner is None or now-f.last>=f.hang
                routes=[(port,frame) for port,frame in f.route(addr[1],data,now) if port!=weather]
                if not routes: continue
                if new_call:
                    pcm=VoiceProcessor(rate=8000,profile=profile)
                    overloaded=False
                out=data
                if profile!='original' and not overloaded:
                    started=time.monotonic()
                    try:
                        samples=array('h'); samples.frombytes(data)
                        if sys.byteorder!='little': samples.byteswap()
                        processed=pcm.process(samples)
                        if sys.byteorder!='little': processed.byteswap()
                        candidate=processed.tobytes()
                        if len(candidate)!=320 or (time.monotonic()-started)*1000>pcm_budget_ms:
                            raise ValueError('PCM budget exceeded or invalid frame')
                        out=candidate; pcm_frames+=1
                    except (ValueError,OverflowError):
                        overloaded=True; pcm_bypassed+=1
                elif profile!='original':
                    pcm_bypassed+=1
                for port,_ in routes:
                    s.sendto(out,('127.0.0.1',port))
    finally:
        if announcer: announcer.close()
        for c in children:
            if c.poll() is None: c.terminate()
        for c in children:
            try: c.wait(timeout=3)
            except subprocess.TimeoutExpired: c.kill(); c.wait()
        status('stopped')

def main():
    import argparse,signal
    from .config import load
    p=argparse.ArgumentParser(); p.add_argument('--authorized',action='store_true'); p.add_argument('--check',action='store_true'); a=p.parse_args()
    rows=load().get('multicast_destinations',[]); registry=json.loads(REGISTRY.read_text()); specs=plan(rows,registry)
    if a.check:
        for name,port,argv in specs:
            if not os.access(argv[0],os.X_OK): raise SystemExit('Missing executable for '+name)
        print('Local configuration checked; live connectivity unverified'); return
    if not a.authorized: p.error('Confirm network permission and isolated audio paths')
    def stop(*_): raise SystemExit(0)
    signal.signal(signal.SIGTERM,stop); run(rows,registry)
if __name__=='__main__': main()
