"""Experimental PCM-only voice processing. Not connected to RF frame routing."""
import math
from array import array

PROFILES = {
    'original': (0, 0, 0),
    'professional': (1.0, 2.0, 3.0),
    'natural': (0, 0, 1.5),
    'broadcast': (2.0, 2.0, 4.0),
    'clarity': (-2.0, 3.0, 3.0),
}

class VoiceProcessor:
    """Stateful mono signed 16-bit PCM processor, one instance per stream."""
    def __init__(self, rate=8000, profile='original', gain_db=0, agc=True, limiter=True):
        if rate not in (8000,16000,48000) or profile not in PROFILES:
            raise ValueError('Unsupported PCM configuration')
        if not math.isfinite(gain_db) or not -12 <= gain_db <= 12:
            raise ValueError('Invalid gain')
        self.rate, self.profile, self.agc, self.limiter = rate, profile, agc, limiter
        self.gain=10**(gain_db/20)
        self.low=self.mid=self.dc=0.0
        self.level=0.04
        self.peak=0.0
        self.clips=0
    def process(self, samples):
        if self.profile=='original':
            return array('h',samples)
        bass, presence, compression=PROFILES[self.profile]
        a=1-math.exp(-2*math.pi*180/self.rate)
        b=1-math.exp(-2*math.pi*700/self.rate)
        c=1-math.exp(-2*math.pi*2800/self.rate)
        out=array('h')
        for sample in samples:
            x=sample/32768.0
            self.dc+=a*(x-self.dc)
            x-=self.dc
            self.low+=b*(x-self.low)
            self.mid+=c*(x-self.mid)
            x=(self.low*10**(bass/20)+(self.mid-self.low)*10**(presence/20))
            self.level+=0.002*(abs(x)-self.level)
            if self.agc:
                x*=min(2.0,max(0.5,0.08/max(self.level,0.02)))
            x*=self.gain
            if abs(x)>0.2:
                x=math.copysign(0.2+(abs(x)-0.2)/compression,x)
            self.peak=max(self.peak,abs(x))
            if abs(x)>1: self.clips+=1
            if self.limiter: x=max(-0.89,min(0.89,x))
            out.append(max(-32768,min(32767,round(x*32768))))
        return out
