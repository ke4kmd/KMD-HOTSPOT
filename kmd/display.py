"""Optional local screen renderer. Does not touch RF control or flash firmware.

Supported example wiring: SSD1306 I2C at 0x3c; ST7789 240x240 SPI
using luma.lcd default DC/RST pin configuration. Hardware validation required.
"""
import time
import os
import json
import re
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import urlopen
from pathlib import Path
from .config import load
from .monitor import activity

VERSION = '6.0.7'

@lru_cache(maxsize=256)
def station_profile(call, hour):
    """Cache lookups outside the RF process. Only accept an exact callsign."""
    if not re.fullmatch(r'[A-Z0-9/]{3,15}',call):
        return {}
    try:
        url='https://radioid.net/api/dmr/user/?'+urlencode({'callsign':call})
        with urlopen(url,timeout=2) as response:
            records=json.loads(response.read(131072)).get('results',[])
        match=next((r for r in records if r.get('callsign','').upper()==call),{})
        return {key:str(match[key])[:48] for key in ('first_name','city','county','country') if match.get(key)}
    except (OSError,ValueError,TypeError,AttributeError):
        return {}

def screen_content(settings, stations):
    active = next((x for x in stations if x.get('is_transmitting')), None)
    mode = (active or {}).get('mode') or ', '.join(settings.get('modes', [])) or 'Idle'
    call = (active or {}).get('callsign') or 'Listening'
    country = (active or {}).get('country') or ''
    return {'version': VERSION, 'mode': mode, 'callsign': call, 'country': country,
            **{key:(active or {}).get(key) for key in ('first_name','city','county','timeslot','talkgroup')},
            'transmitting': bool(active)}

def draw_frame(content, size=(128,64), color=False, rotation=0):
    from PIL import Image, ImageDraw, ImageFont
    # Compose at native orientation, rotate before sending to the device.
    w,h=size
    im=Image.new('RGB' if color else '1', (w,h), '#858585' if color else 0)
    d=ImageDraw.Draw(im)
    fg='black' if color else 1
    if color: d.rectangle((0,0,w,29), fill='#00baff')
    d.text((4,3),'KMD HOTSPOT v'+content['version'],fill=fg)
    d.text((4,34 if h>=100 else 17),'Mode: '+content['mode'][:20],fill=fg)
    d.text((4,58 if h>=100 else 30),('TX: ' if content['transmitting'] else 'RX: ')+content['callsign'][:19],fill=fg)
    if content.get('country'):
        country = str(content['country']).upper().strip()
        d.text((4,82 if h>=100 else 45),'Country: '+country[:16],fill=fg)
        if color and len(country)==2 and country.isalpha():
            flag=flag_image(country, 64, 42)
            if flag is not None and w>=160 and h>=110:
                im.paste(flag,(w-flag.width-5, h-flag.height-5))

    details = [('TS', 'timeslot'), ('TG', 'talkgroup'), ('Name','first_name'),
               ('City','city'), ('County','county')]
    rows = [label+' '+str(content[key]) for label,key in details if content.get(key)]
    top = (101 if content.get('country') else 78) if h>=100 else (49 if content.get('country') else 44)
    capacity = max(1, (h-top)//13)
    if len(rows)>capacity:
        page = int(time.time()//3) % ((len(rows)+capacity-1)//capacity)
        rows = rows[page*capacity:(page+1)*capacity]
    for index,line in enumerate(rows):
        d.text((4,top+13*index),line,fill=fg)
    if rotation: im=im.rotate(rotation,expand=False)
    return im

def flag_image(country, width=64, height=42):
    """Render a real flag only from a locally supplied ISO-3166 alpha-2 code.

    PNGs are optional local assets at static/flags/XX.png. Never infer a country
    from a callsign, and never fetch arbitrary network images in the display loop.
    """
    from PIL import Image
    if len(country)!=2 or not country.isascii() or not country.isalpha(): return None
    root=Path(__file__).resolve().parent.parent/'static'/'flags'
    file=root/(country.upper()+'.png')
    if not file.is_file(): return None
    with Image.open(file) as im:
        return im.convert('RGB').resize((width,height))


def detect_display():
    """Conservative auto-detection. Only I2C SSD1306 at 0x3c is a candidate.

    An I2C ACK alone cannot identify a controller, so automatic selection is
    reported as a candidate, not proof. SPI displays cannot be reliably probed.
    """
    try:
        from smbus2 import SMBus
        with SMBus(1) as bus:
            try:
                bus.read_byte(0x3c)
                return 'ssd1306-i2c'
            except OSError: pass
    except (ImportError, OSError, PermissionError): pass
    return 'none'


def effective_driver(settings):
    driver=settings.get('display_driver','none')
    return detect_display() if driver=='auto' else driver


def run():
    device=None; key=None
    while True:
        try:
            settings=load()
            driver=effective_driver(settings)
            enabled=settings.get('display_enabled',False)
            if not enabled or driver=='none':
                device=None; key=None; time.sleep(10); continue
            if key!=driver or device is None:
                from luma.core.interface.serial import i2c, spi
                if driver=='ssd1306-i2c':
                    from luma.oled.device import ssd1306
                    device=ssd1306(i2c(port=1,address=0x3c),width=128,height=64)
                elif driver=='sh1106-i2c':
                    from luma.oled.device import sh1106
                    device=sh1106(i2c(port=1,address=0x3c),width=128,height=64)
                elif driver=='st7735-spi':
                    from luma.lcd.device import st7735
                    device=st7735(spi(port=0,device=0),width=128,height=160)
                elif driver in ('st7789-spi','st7735-spi'):
                    from luma.lcd.device import st7789
                    device=st7789(spi(port=0,device=0),width=240,height=240)
                else: raise ValueError('Unsupported display')
                key=driver
            info=screen_content(settings,activity().get('stations',[]))
            if info['transmitting'] and info['mode'] in ('DMR','NXDN'):
                profile=station_profile(info['callsign'],int(time.time()//3600))
                info.update({k:v for k,v in profile.items() if not info.get(k)})
            im=draw_frame(info, (device.width,device.height),driver in ('st7789-spi','st7735-spi'),settings.get('display_rotation',0))
            device.display(im)
        except Exception as exc:
            # Never crash MMDVMHost or take over a modem on display failures.
            print('KMD display: '+str(exc),flush=True)
            device=None;key=None
        time.sleep(3)

if __name__=='__main__': run()
