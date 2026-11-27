"""Conservative Raspberry Pi / hotspot hardware inventory.

Detection is advisory: MMDVM HATs and SPI displays often have no unique IDs.
Never flash firmware or enable a transmitter based on detection alone.
"""
from pathlib import Path
import json
import re

MODEL_PATH = Path('/proc/device-tree/model')
COMPAT_PATH = Path('/proc/device-tree/compatible')


def inventory(model_path=MODEL_PATH, compatible_path=COMPAT_PATH, dev_root=Path('/dev')):
    try:
        model = Path(model_path).read_bytes().replace(b'\0', b'').decode('utf-8', 'replace').strip()
    except OSError:
        model = 'Unknown'
    try:
        compatible = Path(compatible_path).read_bytes().replace(b'\0', b',').decode('utf-8', 'replace')
    except OSError:
        compatible = ''
    match = re.search(r'Raspberry Pi\s+(Zero 2|Zero|[1-5])', model, re.I)
    family = match.group(1) if match else 'unknown'
    uart = [str(p) for p in (dev_root/'serial0', dev_root/'ttyAMA0', dev_root/'ttyS0', dev_root/'ttyUSB0', dev_root/'ttyACM0') if p.exists()]
    spi = [str(p) for p in (dev_root/'spidev0.0', dev_root/'spidev0.1') if p.exists()]
    i2c = [str(p) for p in (dev_root/'i2c-1',) if p.exists()]
    return {'model':model, 'family':family, 'compatible':compatible,
            'uart_candidates':uart, 'spi_devices':spi, 'i2c_buses':i2c,
            'mmdvm_board':'unidentified', 'display':'requires confirmation',
            'firmware_auto_flash':False,
            'notes':'Presence of serial/SPI/I2C does not prove an attached modem or screen type.'}

if __name__ == '__main__':
    print(json.dumps(inventory(), indent=2))
