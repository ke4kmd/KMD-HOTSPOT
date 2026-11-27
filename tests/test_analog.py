import io
import wave
import pytest
from kmd.analog import process_pcm,check_wav,AudioError
from kmd.analog_config import validate_analog

def test_gain_and_clip():
    assert process_pcm(bytes([0xff,0x7f]),2.0)==bytes([0xff,0x7f])
    assert process_pcm(bytes([0x00,0x40]),0.5)==bytes([0x00,0x20])

def test_invalid_device():
    with pytest.raises(ValueError):validate_analog({'analog_device':'x;rm'})

def test_invalid_burst_path():
    with pytest.raises(ValueError):validate_analog({'id_signal':'bdc1200-wav','id_wav_path':'/tmp/x.wav'})

def test_valid_wav(tmp_path):
    p=tmp_path/'test.wav'
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*80)
    assert len(check_wav(p))==160
