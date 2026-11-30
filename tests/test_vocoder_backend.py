import unittest
from unittest.mock import patch, Mock
from array import array
from kmd.vocoder_backend import ExternalCodec, optional_backend

class BackendTests(unittest.TestCase):
    def test_disabled(self):
        self.assertIsNone(optional_backend(None))
        self.assertIsNone(optional_backend({'kind':'off'}))
    def test_invalid(self):
        self.assertIsNone(optional_backend({'kind':'hardware'}))
        self.assertIsNone(optional_backend({'kind':'software','executable':'relative','codec':'ambe2','frame_bytes':9}))
    def test_contract(self):
        c=ExternalCodec.__new__(ExternalCodec)
        c.path='/usr/local/bin/test-codec'
        c.codec='ambe2'
        c.frame_bytes=9
        c.samples=160
        c.timeout=.015
        with patch('kmd.vocoder_backend.subprocess.run',return_value=Mock(stdout=b'\x00'*320)):
            self.assertEqual(c.decode(b'123456789'),array('h',[0]*160))
        with patch('kmd.vocoder_backend.subprocess.run',return_value=Mock(stdout=b'123456789')):
            self.assertEqual(c.encode(array('h',[0]*160)),b'123456789')
        with patch('kmd.vocoder_backend.subprocess.run',return_value=Mock(stdout=b'')):
            with self.assertRaises(ValueError): c.decode(b'123456789')
