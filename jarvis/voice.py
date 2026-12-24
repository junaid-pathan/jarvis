"""Wake word ('hey jarvis') via openwakeword, then record + transcribe with faster-whisper (CPU)."""
import threading
import numpy as np
import sounddevice as sd

RATE = 16000
CHUNK = 1280  # 80 ms


class Voice(threading.Thread):
    def __init__(self, cfg, on_wake, on_text):
        super().__init__(daemon=True)
        self.cfg, self.on_wake, self.on_text = cfg, on_wake, on_text
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def _record(self, max_s=8, silence_s=1.2, thresh=500):
        frames, quiet = [], 0
        with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as s:
            for _ in range(int(max_s * RATE / CHUNK)):
                data, _ = s.read(CHUNK)
                frames.append(data.copy())
                quiet = quiet + 1 if np.abs(data).mean() < thresh else 0
                if quiet * CHUNK / RATE > silence_s and len(frames) > 8:
                    break
        return np.concatenate(frames).flatten().astype(np.float32) / 32768.0

    def run(self):
        from openwakeword.model import Model
        from faster_whisper import WhisperModel
        import openwakeword
        openwakeword.utils.download_models(["hey_jarvis"])
        ww = Model(wakeword_models=["hey_jarvis"])
        stt = WhisperModel(self.cfg["whisper_model"], device="cpu", compute_type="int8")
        while not self._stop.is_set():
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as s:
                while not self._stop.is_set():
                    data, _ = s.read(CHUNK)
                    scores = ww.predict(data.flatten())
                    if max(scores.values()) > 0.6:
                        break
                else:
                    return
            ww.reset()
            self.on_wake()
            audio = self._record()
            segs, _ = stt.transcribe(audio, language="en", beam_size=1)
            text = " ".join(x.text for x in segs).strip()
            if text:
                self.on_text(text)
