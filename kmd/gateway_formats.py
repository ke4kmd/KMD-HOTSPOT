"""Protocol-specific startup identifiers; preserve leading zeroes."""
import re

def ysf_destination(kind, value):
    if kind not in ('legacy','fcs'): raise ValueError('Unknown Fusion network')
    if not value: return ''
    if kind == 'legacy': return value
    if not re.fullmatch(r'[0-9]{1,5}',value): raise ValueError('FCS room must be a numeric server/room identifier (up to five digits)')
    return 'FCS'+value.zfill(5)
