import unittest
from kmd.txauto import validate
class TestTX(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate({'nonce':'x','offset':250,'ber':[0,0.1,0]},'x',250),[0,0.1,0])
    def test_invalid(self):
        for d in [{'nonce':'old','offset':250,'ber':[0,0,0]},{'nonce':'x','offset':0,'ber':[0,0,0]},{'nonce':'x','offset':250,'ber':[0,float('nan'),0]},{'nonce':'x','offset':250,'ber':[0]}]:
            with self.assertRaises(ValueError):validate(d,'x',250)
