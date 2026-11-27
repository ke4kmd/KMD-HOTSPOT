"""Local PCM adapter fan-out. No digital protocol packets are forwarded directly."""
import argparse, socket, time, re

MODES=('DMR','REF','XRF','DCS','XLX','YSF','FCS','P25','NXDN')
def destinations(rows):
    if not isinstance(rows,list) or len(rows)>12: raise ValueError('Maximum 12 destinations')
    result=[]; seen=set()
    for r in rows:
        mode=r.get('mode'); number=str(r.get('number','')).strip(); profile=str(r.get('profile','')).strip(); module=str(r.get('module','')).upper()
        if mode not in MODES or not re.fullmatch(r'[0-9]{1,8}',number): raise ValueError('Choose a mode and ordinary numeric destination')
        n=int(number); limit=999 if mode in ('REF','XRF','DCS','XLX') else 99999 if mode in ('YSF','FCS') else 65535 if mode=='NXDN' else 16777215
        if not 1<=n<=limit: raise ValueError('Destination outside supported range')
        if not re.fullmatch(r'[a-zA-Z0-9-]{1,40}',profile): raise ValueError('Enter configured adapter profile name')
        if mode in ('REF','XRF','DCS','XLX'):
            if not re.fullmatch('[A-Z]',module): raise ValueError('Reflector module required')
            number=f'{n:03d}'
        else:
            module=''; number=f'{n:05d}' if mode in ('YSF','FCS') else str(n)
        key=(mode,profile,number,module)
        if key in seen: raise ValueError('Duplicate destination')
        seen.add(key); result.append(dict(mode=mode,profile=profile,number=number,module=module))
    return result

class Fanout:
    def __init__(self,ports,hang=0.8):
        if len(ports)<2 or len(ports)!=len(set(ports)) or any(not 1024<=p<=65535 for p in ports): raise ValueError('Use distinct local adapter ports')
        self.ports=set(ports); self.hang=hang; self.owner=None; self.last=0
    def route(self,source,data,now):
        if source not in self.ports or len(data)!=320: return [] # 20 ms 8 kHz signed 16-bit mono PCM
        if self.owner is None or now-self.last>=self.hang: self.owner=source
        if source!=self.owner: return []
        self.last=now
        return [(p,data) for p in sorted(self.ports-{source})]

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--listen',type=int,required=True); p.add_argument('--ports',type=int,nargs='+',required=True); p.add_argument('--authorized',action='store_true'); a=p.parse_args()
    if not a.authorized or a.listen in a.ports: p.error('Confirm authorized isolated endpoints and use a separate listen port')
    f=Fanout(a.ports)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1',a.listen))
        while True:
            data,addr=s.recvfrom(2048)
            for port,frame in f.route(addr[1],data,time.monotonic()): s.sendto(frame,('127.0.0.1',port))
if __name__=='__main__': main()
