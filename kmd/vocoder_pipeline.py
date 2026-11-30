"""Per-call codec adapter boundary. No bundled AMBE/IMBE implementation."""
from array import array
from .audio_enhancement import VoiceProcessor

class VoicePipeline:
    """Adapter must implement decode(frame), encode(pcm), and close().
    Caller owns protocol framing, timing, codec selection and call lifecycle.
    Never pass encrypted voice, headers or terminators to this processor.
    """
    def __init__(self, adapter=None, profile='original', rate=8000,
                 samples_per_frame=160, frame_bytes=None):
        if not 1 <= samples_per_frame <= 960:
            raise ValueError('Invalid frame duration')
        self.adapter = adapter
        self.processor = VoiceProcessor(rate=rate, profile=profile)
        self.samples_per_frame = samples_per_frame
        self.frame_bytes = frame_bytes
        self.enabled = adapter is not None and profile != 'original' and isinstance(frame_bytes,int) and frame_bytes > 0
        self.enhanced = self.bypassed = self.errors = 0

    def process(self, frame, *, clear_voice=False):
        if not self.enabled or not clear_voice or not isinstance(frame,bytes) or len(frame)!=self.frame_bytes:
            self.bypassed += 1
            return frame
        try:
            pcm = self.adapter.decode(frame)
            if not isinstance(pcm,array) or pcm.typecode!='h' or len(pcm)!=self.samples_per_frame:
                raise ValueError('Unexpected decoded PCM')
            result = self.adapter.encode(self.processor.process(pcm))
            if not isinstance(result,bytes) or len(result)!=len(frame):
                raise ValueError('Unexpected encoded frame')
            self.enhanced += 1
            return result
        except Exception:
            # Disable for the rest of this call after codec failure.
            self.enabled = False
            self.errors += 1
            self.bypassed += 1
            return frame

    def close(self):
        self.enabled = False
        if self.adapter is not None:
            adapter,self.adapter = self.adapter,None
            adapter.close()
