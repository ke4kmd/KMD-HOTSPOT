"""Analog audio front end: PCM16 mono, optional external vocoder, key-up ID burst.

This is a local audio pipeline, NOT an RF/digital network bridge. Digital mode
transports must be provided by a separately integrated, compatible gateway.
"""
import argparse
import array
import sys
import json
import os
import subprocess
import wave
from pathlib import Path

SAMPLE_RATE = 8000
FRAME_BYTES = 320  # 20 ms of signed 16-bit mono 8kHz PCM
FORMATS = ('none', 'external-pcm')
SIGNALS = ('off', 'mdc1200-wav', 'bdc1200-wav', 'custom-wav')

class AudioError(ValueError): pass

def check_wav(path):
    p = Path(path)
    if not p.is_file() or p.is_symlink() or p.stat().st_size > 2_000_000:
        raise AudioError('ID audio must be an existing regular WAV file <=2 MB')
    with wave.open(str(p), 'rb') as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()) != (1, 2, 8000, 'NONE'):
            raise AudioError('ID audio must be mono PCM16 WAV at 8000 Hz')
        if w.getnframes() > 16000: raise AudioError('ID burst must be <=2 seconds')
        return w.readframes(w.getnframes())

def process_pcm(data, gain=1.0):
    if len(data) % 2: raise AudioError('PCM must contain complete 16-bit samples')
    if not 0.0 <= gain <= 4.0: raise AudioError('Gain must be 0..4')
    samples=array.array("h")
    samples.frombytes(data)
    if sys.byteorder != "little": samples.byteswap()
    for i, value in enumerate(samples): samples[i]=max(-32768,min(32767,int(value*gain)))
    if sys.byteorder != "little": samples.byteswap()
    return samples.tobytes()

def keyup_frames(config):
    """Audio burst for an external, already-keyed PTT transmitter; no PTT control."""
    if config.get('id_signal', 'off') == 'off': return b''
    return check_wav(config['id_wav_path'])

def run_capture(device='default', gain=1.0):
    """Capture raw PCM from ALSA; output raw PCM to stdout (pipe into a gateway adapter).

    Does not transmit RF or connect to DMR/YSF/P25/NXDN on its own.
    """
    if not __import__('re').fullmatch(r'[A-Za-z0-9:,_./-]{1,80}', device): raise AudioError('Invalid ALSA device')
    with subprocess.Popen(['arecord','-q','-D',device,'-f','S16_LE','-c','1','-r','8000','-t','raw'],stdout=subprocess.PIPE) as proc:
        try:
            while True:
                chunk = proc.stdout.read(FRAME_BYTES)
                if not chunk: break
                os.write(1, process_pcm(chunk,gain))
        finally:
            proc.terminate()

def main():
    p=argparse.ArgumentParser(description='KMD analog PCM adapter (NOT a digital voice bridge)')
    p.add_argument('command', choices=['capture','verify-id','emit-id'])
    p.add_argument('--device',default='default')
    p.add_argument('--gain',type=float,default=1.0)
    p.add_argument('--wav',default='')
    a=p.parse_args()
    if a.command=='capture': run_capture(a.device,a.gain)
    elif a.command=='verify-id': print(json.dumps({'valid':True,'bytes':len(check_wav(a.wav))}))
    else: os.write(1,check_wav(a.wav))

if __name__=='__main__': main()
