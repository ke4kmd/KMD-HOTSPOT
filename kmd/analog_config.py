"""Validation for optional analog audio and key-up signaling configuration."""
import re
from .analog import FORMATS, SIGNALS

DEFAULTS = {'analog_enabled':False,'analog_device':'default','analog_gain':1.0,
            'vocoder_type':'none','id_signal':'off','id_wav_path':'',
            'id_when':'ptt-start','id_delay_ms':200,'analog_target':'none'}

def validate_analog(c):
    if not isinstance(c.get('analog_enabled',False),bool): raise ValueError('Invalid analog enabled flag')
    if not re.fullmatch(r'[A-Za-z0-9:,_./-]{1,80}',str(c.get('analog_device','default'))): raise ValueError('Invalid analog ALSA device')
    try: gain=float(c.get('analog_gain',1))
    except (TypeError,ValueError): raise ValueError('Invalid audio gain')
    if not 0 <= gain <= 4: raise ValueError('Analog gain must be 0..4')
    if c.get('vocoder_type','none') not in FORMATS: raise ValueError('Unsupported vocoder adapter')
    if c.get('id_signal','off') not in SIGNALS: raise ValueError('Unsupported ID burst format')
    if c.get('id_when','ptt-start') not in ('ptt-start','off'): raise ValueError('Invalid ID timing')
    if not 0 <= int(c.get('id_delay_ms',200)) <= 2000: raise ValueError('ID delay must be 0..2000 ms')
    if c.get('analog_target','none') not in ('none','external-gateway'): raise ValueError('Invalid analog target')
    wav=str(c.get('id_wav_path',''))
    if wav and (not re.fullmatch(r'/var/lib/kmd-hotspot/id-tones/[A-Za-z0-9_.-]+\.wav',wav) or '..' in wav):
        raise ValueError('ID WAV must be under /var/lib/kmd-hotspot/id-tones/')
    if c.get('id_signal','off')!='off' and not wav: raise ValueError('Choose a validated recorded signaling WAV')
    return c
