"""Explicit two-engine bridge topology; no network configuration is inferred."""
import argparse
import json
import subprocess
from pathlib import Path

ROUTES = {
    'P25-NXDN': ('kmd-bridge@DMR2P25.service', 'kmd-bridge@DMR2NXDN.service'),
    'DSTAR-P25': ('kmd-crossmode.service', 'kmd-bridge@DMR2P25.service'),
    'DSTAR-NXDN': ('kmd-crossmode.service', 'kmd-bridge@DMR2NXDN.service'),
}

def plan(route):
    return {'route': route, 'intermediate': 'private DMR master, one isolated talkgroup', 'services': ROUTES[route]}

def start(route, run, config_ok):
    units = ROUTES[route]
    if not all(config_ok(u) for u in units):
        raise RuntimeError('Missing live configuration; configure both engines first')
    if any(run('is-active', u) == 0 for u in units):
        raise RuntimeError('An engine is already running; stop it before starting a bridge')
    attempted = []
    try:
        for unit in units:
            attempted.append(unit)
            if run('start', unit) != 0 or run('is-active', unit) != 0:
                raise RuntimeError('Engine failed: ' + unit)
    except BaseException:
        for unit in reversed(attempted):
            run('stop', unit)
        raise

def config_ok(unit):
    if unit == 'kmd-crossmode.service':
        p = Path('/etc/kmd-hotspot/CrossMode.ini')
    else:
        p = Path('/etc/kmd-hotspot/bridges') / (unit.split('@')[1].split('.')[0] + '.ini')
    return p.is_file() and p.stat().st_size > 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('route', choices=ROUTES)
    parser.add_argument('--start', action='store_true')
    parser.add_argument('--confirm-isolated', action='store_true', help='Confirm private DMR intermediary, unique ports, authorized endpoints and loop-free routing')
    args = parser.parse_args()
    print(json.dumps(plan(args.route), indent=2))
    if args.start:
        if not args.confirm_isolated:
            parser.error('--start requires --confirm-isolated after manual endpoint verification')
        start(args.route, lambda action, unit: subprocess.run(['systemctl', action, unit], check=False).returncode, config_ok)
        print('Processes started; audio and network connectivity are not verified.')

if __name__ == '__main__':
    main()
