import unittest
from kmd.signal_meter import dbm_to_s_meter
class TestSignalMeter(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(dbm_to_s_meter(-73), 'S9')
        self.assertEqual(dbm_to_s_meter(-79), 'S8')
        self.assertEqual(dbm_to_s_meter(-63), 'S9+10')
        self.assertEqual(dbm_to_s_meter(-33), 'S9+40')
        self.assertEqual(dbm_to_s_meter(-10), 'S9+40')
        self.assertIsNone(dbm_to_s_meter(None))
if __name__=='__main__':unittest.main()
