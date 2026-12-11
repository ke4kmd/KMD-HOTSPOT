"""Best-effort, read-only MMDVM hardware and activity discovery.
Never invent remote station metadata. RSSI is local RF only.
"""
import os, re, subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

PORT_GLOBS=('/dev/serial/by-id/*','/dev/serial0','/dev/serial1','/dev/ttyACM*','/dev/ttyUSB*','/dev/ttyAMA*','/dev/ttyS*')
BOARD_HINTS=(('dvmega','DVMEGA'),('zumspot','ZUMspot'),('mmdvm_hs_dual','MMDVM_HS_Dual_Hat'),('mmdvm_hs','MMDVM_HS'),('jumbospot','JumboSpot'),('nano hotspot','Nano Hotspot'),('openspot','openSPOT'),('stm32','STM32 MMDVM'),('arduino','Arduino MMDVM'))

def detect_hardware():
    import glob
    devices={}
    for pattern in PORT_GLOBS:
        for port in glob.glob(pattern):
            real=os.path.realpath(port)
            if real in devices:
                devices[real]['aliases'].append(port)
                continue
            if not Path(real).exists(): continue
            label=Path(port).name
            sysdev=Path('/sys/class/tty')/Path(real).name/'device'
            try:
                for filename in ('product','manufacturer','interface'):
                    for ancestor in (sysdev.resolve(),*list(sysdev.resolve().parents)[:4]):
                        f=ancestor/filename
                        if f.is_file(): label+=' '+f.read_text(errors='replace').strip()[:90];break
            except OSError: pass
            guess=next((name for hint,name in BOARD_HINTS if hint in label.lower()),'Unknown MMDVM-compatible serial device')
            devices[real]={'port':port,'resolved_port':real,'aliases':[port],'description':label[:220],'model':guess,'verified':False}
    return sorted(devices.values(),key=lambda d:d['port'])[:64]

# Formats vary across MMDVMHost builds; parse only supported patterns.
START=re.compile(r'(?:received|transmitting|network)\s+(DMR|D-Star|YSF|P25|NXDN).*?(?:from|src|source)\s+([A-Z0-9/\-]{3,15})',re.I)
TG=re.compile(r'(?:TG|talkgroup|reflector|to)\s*[:#]?\s*(\d{2,8})',re.I)
RSSI=re.compile(r'RSSI\s*[:=]?\s*(-?\d{1,3})\s*dBm',re.I)

# A recent start record is not proof of an ongoing transmission. Only show a
# live meter while a recent start is observed, and expire it conservatively.
END=re.compile(r'(?:end of|end|ended|terminat(?:ed|ion)|transmission lost|lost|watchdog|timeout)\s+(?:DMR|D-Star|YSF|P25|NXDN)|(?:DMR|D-Star|YSF|P25|NXDN).*?(?:end of|end|ended|lost|timeout)',re.I)
STAMP=re.compile(r'^(\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:[+-]\d\d:?\d\d|Z)?)')
LIVE_SECONDS=8

def timestamp(line):
    m=STAMP.match(line)
    if not m: return None
    try:
        value=m.group(1).replace(' ','T').replace(',','.')
        dt=datetime.fromisoformat(value.replace('Z','+00:00'))
        return dt if dt.tzinfo else None
    except ValueError: return None

BER=re.compile(r'\bBER\s*[:=]?\s*(\d+(?:\.\d+)?)\s*%',re.I)

