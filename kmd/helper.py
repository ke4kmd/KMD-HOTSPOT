"""Root-owned, narrowly scoped system integration helper. Never execute shell input."""
import argparse, json, os, pathlib, subprocess, sys, tempfile
from .core import validate_radio, update_ini
ALLOWED_SERVICES={'kmd-mmdvmhost','kmd-dmrgateway','kmd-ysfgateway','kmd-p25gateway','kmd-nxdngateway','kmd-ircddbgateway','kmd-m17gateway'}
INI=pathlib.Path('/etc/kmd-hotspot/MMDVM.ini')
RADIO=pathlib.Path('/var/lib/kmd-hotspot/radio.json')

def atomic_write(path, content):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.kmd-',dir=str(path.parent))
    try:
        os.fchmod(fd,0o640)
        with os.fdopen(fd,'w') as f:f.write(content);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('action',choices=['apply','start','stop','restart','status']);p.add_argument('service',nargs='?');a=p.parse_args(argv)
    if a.action=='apply':
        if a.service:p.error('apply takes no service')
        radio=validate_radio(json.load(sys.stdin))
        if not INI.exists():sys.exit('Missing /etc/kmd-hotspot/MMDVM.ini; copy your hardware-specific MMDVMHost configuration first')
        # Preserve existing config; retain dated backup before change.
        old=INI.read_text();new=update_ini(old,radio)
        atomic_write(INI.with_suffix('.ini.bak'),old)
        atomic_write(INI,new)
        atomic_write(RADIO,json.dumps(radio,indent=2))
        print('Applied MMDVMHost configuration; restart service to activate')
    else:
        if a.service not in ALLOWED_SERVICES:p.error('Service not permitted')
        cmd=['systemctl',{'start':'start','stop':'stop','restart':'restart','status':'is-active'}[a.action],a.service]
        result=subprocess.run(cmd,check=False,text=True,capture_output=True,timeout=20)
        print(result.stdout.strip() or result.stderr.strip());sys.exit(result.returncode)
if __name__=='__main__':main()
