import unittest
from kmd.bridge_plan import ROUTES, plan, start

class BridgePlanTests(unittest.TestCase):
    def test_routes(self):
        for name in ROUTES:
            self.assertEqual(len(plan(name)['services']), 2)
    def test_missing(self):
        with self.assertRaises(RuntimeError):
            start('P25-NXDN', lambda *a: self.fail('unexpected action'), lambda u: False)
    def test_rollback(self):
        calls=[]
        active=set()
        def run(action, unit):
            calls.append((action,unit))
            if action=='is-active': return 0 if unit in active else 3
            if action=='start':
                if 'NXDN' in unit: return 1
                active.add(unit)
            if action=='stop': active.discard(unit)
            return 0
        with self.assertRaises(RuntimeError): start('P25-NXDN',run,lambda u: True)
        self.assertFalse(active)
        self.assertEqual(calls[-1],('stop',ROUTES['P25-NXDN'][0]))
