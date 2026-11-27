"""Select a measured RX offset from a controlled sweep; never alter live RF."""
from statistics import median
import math

def recommend(samples, current=0):
    candidates=[]
    for offset, values in samples.items():
        if type(offset) is not int or not -3000 <= offset <= 3000:
            raise ValueError('Invalid offset')
        if len(values)<3 or any(not math.isfinite(v) or not 0<=v<=100 for v in values):
            raise ValueError('Need at least three valid BER measurements per offset')
        candidates.append((median(values),abs(offset-current),offset))
    if not candidates or current not in samples: raise ValueError('Include current offset baseline')
    ber,_,offset=min(candidates)
    return {'rx_offset':offset,'median_ber':ber,'zero_observed':all(v==0 for v in samples[offset])}
