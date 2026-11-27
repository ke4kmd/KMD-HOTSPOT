import unittest
from kmd.multicast import Fanout,destinations
class TestFanout(unittest.TestCase):
 def test_floor(self):
  f=Fanout([10001,10002,10003]);d=bytes(320)
  self.assertEqual(f.route(10001,d,1),[(10002,d),(10003,d)])
  self.assertEqual(f.route(10002,d,1.2),[])
  self.assertEqual(f.route(10002,d,2),[(10001,d),(10003,d)])
  self.assertEqual(f.route(9999,d,3),[])
 def test_destination(self):
  r=dict(mode='REF',profile='dstar',number='30',module='c')
  self.assertEqual(destinations([r])[0]['number'],'030')
  with self.assertRaises(ValueError): destinations([r,r])
