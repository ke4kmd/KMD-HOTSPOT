import unittest
from kmd.autocal import samples,candidates,choose,patch
class CalibrationTests(unittest.TestCase):
 def test_samples(self):
  line='DMR Slot 2, received RF end of voice transmission from KE4KMD to TG 9, BER: 0.5%'
  self.assertEqual(samples([line,line.replace('RF','network'),line.replace('KE4KMD','OTHER')],'KE4KMD',2),[0.5])
 def test_choose(self):
  self.assertEqual(choose({0:[2,2,3],250:[0,0,1]},0),250)
  self.assertEqual(choose({0:[0,0,0],250:[0,0,0]},0),0)
 def test_bounds(self): self.assertTrue(all(-3000<=x<=3000 for x in candidates(2900)))
 def test_patch(self):
  s='[Modem]\nRXOffset=0\nTXOffset=1\n[DMR Network]\nEnable=1\n'
  self.assertIn('Enable=0',patch(s,250,True));self.assertIn('TXOffset=1',patch(s,250,True));self.assertIn('Enable=1',patch(s,250,False))
