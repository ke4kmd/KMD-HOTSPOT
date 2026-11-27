"""Automatic TX sweep using a trusted, independently installed RF test adapter."""
import configparser, json, math, os, stat, subprocess, time
from pathlib import Path
from statistics import median
from . import autocal as a
ADAPTER=Path('/usr/local/sbin/kmd-tx-measure')

def validate(data, nonce, offset):
    if data.get('nonce')!=nonce or data.get('offset')!=offset: raise ValueError('Stale or mismatched receiver response')
    values=data.get('ber')
    if not isinstance(values,list) or len(values)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100 for v in values): raise ValueError('Three valid BER measurements required')
    return values

def measure(offset, original):
    import secrets
    nonce=secrets.token_hex(16)
    a.write(a.HOST,a.patch(original,offset,True,'TXOffset'))
    # The adapter owns the modem during the test; host remains stopped.
    p=subprocess.run([str(ADAPTER)],input=json.dumps({'nonce':nonce,'offset':offset,'config':str(a.HOST),'bursts':3}),capture_output=True,text=True,timeout=45,check=True)
    return validate(json.loads(p.stdout),nonce,offset)

def worker():
    from .config import load
    from .radio import render_host
    with a.lock():
        s=ADAPTER.stat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode & 0o022 or not os.access(ADAPTER,os.X_OK): raise RuntimeError('Install a root-owned trusted TX receiver adapter first')
        c=load(); generated=render_host(c); original=a.HOST.read_text()
        if c.get('must_change_password') or c['modes']!=['DMR'] or original!=a.effective(generated) or a.BACKUP.exists(): raise RuntimeError('Apply saved DMR-only settings and resolve recovery first')
        cfg=configparser.ConfigParser();cfg.read_string(original);base=cfg.getint('Modem','TXOffset')
        a.ctl('is-active','--quiet',a.UNIT);a.write(a.BACKUP,original); results={}
        try:
            a.ctl('stop',a.UNIT)
            for offset in a.candidates(base):
                a.report(phase='tx_sampling',offset=offset,results=results)
                results[offset]=measure(offset,original)
                if offset==base and all(v==0 for v in results[offset]):break
            best=a.choose(results,base)
            a.report(phase='tx_verifying',offset=best,results=results)
            verify=measure(best,original)
            if median(verify)>median(results[base]) or (best!=base and median(results[base])-median(verify)<0.1): raise RuntimeError('TX improvement not reproduced')
            a.write(a.HOST,a.patch(original,best,False,'TXOffset'));a.ctl('start',a.UNIT);time.sleep(3);a.ctl('is-active','--quiet',a.UNIT)
            a.write(a.OVERRIDE,json.dumps({'hash':a.digest(generated),'offset':cfg.getint('Modem','RXOffset'),'tx_offset':best}));a.BACKUP.unlink()
            a.report(phase='tx_complete',offset=best,baseline=median(results[base]),ber=median(verify),zero_observed=all(v==0 for v in verify),results=results)
        except BaseException:
            a.restore();raise

def main():
    import signal
    def cancel(*_): raise InterruptedError('TX calibration cancelled')
    signal.signal(signal.SIGTERM,cancel)
    try: worker()
    except Exception as e: a.report(phase='tx_failed',error=str(e)[:300]);raise
if __name__=='__main__':main()
