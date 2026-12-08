"""Privileged entrypoint. Sudoers grants only this fixed executable, not a shell."""
import json
import sys
from .config import load
from . import autocal
import re
import subprocess
from .radio import apply, status, logs, RadioError, SERVICES

def main():
    try:
        # Enforce password change at the privileged boundary, not just in the web UI.
        if len(sys.argv) > 1 and sys.argv[1] in ('apply', 'tx-measured', 'cal-start', 'tx-auto-start'):
            if load().get('must_change_password', True):
                raise RadioError('Change password first')
        if len(sys.argv) == 2 and sys.argv[1] == 'apply':
            with autocal.lock():
                if autocal.BACKUP.exists(): raise RadioError('Calibration recovery pending')
                result = apply(load())
        elif len(sys.argv)==3 and sys.argv[1]=='tx-measured':
            from .txcal import apply_measured
            d=json.loads(sys.argv[2]); result=apply_measured({int(k):v for k,v in d['samples'].items()},int(d['baseline']))
        elif len(sys.argv)==2 and sys.argv[1]=='cal-status': result=autocal.status()
        elif (len(sys.argv)==4 and sys.argv[1]=='cal-start') or (len(sys.argv)==2 and sys.argv[1]=='tx-auto-start'):
            tx=sys.argv[1]=='tx-auto-start'
            station,slot=('TEST','2') if tx else sys.argv[2:]
            if not re.fullmatch(r'[A-Z0-9/]{3,12}',station) or slot not in ('1','2'): raise RadioError('Invalid test station or slot')
            if load().get('must_change_password'): raise RadioError('Change password first')
            with autocal.lock():
                if autocal.BACKUP.exists(): raise RadioError('Recovery pending')
                r=subprocess.run(['systemctl','is-active','kmd-autocal.service'],capture_output=True,text=True)
                if r.stdout.strip() in ('active','activating','deactivating'): raise RadioError('Calibration already running')
                autocal.write(autocal.ROOT/'autocal-request.json',json.dumps({'station':station,'slot':int(slot),'type':'tx' if tx else 'rx'}))
                autocal.report(phase='starting')
                autocal.ctl('start','--no-block','kmd-autocal.service')
            result={'ok':True}
        elif len(sys.argv)==2 and sys.argv[1]=='cal-stop':
            autocal.ctl('stop','--no-block','kmd-autocal.service');result={'ok':True}
        elif len(sys.argv) == 2 and sys.argv[1] == 'status': result = status()
        elif len(sys.argv) == 3 and sys.argv[1] == 'logs': result = {'logs':logs(sys.argv[2])}
        else: raise RadioError('Allowed commands: apply, status, logs <allowlisted-service>')
        print(json.dumps(result))
    except (RuntimeError, ValueError, OSError) as e:
        print(json.dumps({'ok':False,'error':str(e)[:600]}))
        return 1
    return 0
if __name__ == '__main__': sys.exit(main())
