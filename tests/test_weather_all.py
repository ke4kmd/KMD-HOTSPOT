import unittest
from kmd.weather_audio import select
class WeatherAll(unittest.TestCase):
    def test_all(self):
        events=['Tornado Warning','Severe Thunderstorm Warning','Flash Flood Warning','Hurricane Warning','Winter Storm Warning','Tsunami Warning','Flood Watch','Heat Advisory']
        rows=[{'id':str(i),'properties':{'event':e,'status':'Actual','messageType':'Alert','expires':'2099-01-01T00:00:00Z','senderName':str(i)}} for i,e in enumerate(events)]
        self.assertEqual(len(select(rows,['all-warnings','tornado','severe'],{},0)),6)
        self.assertEqual(len(select(rows,['tornado','severe'],{},0)),2)
        self.assertEqual(len(select(rows,['all-warnings'],{'0':1},0)),5)
        rows[1]['properties']['status']='Test'
        self.assertEqual(len(select(rows,['all-warnings'],{},0)),5)
        self.assertEqual(select(rows,[],{},0),[])
if __name__=='__main__': unittest.main()
