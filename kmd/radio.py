"""Render real upstream gateway INI files and manage allowlisted systemd units.

This module is executed by a privileged, tightly-scoped CLI, never as the web user.
"""
import configparser
import grp
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from .gateway_formats import ysf_destination
from .prefixes import encode, route_numbers
from .config import validate, GATEWAYS

ETC = Path(os.getenv('KMD_ETC', '/etc/kmd-hotspot'))
SERVICES = ('kmd-mmdvmhost', 'kmd-dmrgateway', 'kmd-ysfgateway', 'kmd-p25gateway', 'kmd-nxdngateway','kmd-dapnetgateway','kmd-dstargateway','kmd-dtmf')
CONFIG_FILES = ('MMDVM-Host.ini','DMRGateway.ini','YSFGateway.ini','P25Gateway.ini','NXDNGateway.ini','DAPNETGateway.ini','DStarGateway.ini')

class RadioError(RuntimeError): pass

def run(args, check=True):
    r = subprocess.run(args, capture_output=True, text=True, timeout=25, check=False)
    if check and r.returncode:
        raise RadioError((r.stderr or r.stdout or 'Command failed').strip()[:600])
    return r

def ini(sections):
    c = configparser.ConfigParser(interpolation=None, delimiters=('=',), strict=False)
    c.optionxform = str
    for name, vals in sections.items(): c[name] = {k:str(v) for k,v in vals.items()}
    out=io.StringIO(); c.write(out, space_around_delimiters=False)
    return out.getvalue()

def render_host(c):
    rx = str(round(float(c['rx_mhz']) * 1000000)); tx = str(round(float(c['tx_mhz']) * 1000000))
    m = set(c['modes'])
    sections = {
        'General': {'Callsign':c['callsign'], 'Id':c['dmr_id'], 'Timeout':180, 'Duplex':int(c.get('duplex',False)), 'RFModeHang':10, 'NetModeHang':3, 'Daemon':0},
        'Log': {'DisplayLevel':1, 'MQTTLevel':0},
        'CW Id': {'Enable':0, 'Time':10},
        'Modem': {'Protocol':'uart','UARTPort':c['modem_port'],'UARTSpeed':115200,'RXFrequency':rx,'TXFrequency':tx,
                  'RXInvert':0,'TXInvert':0,'PTTInvert':0,'TXDelay':100,'RXOffset':c.get('rx_offset',0),'TXOffset':c.get('tx_offset',0),'DMRDelay':0,
                  'RXLevel':50,'TXLevel':50,'RFLevel':100,'Trace':0,'Debug':0},
        'D-Star': {'Enable':int('D-Star' in m),'Module':c.get('dstar_module','C'),'SelfOnly':0},
        'DMR': {'Enable':int('DMR' in m),'ColorCode':c['color_code'],'SelfOnly':0,'CallHang':3,'TXHang':4},
        'System Fusion': {'Enable':int('YSF' in m),'SelfOnly':0,'TXHang':4},
        'P25': {'Enable':int('P25' in m),'NAC':c['nac'],'SelfOnly':0},
        'NXDN': {'Enable':int('NXDN' in m),'RAN':c['ran'],'SelfOnly':0},
        'POCSAG': {'Enable':int('POCSAG' in m),'Frequency':round(float(c.get('pocsag_mhz') or c['tx_mhz'])*1000000)},
        'FM': {'Enable':int('FM' in m),'CallsignAtStart':1,'CallsignAtEnd':1,'CTCSSFrequency':88.4,'AccessMode':1},
        'D-Star Network': {'Enable':int('D-Star' in m),'LocalAddress':'127.0.0.1','LocalPort':20011,'GatewayAddress':c.get('dstar_gateway_host','127.0.0.1'),'GatewayPort':20010},
        'DMR Network': {'Enable':int('DMR' in m),'LocalAddress':'127.0.0.1','LocalPort':62032,'GatewayAddress':'127.0.0.1','GatewayPort':62031,'Jitter':360,'Slot1':1,'Slot2':1},
        'System Fusion Network': {'Enable':int('YSF' in m),'LocalAddress':'127.0.0.1','LocalPort':3200,'GatewayAddress':'127.0.0.1','GatewayPort':4200},
        'P25 Network': {'Enable':int('P25' in m),'LocalAddress':'127.0.0.1','LocalPort':32010,'GatewayAddress':'127.0.0.1','GatewayPort':42020},
        'NXDN Network': {'Enable':int('NXDN' in m),'Protocol':'Icom','LocalAddress':'127.0.0.1','LocalPort':14021,'GatewayAddress':'127.0.0.1','GatewayPort':14020},
        'POCSAG Network': {'Enable':int('POCSAG' in m),'LocalAddress':'127.0.0.1','LocalPort':3800,'GatewayAddress':'127.0.0.1','GatewayPort':4800},
        'FM Network': {'Enable':0,'LocalAddress':'127.0.0.1','LocalPort':3810,'GatewayAddress':'127.0.0.1','GatewayPort':4810},
    }
    return ini(sections)

