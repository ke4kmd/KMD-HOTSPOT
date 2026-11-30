import unittest
from array import array
from kmd.vocoder_pipeline import VoicePipeline

class MockCodec:
    def decode(self, frame):
        return array('h',[1000]*160)
    def encode(self, pcm):
        return b'123456789'
    def close(self):
        pass

class BrokenCodec(MockCodec):
    def decode(self, frame):
        raise OSError('Unavailable')

class PipelineTests(unittest.TestCase):
    def test_original(self):
        p=VoicePipeline(MockCodec(),frame_bytes=9)
        self.assertEqual(p.process(b'abcdefghi',clear_voice=True),b'abcdefghi')
    def test_enhance(self):
        p=VoicePipeline(MockCodec(),'professional',frame_bytes=9)
        self.assertEqual(p.process(b'abcdefghi',clear_voice=True),b'123456789')
        self.assertEqual(p.enhanced,1)
    def test_failure(self):
        p=VoicePipeline(BrokenCodec(),'professional',frame_bytes=9)
        for _ in range(2):
            self.assertEqual(p.process(b'abcdefghi',clear_voice=True),b'abcdefghi')
        self.assertEqual(p.errors,1)
    def test_nonvoice(self):
        p=VoicePipeline(MockCodec(),'professional',frame_bytes=9)
        self.assertEqual(p.process(b'abcdefghi'),b'abcdefghi')
    def test_wrong_length(self):
        p=VoicePipeline(MockCodec(),'professional',frame_bytes=9)
        self.assertEqual(p.process(b'abc',clear_voice=True),b'abc')
