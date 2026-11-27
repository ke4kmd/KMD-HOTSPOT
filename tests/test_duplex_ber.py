from kmd.calibration import recommend
from kmd.monitor import parse_activity
from kmd.config import defaults,validate,Invalid
from kmd.radio import render_host,render_dmr
import pytest

def test_duplex():
 c=defaults();c.update(duplex=True,rx_mhz='438.8',tx_mhz='433.8',rx_offset=100)
 validate(c,strict=False)
 assert 'Duplex=1' in render_host(c) and 'Duplex=1' in render_dmr(c)
 assert 'RXOffset=100' in render_host(c)
 c['tx_mhz']=c['rx_mhz']
 with pytest.raises(Invalid): validate(c,strict=False)

def test_ber_loss():
 r=parse_activity(['Received DMR from K1ABC TG 91 RSSI -90 dBm BER: 1.2%'],reference=-70)[0]
 assert r['ber_percent']==1.2 and r['signal_loss_db']==20
 assert parse_activity(['Received DMR from K1ABC TG 91'])[0]['ber_percent'] is None

def test_recommend():
 assert recommend({0:[1,2,1],100:[0,0,0]})['rx_offset']==100
 assert recommend({0:[0,0,0],100:[0,0,0]})['rx_offset']==0
