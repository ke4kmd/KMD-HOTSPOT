"""Optional locally installed codec helpers; no proprietary codec bundled.

Helper contract: one invocation per operation, stdin raw bytes, stdout raw bytes.
Hardware helpers must manage device ownership; software helpers must be licensed.
Only administrator-provisioned executable paths are supported.
"""
import os
import stat
import subprocess
from pathlib import Path
from array import array
import sys

class ExternalCodec:
    def __init__(self, executable, codec, kind, frame_bytes, samples=160, timeout=.015):
        if kind not in ('hardware','software') or codec not in ('ambe','ambe2','imbe'):
            raise ValueError('Unsupported codec backend')
        if not 1 <= frame_bytes <= 64 or not 1 <= samples <= 960 or not 0 < timeout <= .1:
            raise ValueError('Invalid codec limits')
        p=Path(executable)
        if not p.is_absolute():
            raise ValueError('Absolute helper path required')
        p=p.resolve(strict=True)
        info=p.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022 or not os.access(p,os.X_OK):
            raise ValueError('Helper must be root-owned and not group/world writable')
        for parent in p.parents:
            info=parent.stat()
            if info.st_uid != 0 or info.st_mode & 0o022:
                raise ValueError('Unsafe helper directory')
        self.path=str(p)
        self.codec=codec
        self.kind=kind
        self.frame_bytes=frame_bytes
        self.samples=samples
        self.timeout=timeout

    def _call(self, operation, data, expected):
        result=subprocess.run([self.path,operation,self.codec],input=data,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=self.timeout,check=True,
                              env={'PATH':'/usr/bin:/bin','LANG':'C'})
        if len(result.stdout)!=expected:
            raise ValueError('Invalid helper response length')
        return result.stdout

    def decode(self, frame):
        if len(frame)!=self.frame_bytes:
            raise ValueError('Invalid frame size')
        pcm=array('h')
        pcm.frombytes(self._call('decode',frame,self.samples*2))
        if sys.byteorder!='little': pcm.byteswap()
        return pcm

    def encode(self, pcm):
        if len(pcm)!=self.samples or pcm.typecode!='h':
            raise ValueError('Invalid PCM')
        data=array('h',pcm)
        if sys.byteorder!='little': data.byteswap()
        return self._call('encode',data.tobytes(),self.frame_bytes)

    def close(self):
        pass

def optional_backend(config):
    """Missing or invalid configuration leaves original audio available."""
    if not config or config.get('kind','off')=='off':
        return None
    try:
        return ExternalCodec(config['executable'],config['codec'],config['kind'],
                             config['frame_bytes'],config.get('samples',160))
    except (OSError,ValueError,TypeError,KeyError):
        return None
