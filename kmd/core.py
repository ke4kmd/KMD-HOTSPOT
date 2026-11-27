"""MMDVMHost integration: generates config overrides without guessing gateway secrets."""
import configparser, io, ipaddress, re
from pathlib import Path

MODES = {'DMR':'DMR','D-STAR':'D-Star','YSF':'System Fusion','P25':'P25','NXDN':'NXDN','M17':'M17'}
NETWORKS = {'DMR':['TGIF','BrandMeister','DMR+','FreeDMR','Custom DMR'], 'D-STAR':['REF','XRF','DCS','XLX'], 'YSF':['YSF Reflector','FCS'], 'P25':['P25 Reflector'], 'NXDN':['NXDN Reflector'], 'M17':['M17 Reflector']}
# Each mode needs its own external gateway. DMRGateway is one DMR routing option.
GATEWAYS={'DMR':'DMRGateway','D-STAR':'ircDDBGateway','YSF':'YSFGateway','P25':'P25Gateway','NXDN':'NXDNGateway','M17':'M17Gateway'}
VALID_CALL = re.compile(r'^[A-Z0-9/]{3,16}$')
VALID_HOST = re.compile(r'^[A-Za-z0-9][A-Za-z0-9.-]{0,251}[A-Za-z0-9]$')

def validate_radio(d):
    callsign=str(d.get('callsign','')).strip().upper()
    if not VALID_CALL.fullmatch(callsign): raise ValueError('Valid amateur callsign required')
    try: mhz=float(d.get('frequency',''))
    except (TypeError,ValueError): raise ValueError('Frequency must be MHz')
    if not 28 <= mhz <= 1300: raise ValueError('Frequency outside supported configuration range (28–1300 MHz)')
    if d.get('mode') not in MODES: raise ValueError('Mode not supported by this adapter')
    if d.get('network') not in NETWORKS[d['mode']]: raise ValueError('Invalid network')
    dmr=str(d.get('dmr_id','')).strip()
    if d['mode']=='DMR' and (not dmr.isdigit() or not 1<=len(dmr)<=9): raise ValueError('Valid registered numeric DMR ID required')
    port=str(d.get('modem_port','/dev/ttyAMA0'))
    if not re.fullmatch(r'/dev/(tty[A-Za-z0-9]+|serial[0-9]+|serial/by-id/[A-Za-z0-9_.-]+)',port): raise ValueError('Invalid serial port')
    return dict(callsign=callsign,frequency=f'{mhz:.6f}',dmr_id=dmr,mode=d['mode'],network=d['network'],modem_port=port,server=str(d.get('server','')).strip()[:253])

def update_ini(existing, radio):
    """Change only known MMDVMHost keys; retain preconfigured modem/network details."""
    cfg=configparser.ConfigParser(interpolation=None,strict=False,delimiters=('=',))
    cfg.optionxform=str
    cfg.read_string(existing)
    def put(section,key,value):
        if not cfg.has_section(section):cfg.add_section(section)
        cfg.set(section,key,str(value))
    freq=str(round(float(radio['frequency'])*1_000_000))
    for key,value in [('Callsign',radio['callsign']),('Id',radio['dmr_id'] or '0'),('RXFrequency',freq),('TXFrequency',freq)]:put('General',key,value)
    put('Modem','Port',radio['modem_port'])
    for mode,section in MODES.items():
        # MMDVMHost versions differ; only enable sections that already exist.
        if cfg.has_section(section):put(section,'Enable','1' if mode==radio['mode'] else '0')
    # Never overwrite DMR Network Address or credentials: gateway configuration is external.
    out=io.StringIO();cfg.write(out);return out.getvalue()

def service_status(names, run):
    return {name:run(['systemctl','is-active',name],check=False).stdout.strip() for name in names}
