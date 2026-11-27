from datetime import datetime, timezone
from kmd.monitor import parse_activity

def test_possible_double_same_destination():
    now=datetime(2026,11,16,12,0,5,tzinfo=timezone.utc)
    rows=parse_activity([
        '2026-11-16T12:00:00Z received DMR from K1AAA to TG 47502 RSSI -73 dBm',
        '2026-11-16T12:00:02Z received DMR from K2BBB to TG 47502 RSSI -82 dBm'],now)
    assert len(rows)==2
    assert all(r['possible_double'] for r in rows)
    assert rows[0]['doubling_with']==['K1AAA']

def test_different_groups_not_double():
    now=datetime(2026,11,16,12,0,5,tzinfo=timezone.utc)
    rows=parse_activity([
        '2026-11-16T12:00:00Z received DMR from K1AAA to TG 47502',
        '2026-11-16T12:00:02Z received DMR from K2BBB to TG 3100'],now)
    assert not any(r['possible_double'] for r in rows)

def test_end_clears_double():
    now=datetime(2026,11,16,12,0,5,tzinfo=timezone.utc)
    rows=parse_activity([
        '2026-11-16T12:00:00Z received DMR from K1AAA to TG 47502',
        '2026-11-16T12:00:01Z end DMR',
        '2026-11-16T12:00:02Z received DMR from K2BBB to TG 47502'],now)
    assert not any(r['possible_double'] for r in rows)
