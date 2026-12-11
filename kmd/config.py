"""Validation and durable configuration storage shared by UI and root helper."""
import json
import os
import re
import tempfile
from pathlib import Path
from werkzeug.security import generate_password_hash
from .prefixes import prefix, encode, route_numbers
from .analog_config import DEFAULTS as ANALOG_DEFAULTS, validate_analog

DATA = Path(os.getenv('KMD_DATA', '/var/lib/kmd-hotspot'))
FILE = DATA / 'settings.json'
MODES = ('DMR', 'D-Star', 'YSF', 'P25', 'NXDN', 'POCSAG', 'FM')
DMR_NETWORKS = ('TGIF', 'AmComm', 'BrandMeister', 'DMR+', 'FreeDMR', 'MARC', 'HBLink', 'Custom DMR')
GATEWAYS = {'DMR':'kmd-dmrgateway', 'YSF':'kmd-ysfgateway', 'P25':'kmd-p25gateway', 'NXDN':'kmd-nxdngateway','POCSAG':'kmd-dapnetgateway'}
CALLSIGN = re.compile(r'^[A-Z0-9]{1,3}[0-9][A-Z0-9]{1,5}(?:/[A-Z0-9]{1,4})?$', re.I)
HOST = re.compile(r'^(?=.{1,253}$)[A-Za-z0-9][A-Za-z0-9.-]*$')
PROFILE_ID = re.compile(r'^[a-z0-9-]{1,40}$')
DIGITS = re.compile(r'^\d{3}$')

class Invalid(ValueError):
    pass

EXTRA_GATEWAY_DEFAULTS = {'asl_node':'', 'dapnet_host': 'dapnet.afu.rwth-aachen.de', 'dapnet_port': '43434', 'dapnet_key': '', 'pocsag_mhz': '', 'dstar_family': 'REF', 'dstar_number': '', 'dstar_ref_module': 'C'}

GATEWAY_CREDENTIALS = ("REF", "XRF", "DCS", "XLX", "YSF", "FCS", "P25", "NXDN", "DAPNET", "FM")

def secret_value(value):
    if not isinstance(value, str) or len(value)>2048 or any(ord(ch)<32 or ord(ch)==127 for ch in value):
        raise Invalid("Invalid credential")
    return value

def defaults():
    return {
        'username': 'pi-star',
        'password_hash': generate_password_hash(os.getenv('KMD_INITIAL_PASSWORD', 'raspberry')),
        'must_change_password': True,
        'callsign': '', 'dmr_id': '', 'rx_mhz': '438.8000', 'tx_mhz': '438.8000',
        'duplex': False, 'rx_offset': 0, 'tx_offset': 0, 'rssi_reference': None,
        'modem_port': '/dev/ttyAMA0', 'color_code': 1, 'nac': 293, 'ran': 1,
        'modes': ['DMR'], 'display_enabled': True, 'display_driver': 'auto', 'display_rotation': 0, 'profiles': [], 'routes': [],
        'dtmf_enabled': False, 'dtmf_device': 'default',
        'ysf_startup': '', 'ysf_type':'legacy', 'dstar_module':'C', 'dstar_gateway_host':'127.0.0.1', 'p25_prefix':'', 'nxdn_prefix':'', 'p25_static': [], 'nxdn_static': [],
        'updated': None, 'gateway_credentials': {},
        **ANALOG_DEFAULTS, **EXTRA_GATEWAY_DEFAULTS,
    }

def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.kmd-', dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def load():
    if not FILE.exists():
        atomic_json(FILE, defaults())
    c=json.loads(FILE.read_text())
    for k,v in {'duplex':False,'rx_offset':0,'tx_offset':0,'rssi_reference':None,'ysf_type':'legacy','dstar_module':'C','dstar_gateway_host':'127.0.0.1'}.items(): c.setdefault(k,v)
    for k,v in EXTRA_GATEWAY_DEFAULTS.items(): c.setdefault(k,v)
    for k,v in {'display_enabled':True,'display_driver':'auto','display_rotation':0}.items(): c.setdefault(k,v)
    return c

def save(c):
    validate(c, strict=False)
    atomic_json(FILE, c)

