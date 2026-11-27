import unittest
from kmd.txcal import select
from kmd.autocal import patch
class TXTests(unittest.TestCase):
 def test_select(self):self.assertEqual(select({0:[2,2,2],250:[0,0,0]},0)['tx_offset'],250)
 def test_patch(self):self.assertEqual(patch('[Modem]\nRXOffset=10\nTXOffset=0\n',250,False,'TXOffset'),'[Modem]\nRXOffset=10\nTXOffset=250\n')
 def test_reject(self):
  with self.assertRaises(ValueError):select({0:[1,1,1],4000:[0,0,0]},0)
