import tempfile
import unittest
from pathlib import Path
from kmd.ethernet import ethernet_status
class EthernetTest(unittest.TestCase):
    def test_link_and_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,carrier in [('eth0','1'),('eth1','0'),('wlan0','1')]:
                p=root/name;p.mkdir();(p/'device').mkdir();(p/'type').write_text('1');(p/'carrier').write_text(carrier);(p/'speed').write_text('1000')
                if name=='wlan0': (p/'wireless').mkdir()
            def query(*args):
                if args[0]=='address':return [{'ifname':'eth0','addr_info':[{'scope':'global','local':'192.168.1.2','prefixlen':24}]}]
                return [{'dev':'eth0','gateway':'192.168.1.1','metric':50}] if args[0]=='route' else []
            result=ethernet_status(root,query)
            self.assertEqual(len(result['interfaces']),2)
            self.assertTrue(result['interfaces'][0]['carrier']);self.assertFalse(result['interfaces'][1]['carrier'])
            self.assertEqual(result['interfaces'][0]['addresses'],['192.168.1.2/24'])
            self.assertEqual(result['default_routes'][0]['interface'],'eth0')
    def test_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(ethernet_status(Path(tmp),lambda *a:None)['routes_known'])
