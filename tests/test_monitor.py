from kmd.monitor import parse_activity,detect_hardware

def test_empty():
    assert parse_activity(['unrelated message'])==[]

def test_local_rssi():
    a=parse_activity(['Received DMR from KE4KMD TG 47502 RSSI -89 dBm'])[0]
    assert a['callsign']=='KE4KMD' and a['rssi_dbm']==-89 and a['talkgroup']=='47502'
    assert a['country'] is None and a['audio_level'] is None and a['device'] is None

def test_hardware_shape():
    assert isinstance(detect_hardware(),list)
