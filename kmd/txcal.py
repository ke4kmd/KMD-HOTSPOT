"""External-receiver measured TX offset selection and transactional application."""
import configparser,json,time
from . import autocal as a
from .calibration import recommend

def select(samples, baseline):
    if len(samples)>25: raise ValueError('Maximum 25 offsets')
    result=recommend(samples,baseline)
    from statistics import median
    best=result['rx_offset']
    if median(samples[baseline])-median(samples[best])<0.1: best=baseline
    return {'tx_offset':best,'median_ber':median(samples[best]),'baseline_ber':median(samples[baseline]),'zero_observed':all(v==0 for v in samples[best])}

def apply_measured(samples, baseline):
    from .config import load
    from .radio import render_host
    with a.lock():
        c=load(); generated=render_host(c); original=a.HOST.read_text()
        if c.get('must_change_password') or c['modes']!=['DMR'] or original!=a.effective(generated): raise RuntimeError('Apply saved DMR-only settings first')
        if a.BACKUP.exists(): raise RuntimeError('Recovery pending')
        cfg=configparser.ConfigParser();cfg.read_string(original)
        if cfg.getint('Modem','TXOffset')!=baseline: raise ValueError('Baseline differs from live TX offset')
        result=select(samples,baseline); best=result['tx_offset']
        if best==baseline:return dict(ok=True,**result)
        a.ctl('is-active','--quiet',a.UNIT);a.write(a.BACKUP,original)
        try:
            a.ctl('stop',a.UNIT);a.write(a.HOST,a.patch(original,best,False,'TXOffset'));a.ctl('start',a.UNIT);time.sleep(3);a.ctl('is-active','--quiet',a.UNIT)
            a.write(a.OVERRIDE,json.dumps({'hash':a.digest(generated),'offset':cfg.getint('Modem','RXOffset'),'tx_offset':best}));a.BACKUP.unlink()
        except BaseException:
            a.restore();raise
        return dict(ok=True,**result)