def render_dmr(c):
    rx = str(round(float(c['rx_mhz']) * 1000000)); tx = str(round(float(c['tx_mhz']) * 1000000))
    sections = {
        'General': {'Id':c['dmr_id'],'Timeout':10,'RptAddress':'127.0.0.1','RptPort':62032,
                    'LocalAddress':'127.0.0.1','LocalPort':62031,'RuleTrace':0,'Daemon':0,'Debug':0},
        'Log': {'DisplayLevel':1,'MQTTLevel':0},
        'Voice': {'Enabled':0},
        'Info': {'Callsign':c['callsign'],'TXFrequency':tx,'RXFrequency':rx,'Power':1,'ColorCode':c['color_code'],
                 'Duplex':int(c.get('duplex',False)),'Slot1':1,'Slot2':1,'Latitude':0,'Longitude':0,'Location':'Not specified','Description':'KMD HOTSPOT SOFTWARE'},
        'XLX Network': {'Enabled':0},
    }
    for i in range(1, 6):
        profiles = c['profiles']
        if i > len(profiles):
            sections[f'DMR Network {i}'] = {'Enabled':0}
            continue
        p = profiles[i-1]
        vals = {'Enabled':int(p['enabled']),'Name':p['network'].replace(' ','_'), 'Address':p['host'],
                'Port':p['port'],'Password':p['password'],'Location':0,'Debug':0}
        if p.get('ssid'):
            vals['Id'] = str(c['dmr_id']) + p['ssid']
        rules = [r for r in c['routes'] if r['profile_id'] == p['id']]
        # DMRGateway only passes traffic matched by rewriting rules. Each route is a
        # one-to-one RF TG -> remote TG mapping, NOT a cross-network audio fanout.
        for j, r in enumerate(rules):
            rf, net = route_numbers(p,r)
            vals[f'TGRewrite{j}'] = f"{r['slot']},{rf},{r['slot']},{net},1"
        sections[f'DMR Network {i}'] = vals
    return ini(sections)

def render_ysf(c):
    rx = str(round(float(c['rx_mhz']) * 1000000)); tx = str(round(float(c['tx_mhz']) * 1000000))
    return ini({'General': {'Callsign':c['callsign'],'Suffix':'ND','Id':c['dmr_id'], 'RptAddress':'127.0.0.1','RptPort':3200,
                            'LocalAddress':'127.0.0.1','LocalPort':4200,'Daemon':0},
                'Info':{'RXFrequency':rx,'TXFrequency':tx,'Power':1,'Latitude':0,'Longitude':0,'Name':'KMD Hotspot',
                        'Description':'KMD HOTSPOT SOFTWARE'},
                'Log':{'DisplayLevel':1,'MQTTLevel':0},
                'Network':{'Startup':ysf_destination(c.get('ysf_type','legacy'),c['ysf_startup']),'InactivityTimeout':10,'Reconnect':0,'Revert':0},
                'YSF Network':{'Enable':1,'Port':42000,'Hosts':str(ETC/'YSFHosts.json'),'ReloadTime':60},
                'FCS Network':{'Enable':1,'Rooms':str(ETC/'FCSRooms.txt'),'Port':42001}})

def render_p25(c):
    return ini({'General':{'Callsign':c['callsign'],'RptAddress':'127.0.0.1','RptPort':32010,'LocalPort':42020,'Daemon':0},
                'Log':{'DisplayLevel':1,'MQTTLevel':0},'Voice':{'Enabled':0},
                'Network':{'Port':42010,'HostsFile1':str(ETC/'P25Hosts.json'),'HostsFile2':str(ETC/'P25Hosts.txt'),
                           'ReloadTime':60,'Static':','.join(encode(n,c.get('p25_prefix',''),65535) for n in c['p25_static']),'RFHangTime':120,'NetHangTime':60}})

