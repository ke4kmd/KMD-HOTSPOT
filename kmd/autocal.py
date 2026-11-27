"""Bounded, operator-armed automatic RX calibration using real DMR RF summaries."""
import configparser, fcntl, json, os, re, signal, subprocess, time, hashlib
from contextlib import contextmanager
from pathlib import Path
from statistics import median

ROOT=Path('/etc/kmd-hotspot')
HOST=ROOT/'MMDVM-Host.ini'
BACKUP=ROOT/'autocal-backup.ini'
STATUS=ROOT/'autocal-status.json'
OVERRIDE=ROOT/'autocal-offset.json'
UNIT='kmd-mmdvmhost.service'
# Only RF-origin DMR end summaries; never network BER or a missing measurement.
SUMMARY=re.compile(r'DMR Slot ([12]), received RF end of voice transmission from ([A-Z0-9/]+).*?BER\s*[:=]?\s*(\d+(?:\.\d+)?)\s*%',re.I)

def samples(lines, station, slot):
    out=[]
    for line in lines:
        m=SUMMARY.search(line)
        if m and m[1]==str(slot) and m[2].upper()==station.upper() and 0<=float(m[3])<=100: out.append(float(m[3]))
    return out

def candidates(base):
    return [base]+[base+d for d in (-250,250,-500,500) if -3000<=base+d<=3000]

def choose(results, base):
    if base not in results or any(len(v)<3 for v in results.values()): raise ValueError('Insufficient RF samples')
    best=min(results,key=lambda k:(median(results[k]),abs(k-base)))
    return best if median(results[base])-median(results[best])>=0.1 else base

@contextmanager
def lock():
    with open('/run/lock/kmd-rf.lock','a') as f:
        try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise RuntimeError('RF calibration or Apply already running')
        yield

def ctl(*args):
    r=subprocess.run(['systemctl',*args],capture_output=True,text=True,timeout=25)
    if r.returncode: raise RuntimeError(('systemctl '+args[0]+' failed: '+r.stderr)[:300])

def write(path, data):
    from .radio import atomic_write
    atomic_write(path,data)

def report(**data): write(STATUS,json.dumps(data))

def status():
    try: return json.loads(STATUS.read_text())
    except FileNotFoundError: return {'phase':'idle'}

def digest(value): return hashlib.sha256(value.encode()).hexdigest()

def effective(value):
    try: o=json.loads(OVERRIDE.read_text())
    except (OSError,ValueError): return value
    if o.get('hash')==digest(value):
        for key,field in [('offset','RXOffset'),('tx_offset','TXOffset')]:
            if type(o.get(key)) is int and -3000<=o[key]<=3000: value=patch(value,o[key],False,field)
    return value

def patch(original, offset, isolated, field="RXOffset"):
    if field not in ("RXOffset","TXOffset"): raise ValueError("Invalid offset field")
    # Preserve original formatting for subsequent Apply hash matching.
    result=re.sub(rf'(?m)^{field}\s*=.*$',f'{field}={offset}',original,count=1)
    if isolated:
        section=''; lines=[]
        for line in result.splitlines():
            if line.startswith('['): section=line.strip('[]')
            if section.endswith(' Network') and re.match(r'^Enable\s*=',line): line='Enable=0'
            if section in ('CW Id','FM','POCSAG') and re.match(r'^Enable\s*=',line): line='Enable=0'
            if section=='DMR' and re.match(r'^SelfOnly\s*=',line): line='SelfOnly=1'
            lines.append(line)
        result='\n'.join(lines)+'\n'
    return result

def collect(station, slot):
    # Cursor from the current journal, then collect only new records.
    r=subprocess.run(['journalctl','-u',UNIT,'-n','1','--show-cursor','--no-pager'],capture_output=True,text=True,check=True,timeout=5)
    cursor=next((l.removeprefix('-- cursor: ') for l in r.stdout.splitlines() if l.startswith('-- cursor: ')),None)
    if not cursor: raise RuntimeError('No journal cursor; cannot establish fresh samples')
    deadline=time.monotonic()+75
    while time.monotonic()<deadline:
        time.sleep(3)
        r=subprocess.run(['journalctl','-u',UNIT,'--after-cursor',cursor,'--no-pager','-o','cat'],capture_output=True,text=True,check=True,timeout=5)
        v=samples(r.stdout.splitlines(),station,slot)
        if len(v)>=3:return v[:3]
    raise RuntimeError('Timed out waiting for three fresh RF transmissions')

def restore():
    if BACKUP.exists():
        ctl('stop',UNIT);write(HOST,BACKUP.read_text());ctl('start',UNIT);BACKUP.unlink()

def worker():
    from .config import load
    from .radio import render_host
    with lock():
        c=load(); original=HOST.read_text(); generated=render_host(c)
        if c.get('must_change_password') or c['modes']!=['DMR'] or original!=effective(generated): raise RuntimeError('Apply saved DMR-only settings first; external or unsaved configuration not supported')
        ctl('is-active','--quiet',UNIT)
        cfg=configparser.ConfigParser();cfg.read_string(original);base=cfg.getint('Modem','RXOffset')
        if BACKUP.exists(): raise RuntimeError('Pending recovery; restore before calibration')
        request=json.loads((ROOT/'autocal-request.json').read_text());station=request['station'];slot=request['slot']
        write(BACKUP,original); results={}
        try:
            for offset in candidates(base):
                report(phase='sampling',offset=offset,station=station,slot=slot,results=results)
                ctl('stop',UNIT);write(HOST,patch(original,offset,True));ctl('start',UNIT);time.sleep(3)
                results[offset]=collect(station,slot)
                if offset==base and all(v==0 for v in results[offset]):break
            best=choose(results,base)
            report(phase='verifying',offset=best,results=results)
            ctl('stop',UNIT);write(HOST,patch(original,best,True));ctl('start',UNIT);time.sleep(3)
            verify=collect(station,slot)
            if median(verify)>median(results[base]) or (best!=base and median(results[base])-median(verify)<0.1): raise RuntimeError('Improvement not reproduced; original offset restored')
            ctl('stop',UNIT);write(HOST,patch(original,best,False));ctl('start',UNIT);time.sleep(3);ctl('is-active','--quiet',UNIT)
            write(OVERRIDE,json.dumps({'hash':digest(generated),'offset':best,'tx_offset':cfg.getint('Modem','TXOffset')}));BACKUP.unlink()
            report(phase='complete',offset=best,baseline=median(results[base]),ber=median(verify),zero_observed=all(v==0 for v in verify),results=results)
        except BaseException:
            restore();raise

def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='recover':
        if BACKUP.exists():
            with lock(): restore();report(phase='failed',error='Interrupted; original RF configuration restored')
        return
    def cancel(*_): raise InterruptedError('Calibration cancelled')
    signal.signal(signal.SIGTERM,cancel)
    try:
        if json.loads((ROOT/'autocal-request.json').read_text()).get('type')=='tx':
            from .txauto import worker as txworker
            txworker()
        else: worker()
    except Exception as e: report(phase='failed',error=str(e)[:300]);raise

if __name__=='__main__':main()