def validate(c, strict=True):
    if not isinstance(c, dict): raise Invalid('Settings must be an object')
    if c.get('asl_node') and not re.fullmatch(r'[0-9]{4,7}',str(c['asl_node'])): raise Invalid('Invalid AllStarLink node number')
    if type(c.get('display_enabled',False)) is not bool: raise Invalid('Display enabled must be boolean')
    if c.get('display_driver','none') not in ('none','auto','ssd1306-i2c','sh1106-i2c','st7735-spi','st7789-spi'): raise Invalid('Unsupported display driver')
    if type(c.get('display_rotation',0)) is not int or c['display_rotation'] not in (0,90,180,270): raise Invalid('Display rotation must be 0, 90, 180 or 270')
    if c.get('username') != 'pi-star': raise Invalid('Unsupported username')
    if not isinstance(c.get('modes'), list) or not c['modes'] or any(m not in MODES for m in c['modes']):
        raise Invalid('Choose supported radio modes')
    if not isinstance(c.get('profiles'), list) or len(c['profiles']) > 5: raise Invalid('DMRGateway allows up to five DMR networks')
    if not isinstance(c.get('routes'), list) or len(c['routes']) > 50: raise Invalid('Too many routes')
    for f in ('rx_mhz', 'tx_mhz'):
        try: hz = int(round(float(c.get(f, '')) * 1000000))
        except (ValueError, TypeError): raise Invalid('Invalid frequency')
        if not 100000000 <= hz <= 1000000000: raise Invalid('Frequency must be 100–1000 MHz; check local band plan')
    if not isinstance(c.get('duplex',False),bool): raise Invalid('Duplex must be true or false')
    if c.get('duplex') and round(float(c['rx_mhz'])*1e6)==round(float(c['tx_mhz'])*1e6): raise Invalid('Duplex requires separate RX and TX frequencies')
    for k in ('rx_offset','tx_offset'):
        if type(c.get(k,0)) is not int or not -3000 <= c.get(k,0) <= 3000: raise Invalid('Offsets must be integer Hz, ±3000 maximum')
    ref=c.get('rssi_reference')
    if ref is not None and (type(ref) not in (int,float) or not -150 <= ref <= 0): raise Invalid('RSSI reference must be between -150 and 0 dBm')
    port = c.get('modem_port', '')
    if not isinstance(port, str) or not re.fullmatch(r'/dev/(?:tty[A-Za-z0-9._-]+|serial[0-9]+|serial/by-id/[A-Za-z0-9._:+-]+)', port):
        raise Invalid('Modem must be an allowed /dev/tty* or /dev/serial* or /dev/serial/by-id/* device')
    if not 1 <= int(c.get('color_code', 0)) <= 15: raise Invalid('DMR color code 1–15 required')
    if not 0 <= int(c.get('nac', -1)) <= 4095: raise Invalid('P25 NAC 0–4095 required')
    if not 0 <= int(c.get('ran', -1)) <= 63: raise Invalid('NXDN RAN 0–63 required')
    creds=c.get('gateway_credentials',{})
    if not isinstance(creds,dict) or any(k not in GATEWAY_CREDENTIALS for k in creds): raise Invalid('Unknown gateway credential profile')
    for entry in creds.values():
        if not isinstance(entry,dict) or set(entry)-{'api_key','password'}: raise Invalid('Invalid gateway credentials')
        for value in entry.values(): secret_value(value)
    ids = set(); codes = set()
    for p in c['profiles']:
        if not isinstance(p, dict): raise Invalid('Invalid network profile')
        pid = p.get('id', '')
        if not PROFILE_ID.fullmatch(str(pid)) or pid in ids: raise Invalid('Profile ID invalid or duplicated')
        ids.add(pid)
        if p.get('network') not in DMR_NETWORKS: raise Invalid('Unknown DMR network type')
        suffix = p.get('ssid', '')
        if suffix and not re.fullmatch(r'[0-9]{2}', suffix):
            raise Invalid('Hotspot SSID must be two digits (00–99)')
        if suffix and (strict or c.get('dmr_id')) and not re.fullmatch(r'[0-9]{7}', str(c.get('dmr_id',''))):
            raise Invalid('Use your seven-digit registered DMR ID with a hotspot SSID')
        if not HOST.fullmatch(str(p.get('host', ''))): raise Invalid('Enter valid server hostname/IP')
        if not 1 <= int(p.get('port', 0)) <= 65535: raise Invalid('Invalid server port')
        if len(str(p.get('password', ''))) > 120 or any(x in str(p.get('password', '')) for x in '\r\n\0'):
            raise Invalid('Invalid network password')
        secret_value(p.get('api_key',''))
        try:
            prefix(p.get('rf_prefix','')); prefix(p.get('network_prefix',''))
        except ValueError as e: raise Invalid(str(e))
        code = p.get('dtmf', '')
        if code:
            if not DIGITS.fullmatch(str(code)) or code in codes: raise Invalid('DTMF codes must be unique 3-digit numbers')
            codes.add(code)
        if not isinstance(p.get('enabled'), bool): raise Invalid('Enabled must be true/false')
    seen = set()
    for r in c['routes']:
        if not isinstance(r, dict) or r.get('profile_id') not in ids: raise Invalid('Route refers to unknown profile')
        for k in ('rf_tg', 'network_tg'):
            if not str(r.get(k, '')).isdigit() or not 1 <= int(r[k]) <= 16777215: raise Invalid('Talkgroups must be numeric 1–16777215')
        slot = int(r.get('slot', 0))
        if slot not in (1, 2): raise Invalid('DMR time slot must be 1 or 2')
        try: rf, net = route_numbers(next(p for p in c['profiles'] if p['id']==r['profile_id']),r)
        except ValueError as e: raise Invalid(str(e))
        key = (slot, int(rf))
        if key in seen: raise Invalid('Conflicting RF talkgroup/slot routes across networks')
        seen.add(key)
    for key in ('p25_static','nxdn_static'):
        if not isinstance(c.get(key), list) or len(c[key]) > 20: raise Invalid('Invalid reflector list')
        if any(not str(n).isdigit() or not 1 <= int(n) <= 65535 for n in c[key]):
            raise Invalid('P25/NXDN reflector IDs must be numeric 1–65535')
        try:
            prefix(c.get(key.replace('_static','_prefix'),''))
            for n in c[key]: encode(n,c.get(key.replace('_static','_prefix'),''),65535)
        except ValueError as e: raise Invalid(str(e))
    if not isinstance(c.get('ysf_startup'), str) or len(c['ysf_startup']) > 64 or any(x in c['ysf_startup'] for x in '\r\n;[]='):
        raise Invalid('Invalid YSF startup reflector')
    from .external import validate_extra
    validate_extra(c, strict, Invalid)
    from .gateway_formats import ysf_destination
    try: ysf_destination(c.get('ysf_type','legacy'),c['ysf_startup'])
    except ValueError as e: raise Invalid(str(e))
    if c.get('dstar_module','C') not in ('A','B','C','D'): raise Invalid('Invalid D-Star module')
    if not HOST.fullmatch(str(c.get('dstar_gateway_host','127.0.0.1'))): raise Invalid('Invalid D-Star gateway host')
    if not isinstance(c.get('dtmf_enabled'), bool): raise Invalid('Invalid DTMF setting')
    device = c.get('dtmf_device','default')
    if not re.fullmatch(r'[A-Za-z0-9:,_./-]{1,80}', str(device)): raise Invalid('Invalid ALSA device')
    validate_analog(c)
    if strict:
        if not CALLSIGN.fullmatch(c.get('callsign','')): raise Invalid('Enter a valid amateur callsign')
        if not str(c.get('dmr_id','')).isdigit() or not 1 <= int(c['dmr_id']) <= 999999999: raise Invalid('Enter your registered DMR/repeater ID')
        if 'DMR' in c['modes'] and not any(p['enabled'] for p in c['profiles']):
            raise Invalid('Enable at least one DMR server profile before applying')
    return c

def public(c):
    d = {k:v for k,v in c.items() if k not in ('password_hash','dapnet_key','gateway_credentials')}
    d['profiles'] = [{k:v for k,v in p.items() if k not in ('password','api_key')} | {'has_password': bool(p.get('password')), 'has_api_key': bool(p.get('api_key'))} for p in c['profiles']]
    d['gateway_credentials']={k:{'has_password':bool(v.get('password')),'has_api_key':bool(v.get('api_key'))} for k,v in c.get('gateway_credentials',{}).items()}
    return d

def activate(c, profile_id):
    if not any(p['id'] == profile_id for p in c['profiles']): raise Invalid('Unknown profile')
    for p in c['profiles']: p['enabled'] = (p['id'] == profile_id)
    return c