def render_nxdn(c):
    rx = str(round(float(c['rx_mhz']) * 1000000)); tx = str(round(float(c['tx_mhz']) * 1000000))
    return ini({'General':{'Callsign':c['callsign'],'Suffix':'NXDN','RptProtocol':'Icom',
                           'RptAddress':'127.0.0.1','RptPort':14021,'LocalPort':14020,'Daemon':0},
                'Info':{'RXFrequency':rx,'TXFrequency':tx,'Power':1,'Latitude':0,'Longitude':0,'Name':'KMD Hotspot',
                        'Description':'KMD HOTSPOT SOFTWARE'},
                'Log':{'DisplayLevel':1,'MQTTLevel':0},'Voice':{'Enabled':0},
                'Network':{'Port':14050,'HostsFile1':str(ETC/'NXDNHosts.json'),'HostsFile2':str(ETC/'NXDNHosts.txt'),
                           'ReloadTime':60,'Static':','.join(encode(n,c.get('nxdn_prefix',''),65535) for n in c['nxdn_static']),'RFHangTime':120,'NetHangTime':60}})

def render(c):
    validate(c)
    if c.get('must_change_password'): raise RadioError('Change the default password before enabling RF services')
    from .external import dapnet_sections, dstar_sections
    return {'DAPNETGateway.ini':ini(dapnet_sections(c)), 'DStarGateway.ini':ini(dstar_sections(c)), 'MMDVM-Host.ini':render_host(c),'DMRGateway.ini':render_dmr(c),
            'YSFGateway.ini':render_ysf(c),'P25Gateway.ini':render_p25(c),'NXDNGateway.ini':render_nxdn(c)}

def atomic_write(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.kmd-', dir=path.parent)
    try:
        os.fchmod(fd, 0o640)
        try: os.fchown(fd, -1, grp.getgrnam('kmd').gr_gid)
        except KeyError: pass
        with os.fdopen(fd,'w') as f:
            f.write(contents); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)

def desired_services(c):
    return ({'kmd-dstargateway'} if 'D-Star' in c['modes'] and c.get('dstar_gateway_host','127.0.0.1')=='127.0.0.1' else set()) | {'kmd-mmdvmhost'} | {GATEWAYS[m] for m in c['modes'] if m in GATEWAYS} | ({'kmd-dtmf'} if c['dtmf_enabled'] else set())

def apply(c):
    rendered = render(c)
    from .autocal import effective
    rendered['MMDVM-Host.ini'] = effective(rendered['MMDVM-Host.ini'])
    wanted = desired_services(c)
    # Validate installed service files before changing anything.
    for s in wanted:
        r=run(['systemctl','cat',s+'.service'],check=False)
        if r.returncode: raise RadioError(f'Missing {s} service. Install radio binaries and units first')
    ETC.mkdir(parents=True, exist_ok=True)
    previous = {name: (ETC/name).read_bytes() if (ETC/name).exists() else None for name in rendered}
    try:
        for name, contents in rendered.items(): atomic_write(ETC/name, contents)
        # Stop disabled gateways before restarting enabled ones.
        for s in SERVICES[1:]:
            if s not in wanted: run(['systemctl','disable','--now',s+'.service'])
        for s in SERVICES[1:]:
            if s in wanted:
                run(['systemctl','enable',s+'.service'])
                if s == 'kmd-dtmf' and run(['systemctl','is-active','--quiet',s+'.service'],check=False).returncode == 0: continue
                run(['systemctl','restart',s+'.service'])
        run(['systemctl','enable','kmd-mmdvmhost.service'])
        run(['systemctl','restart','kmd-mmdvmhost.service'])
        for s in wanted:
            if run(['systemctl','is-active','--quiet',s+'.service'],check=False).returncode:
                raise RadioError(f'{s} failed to stay active; inspect journal')
    except Exception:
        for name, old in previous.items():
            if old is None: (ETC/name).unlink(missing_ok=True)
            else: atomic_write(ETC/name, old.decode('utf-8'))
        for s in wanted:
            run(['systemctl','restart',s+'.service'],check=False)
        raise
    return {'ok':True,'running':sorted(wanted),'message':'Applied to MMDVMHost and enabled gateways'}

def status():
    services = {}
    for s in SERVICES:
        r = run(['systemctl','is-active',s+'.service'],check=False)
        services[s] = (r.stdout.strip() or 'unknown')[:30]
    serial = sorted(str(p) for pat in ('ttyAMA*','ttyACM*','ttyUSB*','serial*') for p in Path('/dev').glob(pat))
    return {'services':services,'serial_devices':serial[:25]}

def logs(service):
    if service not in SERVICES: raise RadioError('Unknown service')
    r=run(['journalctl','-u',service+'.service','-n','50','--no-pager','--output=short-iso'],check=False)
    return (r.stdout or r.stderr)[-14000:]
