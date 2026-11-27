"""Approximate HF-style S-unit display from local RSSI in dBm.
S9 = -73 dBm and one S-unit = 6 dB (reference convention, not calibration).
The S9+40 display is capped at the user's requested maximum.
"""

def dbm_to_s_meter(dbm):
    if dbm is None or isinstance(dbm, bool):
        return None
    try:
        value = float(dbm)
    except (TypeError, ValueError):
        return None
    if not -200 <= value <= 100:
        return None
    if value >= -33:
        return 'S9+40'
    if value >= -73:
        step = int((value + 73) // 10) * 10
        return 'S9' if step == 0 else f'S9+{step}'
    return f'S{max(0, min(8, int((value + 127) // 6)))}'
