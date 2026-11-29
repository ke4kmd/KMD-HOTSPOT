import unittest
from array import array
from kmd.audio_enhancement import VoiceProcessor
class AudioTests(unittest.TestCase):
    def test_bypass(self):
        x=array('h',[-32768,0,32767])
        self.assertEqual(VoiceProcessor().process(x),x)
    def test_length_and_limit(self):
        x=array('h',[32767,-32768]*800)
        y=VoiceProcessor(profile='professional',gain_db=12).process(x)
        self.assertEqual(len(x),len(y))
        self.assertLessEqual(max(map(abs,y)),29164)
    def test_invalid(self):
        with self.assertRaises(ValueError): VoiceProcessor(gain_db=99)
if __name__=='__main__': unittest.main()
