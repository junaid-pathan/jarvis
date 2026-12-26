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
    def __init__(self, cfg, on_wake, on_text, on_error=print):
        super().__init__(daemon=True)
        self.cfg, self.on_wake, self.on_text, self.on_error = cfg, on_wake, on_text, on_error
        self._halt = threading.Event()

    def stop(self):
        self._halt.set()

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
            audio = self._record()
            segs, _ = stt.transcribe(audio, language="en", beam_size=1)
            text = " ".join(x.text for x in segs).strip()
            if text:
                self.on_text(text)
