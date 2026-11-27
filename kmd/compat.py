"""Read-only host capability detection; no modem probing or firmware changes."""
from pathlib import Path
import os, platform, sys

def host_profile(root=Path('/')):
    def read(name):
        try: return (root / name).read_text(errors='replace').replace('\x00','').strip()
        except OSError: return ''
    model=read('proc/device-tree/model') or read('sys/firmware/devicetree/base/model') or 'Unknown host'
    memory=0
    for line in read('proc/meminfo').splitlines():
        if line.startswith('MemTotal:'):
            try: memory=int(line.split()[1])//1024
            except (ValueError,IndexError): pass
    low=bool(memory and memory<768) or ('Raspberry Pi Zero' in model and 'Zero 2' not in model) or 'Raspberry Pi Model' in model
    return dict(model=model,ram_mib=memory,architecture=platform.machine(),python=platform.python_version(),legacy=low,serial0=os.path.exists(root/'dev/serial0'),runtime_supported=sys.version_info >= (3,9))
