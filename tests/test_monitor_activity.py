from datetime import datetime,timezone,timedelta
from kmd.monitor import parse_activity

NOW=datetime(2026,11,16,10,0,0,tzinfo=timezone.utc)
def test_only_latest_station_live_and_previous_retained():
    lines=['2026-11-16T09:59:30+00:00 Received DMR from K1AAA TG 47502 RSSI -91 dBm',
           '2026-11-16T09:59:58+00:00 Received DMR from K2BBB TG 47502 RSSI -65 dBm']
    rows=parse_activity(lines,now=NOW)
    assert len(rows)==2 and rows[0]['is_transmitting'] is True
    assert rows[1]['is_transmitting'] is False and rows[1]['rssi_dbm']==-91
def test_stale_and_untimestamped_never_live():
    assert not parse_activity(['Received DMR from K1AAA TG 47502 RSSI -90 dBm'],now=NOW)[0]['is_transmitting']
    assert not parse_activity(['2026-11-16T09:59:40+00:00 Received DMR from K1AAA TG 47502'],now=NOW)[0]['is_transmitting']
def test_end_clears_active():
    rows=parse_activity(['2026-11-16T09:59:59+00:00 Received DMR from K1AAA TG 47502', '2026-11-16T10:00:00+00:00 DMR end of transmission'],now=NOW)
    assert rows[0]['is_transmitting'] is False
