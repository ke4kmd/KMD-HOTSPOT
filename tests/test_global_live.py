import tempfile, unittest
from pathlib import Path
from kmd.global_live import create_relay
class RelayTest(unittest.TestCase):
 def test_directory_and_messages(self):
  with tempfile.TemporaryDirectory() as d:
   stations=[dict(call='K1AAA',country='US',name='A',token='a'*32),dict(call='G1BBB',country='GB',name='B',token='b'*32),dict(call='K2CCC',country='US',name='C',token='c'*32)]
   client=create_relay(str(Path(d)/'relay.db'),stations).test_client()
   def post(action,token,**data): return client.post('/v1/'+action,json=data,headers={'Authorization':'Bearer '+token*32})
   self.assertEqual(post('poll','x').status_code,401)
   post('poll','a',mode='DMR'); self.assertEqual(len(post('poll','b',mode='YSF').json['stations']),2)
   self.assertEqual(post('send','a',recipient='G1BBB',body='Hello').status_code,200)
   self.assertEqual(post('poll','b').json['messages'][0]['body'],'Hello')
   self.assertEqual(post('poll','c').json['messages'],[])
   post('offline','a'); self.assertNotIn('K1AAA',[s['call'] for s in post('poll','b').json['stations']])
