"""Read-only Linux Ethernet and route detection; no network reconfiguration."""
import json
import subprocess
from pathlib import Path

def ip_json(*args):
    try:
        return json.loads(subprocess.check_output(['ip','-j',*args], timeout=3, stderr=subprocess.DEVNULL))
    except (OSError, subprocess.SubprocessError, ValueError):
        return None

def ethernet_status(root=Path('/sys/class/net'), query=ip_json):
    addresses=query('address','show')
    routes=query('route','show','default')
    ipv6=query('-6','route','show','default')
    by_name={x['ifname']:x for x in (addresses or [])}
    def read(p):
        try: return p.read_text().strip()
        except OSError: return None
    interfaces=[]
    for p in sorted(root.iterdir()):
        if not (p/'device').exists() or (p/'wireless').exists() or (p/'phy80211').exists() or read(p/'type')!='1': continue
        carrier=read(p/'carrier')
        interfaces.append({'name':p.name,'carrier':{'1':True,'0':False}.get(carrier),'speed_mbps':read(p/'speed') if carrier=='1' else None,'addresses':[a['local']+'/'+str(a['prefixlen']) for a in by_name.get(p.name,{}).get('addr_info',[]) if a.get('scope')=='global'], 'address_known':addresses is not None})
    defaults=[{'interface':r.get('dev'),'gateway':r.get('gateway'),'metric':r.get('metric',0),'family':family} for family,rs in [('IPv4',routes),('IPv6',ipv6)] for r in (rs or [])]
    return {'interfaces':interfaces,'default_routes':defaults,'routes_known':routes is not None and ipv6 is not None}
