import unittest
from kmd.gateway_formats import ysf_destination
class Formats(unittest.TestCase):
    def test_fcs(self): self.assertEqual(ysf_destination('fcs','00120'),'FCS00120')
    def test_pad(self): self.assertEqual(ysf_destination('fcs','120'),'FCS00120')
    def test_invalid(self):
        with self.assertRaises(ValueError): ysf_destination('fcs','FCS00120')
    def test_legacy(self): self.assertEqual(ysf_destination('legacy','Alabama-Link'),'Alabama-Link')