def parse_activity(lines, now=None, reference=None):
    """Preserve historical stations; flag *possible* overlap, never assert RF collision.

    A single MMDVM receiver generally cannot resolve two simultaneous RF stations.
    Overlap warnings are based solely on distinct, timestamped start events for the
    same mode/destination with no intervening end event.
    """
    now=now or datetime.now(timezone.utc)
    entries={}; active={}; overlaps=set()
    for line in lines[-1000:]:
        when=timestamp(line)
        if END.search(line):
            # Attribute summary only when exactly one candidate exists and timing is recent.
            if len(active)==1 and when is not None:
                k,started=next(iter(active.items()))
                if 0 <= (when-started).total_seconds() <= 180 and k in entries:
                    b=BER.search(line); r=RSSI.search(line)
                    if b and 0 <= float(b.group(1)) <= 100: entries[k]['ber_percent']=float(b.group(1))
                    if r: entries[k]['rssi_dbm']=int(r.group(1))
            active.clear(); overlaps.clear()
            continue
        m=START.search(line)
        if not m: continue
        tg=TG.search(line);rssi=RSSI.search(line)
        key=(m.group(1).upper(),m.group(2).upper(),tg.group(1) if tg else None)
        previous=entries.get(key)
        b=BER.search(line)
        slot=re.search(r'\bslot\s*([12])\b',line,re.I)
        record={'timeslot':slot.group(1) if slot else None,'mode':key[0],'callsign':key[1], 'talkgroup':key[2],
                'rssi_dbm':int(rssi.group(1)) if rssi else (previous or {}).get('rssi_dbm'),
                'ber_percent':float(b.group(1)) if b and 0 <= float(b.group(1)) <= 100 else None,
                'country':None,'first_name':None,'device':None,'audio_level':None,
                'last_transmit':when.isoformat() if when else None,
                'is_transmitting':False,'possible_double':False,'doubling_with':[],
                'raw':line[-300:]}
        entries[key]=record
        if when is None:
            active.clear(); overlaps.clear()
            continue
        # Discard stale candidates before evaluating overlapping starts.
        active={k:t for k,t in active.items() if 0 <= (when-t).total_seconds() <= LIVE_SECONDS}
        for other,started in active.items():
            if other != key and other[0] == key[0] and other[2] == key[2]:
                overlaps.add(tuple(sorted((key,other))))
        active[key]=when
    active={k:t for k,t in active.items() if 0 <= (now-t).total_seconds() <= LIVE_SECONDS}
    for key in active:
        if key in entries: entries[key]['is_transmitting']=True
    for a,b in overlaps:
        if a in active and b in active:
            entries[a]['possible_double']=True
            entries[b]['possible_double']=True
            entries[a]['doubling_with'].append(b[1])
            entries[b]['doubling_with'].append(a[1])
    for record in entries.values():
        r=record['rssi_dbm']
        record['signal_loss_db']=max(0,reference-r) if reference is not None and r is not None else None
    return list(entries.values())[-100:][::-1]


def connection_metadata(record, events):
    """Match only explicitly correlated provider events; never guess from ID."""
    matches=[e for e in events if isinstance(e,dict) and record.get('last_transmit') and all(e.get(k)==record.get(k) for k in ('callsign','mode','talkgroup','last_transmit'))]
    if len(matches)!=1: return
    e=matches[0]
    if e.get('source') not in ('TGIF','AmComm','BrandMeister','KMD'): return
    kind=e.get('kind')
    clients={'kmd':'KMD Hotspot','wpsd':'WPSD Hotspot','pi-star':'Pi-Star Hotspot','openspot':'openSPOT','mmdvm':'MMDVM Hotspot','qsoone':'QSOOne','voxdmr':'VoxDMR','droidstar':'DroidStar','dvswitch':'DVSwitch','bluedv':'BlueDV'}
    if kind=='repeater':
        call=str(e.get('repeater_callsign','')).upper()
        if not re.fullmatch(r'[A-Z0-9]{3,12}(?:-R)?',call): return
        label=call if call.endswith('-R') else call+'-R'
    elif kind in ('hotspot','mobile','computer'):
        label=clients.get(str(e.get('client','')).lower())
        if not label: return
    else: return
    version=str(e.get('version',''))
    record.update(device=label,connection_type=kind,connection_source=e['source'],connection_version=version if re.fullmatch(r'[A-Za-z0-9. _-]{1,32}',version) else '')

def activity(reference=None):
    path=os.getenv('KMD_MONITOR_LOG','')
    if path:
        allowed=Path(path).resolve()
        if not str(allowed).startswith(('/var/log/','/var/lib/kmd-hotspot/')):
            return {'stations':[],'source':'invalid log path','warning':'Log path must be in /var/log or /var/lib/kmd-hotspot'}
        try: lines=allowed.read_text(errors='replace').splitlines()[-300:]
        except OSError: lines=[]
        source=str(allowed)
    else:
        try:
            p=subprocess.run(['journalctl','-u','kmd-mmdvmhost','-n','300','--no-pager','--output=short-iso'],capture_output=True,text=True,timeout=4,check=False)
            lines=p.stdout.splitlines() if p.returncode==0 else []
        except (OSError,subprocess.TimeoutExpired): lines=[]
        source='kmd-mmdvmhost journal'
    stations=parse_activity(lines,reference=reference)
    for station in stations:
        station['device']='Unknown'
        station['connection_type']='unknown'
    return {'stations':stations,'source':source,
            'warning':'Live status is inferred from recent timestamped logs and expires after 8 seconds; old stations retain their last reading. Possible doubling is inferred from overlapping log start events; it cannot prove simultaneous RF transmissions. Only locally observed activity is shown. Network-wide station rosters, device, names, flags and audio metering require provider APIs or audio instrumentation.'}
