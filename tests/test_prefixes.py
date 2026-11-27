import unittest
from kmd.prefixes import encode,route_numbers
class PrefixTests(unittest.TestCase):
    def test_route(self):
        self.assertEqual(route_numbers({'network_prefix':'2'},{'automatic_prefix':True,'network_tg':'47502'}),('47502','247502'))
    def test_legacy(self):
        self.assertEqual(route_numbers({'network_prefix':'2'},{'rf_tg':'91','network_tg':'91'}),('91','91'))
    def test_invalid(self):
        with self.assertRaises(ValueError): encode('65535','1',65535)
    def test_blank(self): self.assertEqual(encode('47502'),'47502')
