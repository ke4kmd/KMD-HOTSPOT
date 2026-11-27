import unittest
from kmd.livebridge import plan
class TestPlan(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(mode='DMR',profile='tgif',number='47502')]
        self.reg=dict(listen=19000,rf=dict(port=19001,argv=['/bin/true']),profiles={'tgif':dict(port=19002,modes=['DMR'],argv=['/bin/true','{number}','{listen}'])})
    def test_mapping(self): self.assertEqual(plan(self.rows,self.reg)[1][2],['/bin/true','47502','19000'])
    def test_conflict(self):
        self.reg['profiles']['tgif']['port']=19001
        with self.assertRaises(ValueError): plan(self.rows,self.reg)
    def test_mode(self):
        self.reg['profiles']['tgif']['modes']=['P25']
        with self.assertRaises(ValueError): plan(self.rows,self.reg)
