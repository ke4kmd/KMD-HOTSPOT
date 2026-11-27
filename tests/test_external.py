import unittest
from kmd.external import reflector, dapnet_sections, validate_extra
class External(unittest.TestCase):
 def test_reflector(self): self.assertEqual(reflector({'dstar_family':'XLX','dstar_number':'7'}),'XLX007 C')
 def test_ports(self): self.assertEqual(dapnet_sections({'callsign':'KE4KMD'})['General']['LocalPort'],4800)
 def test_required(self):
  with self.assertRaises(ValueError): validate_extra({'modes':['POCSAG']},True,ValueError)
