"""Wake word ('hey jarvis') via openwakeword, then record + transcribe with faster-whisper (CPU)."""
import pathlib
import threading
import numpy as np
import requests
import sounddevice as sd

RATE = 16000
CHUNK = 1280  # 80 ms


RELEASE = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"


def ensure_models():
    """openwakeword 0.6 only downloads the tflite feature models, but Windows runs the onnx ones."""
    import openwakeword
    openwakeword.utils.download_models(["hey_jarvis"])
    d = pathlib.Path(openwakeword.__file__).parent / "resources" / "models"
    for name in ("embedding_model.onnx", "melspectrogram.onnx"):
        if not (d / name).exists():
            r = requests.get(RELEASE + name, timeout=60)
            r.raise_for_status()
            (d / name).write_bytes(r.content)


class Voice(threading.Thread):
    def __init__(self, cfg, on_wake, on_text, on_error=print, on_partial=None):
        super().__init__(daemon=True)
        self.cfg, self.on_wake, self.on_text, self.on_error = cfg, on_wake, on_text, on_error
        self.on_partial = on_partial
        self._halt = threading.Event()
        self._stt_lock = threading.Lock()  # one transcription at a time on the shared model

    def stop(self):
        self._halt.set()

    def _transcribe(self, stt, audio):
        with self._stt_lock:
            segs, _ = stt.transcribe(audio, language="en", beam_size=1)
            return " ".join(x.text for x in segs).strip()

    def _partials(self, stt, frames, done):
        """Re-transcribe what's been said so far, about once a second, so the UI can show it live."""
        last_n = 0
        while not done.wait(0.8):
            n = len(frames)
            if n < 8 or n == last_n:
                continue
            last_n = n
            audio = np.concatenate(frames[:n]).flatten().astype(np.float32) / 32768.0
            text = self._transcribe(stt, audio)
            if text and not done.is_set():
                self.on_partial(text)

    def _record(self, stt, max_s=12, silence_s=1.5, start_wait_s=4.0):
        """Record one command. Silence only counts once you've started talking."""
        frames, quiet, spoke, floor = [], 0, False, None
        done = threading.Event()
        if self.on_partial:
            threading.Thread(target=self._partials, args=(stt, frames, done), daemon=True).start()
        per_s = RATE / CHUNK
        try:
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as s:
                for i in range(int(max_s * per_s)):
                    data, _ = s.read(CHUNK)
                    frames.append(data.copy())
                    level = float(np.abs(data).mean())
                    floor = level if floor is None else min(floor * 1.02, level) if level < floor else floor * 1.002
                    thresh = max(150.0, floor * 3.0)  # adapts to the room's background noise
                    if level > thresh:
                        spoke, quiet = True, 0
                    else:
                        quiet += 1
                    if spoke and quiet / per_s > silence_s:
                        break
                    if not spoke and i / per_s > start_wait_s:
                        break
        finally:
            done.set()
        return np.concatenate(frames).flatten().astype(np.float32) / 32768.0

    def run(self):
        try:
            self._loop()
        except Exception as e:
            self.on_error(f"Voice stopped: {e}")

    def _loop(self):
        from openwakeword.model import Model
        from faster_whisper import WhisperModel
        ensure_models()
        ww = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        stt = WhisperModel(self.cfg["whisper_model"], device="cpu", compute_type="int8")
        while not self._halt.is_set():
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as s:
                while not self._halt.is_set():
                    data, _ = s.read(CHUNK)
                    scores = ww.predict(data.flatten())
                    if max(scores.values()) > 0.6:
                        break
                else:
                    return
            ww.reset()
            self.on_wake()
            audio = self._record(stt)
            text = self._transcribe(stt, audio)
            if text:
                try:
                    self.on_text(text)
                except Exception as e:  # one bad command must not kill the listener
                    self.on_error(f"Command failed: {e}")
