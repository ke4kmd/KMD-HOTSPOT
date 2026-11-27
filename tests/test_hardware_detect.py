import tempfile
import unittest
from pathlib import Path
from kmd.hardware_detect import inventory

class InventoryTests(unittest.TestCase):
    def test_pi_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'model').write_bytes(b'Raspberry Pi Zero W Rev 1.1\0')
            (root/'compatible').write_bytes(b'raspberrypi,model-zero-w\0')
            (root/'dev').mkdir()
            (root/'dev'/'ttyAMA0').touch()
            result=inventory(root/'model',root/'compatible',root/'dev')
            self.assertEqual(result['family'],'Zero')
            self.assertEqual(result['mmdvm_board'],'unidentified')
            self.assertFalse(result['firmware_auto_flash'])
    def test_unknown(self):
        result=inventory('/not-present','/not-present',Path('/not-present'))
        self.assertEqual(result['family'],'unknown')
