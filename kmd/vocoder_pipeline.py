"""Per-call codec adapter boundary. No bundled AMBE/IMBE implementation."""
from array import array
import time
from .audio_enhancement import VoiceProcessor

class VoicePipeline:
    """Adapter must implement decode(frame), encode(pcm), and close().
    Caller owns protocol framing, timing, codec selection and call lifecycle.
    Never pass encrypted voice, headers or terminators to this processor.
    """
    def __init__(self, adapter=None, profile='original', rate=8000,
                 samples_per_frame=160, frame_bytes=None, budget_ms=18):
        if not 1 <= samples_per_frame <= 960:
            raise ValueError('Invalid frame duration')
        if not 1 <= budget_ms <= 60: raise ValueError('Invalid processing budget')
        self.budget_ms = budget_ms
        self.last_processing_ms = 0.0
        self.deadline_misses = 0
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
        started = time.monotonic()
        try:
            pcm = self.adapter.decode(frame)
            if not isinstance(pcm,array) or pcm.typecode!='h' or len(pcm)!=self.samples_per_frame:
                raise ValueError('Unexpected decoded PCM')
            result = self.adapter.encode(self.processor.process(pcm))
            if not isinstance(result,bytes) or len(result)!=len(frame):
                raise ValueError('Unexpected encoded frame')
            self.last_processing_ms = (time.monotonic()-started)*1000
            if self.last_processing_ms > self.budget_ms:
                self.deadline_misses += 1
                self.enabled = False
                self.bypassed += 1
                return frame
            self.enhanced += 1
            return result
        except Exception:
            self.last_processing_ms = (time.monotonic()-started)*1000
            # Disable for the rest of this call after codec failure.
            self.enabled = False
            self.errors += 1
            self.bypassed += 1
            return frame

    def status(self):
        return {'enabled':self.enabled,'enhanced':self.enhanced,'bypassed':self.bypassed,
                'errors':self.errors,'deadline_misses':self.deadline_misses,
                'last_processing_ms':round(self.last_processing_ms,3)}

    def close(self):
        self.enabled = False
        if self.adapter is not None:
            adapter,self.adapter = self.adapter,None
            adapter.close()
