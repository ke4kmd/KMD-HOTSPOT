"""Optional long-lived local codec helper; no AMBE/IMBE codec is bundled.

Wire protocol (little-endian): connect to a pre-provisioned Unix socket,
send b"KMD1" + op(1 byte, D/E) + codec(1 byte, A/B/I) + payload_len(uint16)
+ PCM/codec payload; receive b"KMD1" + status(1 byte, 0=ok)
+ payload_len(uint16) + response payload. Exactly one round-trip per operation.
The helper must own and serialize any hardware vocoder access, not this module.
"""
import os
import socket
import stat
import struct
import sys
import time
from array import array
from pathlib import Path

CODECS={'ambe':b'A','ambe2':b'B','imbe':b'I'}

class PersistentCodec:
    def __init__(self, socket_path, codec, kind, frame_bytes, samples=160, timeout=.008):
        if codec not in CODECS or kind not in ('hardware','software'):
            raise ValueError('Invalid codec or backend')
        if type(frame_bytes) is not int or not 1<=frame_bytes<=64:
            raise ValueError('Invalid frame length')
        if type(samples) is not int or not 1<=samples<=960:
            raise ValueError('Invalid PCM length')
        if not 0 < timeout <= .03:
            raise ValueError('Invalid deadline')
        path=Path(socket_path)
        if not path.is_absolute() or len(str(path))>100:
            raise ValueError('Unix socket path required')
        path=path.resolve(strict=True)
        info=path.stat()
        if not stat.S_ISSOCK(info.st_mode) or info.st_mode & 0o002:
            raise ValueError('Unsafe codec socket')
        for parent in path.parents:
            info=parent.stat()
            if info.st_uid != 0 or info.st_mode & 0o022:
                raise ValueError('Unsafe codec socket directory')
        self.socket_path=str(path)
        self.codec=codec
        self.kind=kind
        self.frame_bytes=frame_bytes
        self.samples=samples
        self.timeout=timeout
        self._socket=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        try:
            self._socket.settimeout(timeout)
            self._socket.connect(self.socket_path)
        except BaseException:
            self._socket.close()
            raise

    def _receive(self, count):
        chunks=[]
        while count:
            chunk=self._socket.recv(count)
            if not chunk: raise OSError('Codec connection closed')
            chunks.append(chunk)
            count-=len(chunk)
        return b''.join(chunks)

    def _call(self,operation,payload,expected):
        if operation not in ('decode','encode'):
            raise ValueError('Invalid operation')
        header=b'KMD1'+(b'D' if operation=='decode' else b'E')+CODECS[self.codec]+struct.pack('<H',len(payload))
        deadline=time.monotonic()+self.timeout
        self._socket.settimeout(max(.0001,deadline-time.monotonic()))
        self._socket.sendall(header+payload)
        self._socket.settimeout(max(.0001,deadline-time.monotonic()))
        reply=self._receive(7)
        if reply[:4]!=b'KMD1' or reply[4]!=0:
            raise ValueError('Codec helper returned invalid status')
        length=struct.unpack('<H',reply[5:])[0]
        if length!=expected:
            raise ValueError('Codec helper length mismatch')
        self._socket.settimeout(max(.0001,deadline-time.monotonic()))
        return self._receive(length)

    def decode(self,frame):
        if len(frame)!=self.frame_bytes: raise ValueError('Invalid frame size')
        pcm=array('h')
        pcm.frombytes(self._call('decode',frame,self.samples*2))
        if sys.byteorder!='little': pcm.byteswap()
        return pcm

    def encode(self,pcm):
        if not isinstance(pcm,array) or pcm.typecode!='h' or len(pcm)!=self.samples:
            raise ValueError('Invalid PCM')
        payload=array('h',pcm)
        if sys.byteorder!='little': payload.byteswap()
        return self._call('encode',payload.tobytes(),self.frame_bytes)

    def close(self):
        self._socket.close()

def optional_backend(config):
    """Explicit opt-in; no configured helper means original frames are preserved."""
    if not isinstance(config,dict) or config.get('kind','off')=='off':
        return None
    try:
        return PersistentCodec(config['socket_path'],config['codec'],config['kind'],
                               config['frame_bytes'],config.get('samples',160),
                               config.get('timeout',.008))
    except (OSError,ValueError,TypeError,KeyError):
        return None
