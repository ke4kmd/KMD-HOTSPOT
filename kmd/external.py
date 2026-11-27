"""Gateway configuration for upstream DStarGateway and DAPNETGateway."""
import re

def reflector(c):
    n=c.get('dstar_number',''); family=c.get('dstar_family','REF'); module=c.get('dstar_ref_module','C')
    if family not in ('REF','XRF','DCS','XLX') or not re.fullmatch('[A-Z]',module): raise ValueError('Invalid reflector family/module')
    if not n: return ''
    if not re.fullmatch('[0-9]{1,3}',n): raise ValueError('Enter a 1–3 digit D-Star reflector number')
    return family+n.zfill(3)+' '+module

def validate_extra(c,strict,error):
    try:
        reflector(c)
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}',c.get('dapnet_host','dapnet.afu.rwth-aachen.de')): raise ValueError('Invalid DAPNET host')
        if not 1<=int(c.get('dapnet_port','43434'))<=65535: raise ValueError('Invalid DAPNET port')
        key=c.get('dapnet_key','')
        if key and not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',key): raise ValueError('Invalid DAPNET key')
        freq=c.get('pocsag_mhz','')
        if freq and not 420<=float(freq)<=450: raise ValueError('Paging frequency must be within 420–450 MHz; verify local authorization')
        if strict and 'POCSAG' in c['modes'] and (not key or not freq): raise ValueError('POCSAG requires DAPNET key and explicit paging TX frequency')
    except (ValueError,TypeError) as e: raise error(str(e)) from e

def dapnet_sections(c):
    return {'General':{'Callsign':c['callsign'],'RptAddress':'127.0.0.1','RptPort':3800,'LocalAddress':'127.0.0.1','LocalPort':4800,'Daemon':0},'Log':{'DisplayLevel':2,'MQTTLevel':0},'DAPNET':{'Address':c.get('dapnet_host','dapnet.afu.rwth-aachen.de'),'Port':c.get('dapnet_port','43434'),'AuthKey':c.get('dapnet_key',''),'Debug':0}}

def dstar_sections(c):
    return {'General':{'Type':'Hotspot','Callsign':c['callsign'],'HBAddress':'127.0.0.1','HBPort':20010,'Voice':0},'Repeater 1':{'Enabled':1,'Band':c.get('dstar_module','C'),'Address':'127.0.0.1','Port':20011,'Type':'HB','Reflector':reflector(c),'ReflectorAtStartup':int(bool(reflector(c))),'ReflectorReconnect':'Never','Frequency':c['tx_mhz'],'Offset':float(c['rx_mhz'])-float(c['tx_mhz'])},'Dextra':{'Enabled':1},'D-Plus':{'Enabled':1,'Login':c['callsign']},'DCS':{'Enabled':1},'XLX':{'Enabled':1},'APRS':{'Enabled':0},'Remote Commands':{'Enabled':0},'Log':{'DisplayLevel':2,'MQTTLevel':0},'Paths':{'Data':'/usr/local/share/dstargateway.d/'},'Hosts Files':{'HostsFiles':'/var/lib/kmd-hotspot/dstar-hosts/','CustomHostsfiles':'/etc/kmd-hotspot/dstar-hosts/'},'Daemon':{'Daemon':0}}
