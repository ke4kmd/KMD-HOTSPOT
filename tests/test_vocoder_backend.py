import os
import socket
import struct
import tempfile
import threading
import unittest
from array import array
from unittest.mock import patch
from kmd.vocoder_backend import PersistentCodec, optional_backend

class CodecServer:
    def __init__(self):
        self.directory=tempfile.TemporaryDirectory(prefix='kmd-codec-')
        self.path=self.directory.name+'/codec.sock'
        self.server=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.server.bind(self.path)
        self.server.listen(1)
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.thread.start()
    def receive(self,c,n):
        result=b''
        while len(result)<n:
            part=c.recv(n-len(result))
            if not part: raise EOFError()
            result+=part
        return result
    def run(self):
        try:
            conn,_=self.server.accept()
            with conn:
                while True:
                    header=self.receive(conn,8)
                    if header[:4]!=b'KMD1': break
                    size=struct.unpack('<H',header[6:])[0]
                    self.receive(conn,size)
                    response=(b'\x00'*320 if header[4:5]==b'D' else b'123456789')
                    conn.sendall(b'KMD1'+b'\x00'+struct.pack('<H',len(response))+response)
        except (EOFError,OSError):
            pass
    def close(self):
        self.server.close()
        self.thread.join(timeout=.2)
        self.directory.cleanup()

class BackendTests(unittest.TestCase):
    def test_disabled_or_invalid(self):
        self.assertIsNone(optional_backend(None))
        self.assertIsNone(optional_backend({'kind':'off'}))
        self.assertIsNone(optional_backend({'kind':'software','socket_path':'relative','codec':'ambe2','frame_bytes':9}))
    def test_invalid_deadline(self):
        with self.assertRaisesRegex(ValueError, 'Invalid deadline'):
            PersistentCodec('/run/kmd/codec.sock','ambe2','software',9,timeout=.1)
    def test_transport_roundtrip(self):
        server=CodecServer()
        try:
            from kmd.vocoder_backend import PersistentCodec
            with patch('kmd.vocoder_backend.Path.stat') as stat_mock:
                import stat as statmod
                stat_mock.return_value.st_mode=statmod.S_IFSOCK|0o600
                stat_mock.return_value.st_uid=0
                # The path is still real so socket connect is exercised.
                backend=PersistentCodec(server.path,'ambe2','software',9,timeout=.03)
            try:
                self.assertEqual(backend.decode(b'123456789'),array('h',[0]*160))
                self.assertEqual(backend.encode(array('h',[0]*160)),b'123456789')
            finally:
                backend.close()
        finally:
            server.close()

if __name__ == '__main__': unittest.main()
