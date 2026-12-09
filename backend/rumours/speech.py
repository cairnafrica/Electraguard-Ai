"""Optional speech for approved answers: Meta MMS-TTS (VITS) voices, as quantised ONNX, on the CPU.

Audio is made once, when a coordinator approves an answer, and stored; phones only ever play the file.
The model files are not in the repository (about 38 MB per voice). `scripts/fetch-speech-model.sh`
downloads them and checks their hash; `RUMOUR_SPEECH_DIR` points at the folder, one sub-folder per voice.
Unset, no audio is made. Nothing here makes a network call. MMS-TTS is licensed CC BY-NC 4.0
(non-commercial use). English and Yoruba are voiced; Hausa, Igbo and Pidgin have no open voice that
runs on a CPU without a GPU, so they get no audio.
"""

import io
import json
import logging
import re
import threading
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

VOICE_FOLDERS = {"en": "eng", "yo": "yor"}
MODEL_FILE = "model.onnx"
MAX_CHUNK_CHARACTERS = 200
PAUSE_SECONDS = 0.3
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")


class Voice:
    """One language's VITS model, with the character table it was trained on."""

    def __init__(self, folder: Path):
        import onnxruntime

        config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        tokenizer = json.loads((folder / "tokenizer_config.json").read_text(encoding="utf-8"))
        self._characters = json.loads((folder / "vocab.json").read_text(encoding="utf-8"))
        self._blank = self._characters[tokenizer["pad_token"]]
        self.sample_rate = int(config["sampling_rate"])
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        self._session = onnxruntime.InferenceSession(
            str(folder / MODEL_FILE), options, providers=["CPUExecutionProvider"],
        )

    def speak(self, text: str) -> np.ndarray:
        """Samples (float, -1 to 1) for one short piece of text; empty when it has nothing speakable."""
        ids = [self._characters[character] for character in text.lower() if character in self._characters]
        if not ids:
            return np.zeros(0, dtype=np.float32)
        # The model expects a blank symbol before every character and after the last.
        interleaved = [self._blank] * (2 * len(ids) + 1)
        interleaved[1::2] = ids
        batch = np.array([interleaved], dtype=np.int64)
        waveform = self._session.run(["waveform"], {"input_ids": batch, "attention_mask": np.ones_like(batch)})[0]
        return waveform[0]


def chunks(text: str) -> list[str]:
    """Sentences, long ones cut at spaces: the model loses quality on long inputs."""
    pieces = []
    for sentence in SENTENCE_END.split(text.strip()):
        current = ""
        for word in sentence.split():
            if current and len(current) + 1 + len(word) > MAX_CHUNK_CHARACTERS:
                pieces.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        if current:
            pieces.append(current)
    return pieces


def wav_bytes(samples: np.ndarray, sample_rate: int) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(sample_rate)
        file.writeframes(pcm.tobytes())
    return buffer.getvalue()


class Synthesiser:
    def __init__(self, folder: Path):
        self._folder = folder
        self._voices: dict[str, Voice] = {}
        self._lock = threading.Lock()

    def speaks(self, language: str) -> bool:
        return language in VOICE_FOLDERS and (self._folder / VOICE_FOLDERS[language] / MODEL_FILE).is_file()

    def synthesise(self, text: str, language: str) -> bytes | None:
        """A WAV file of the text read aloud, or None when the voice is missing or the text has nothing to say."""
        if not self.speaks(language):
            return None
        voice = self._voice(language)
        pause = np.zeros(int(PAUSE_SECONDS * voice.sample_rate), dtype=np.float32)
        parts = []
        for piece in chunks(text):
            samples = voice.speak(piece)
            if samples.size:
                parts.extend([samples, pause])
        if not parts:
            return None
        return wav_bytes(np.concatenate(parts[:-1]), voice.sample_rate)

    def _voice(self, language: str) -> Voice:
        with self._lock:
            if language not in self._voices:
                self._voices[language] = Voice(self._folder / VOICE_FOLDERS[language])
            return self._voices[language]


@lru_cache(maxsize=1)
def load_synthesiser() -> Synthesiser | None:
    folder = getattr(settings, "RUMOUR_SPEECH_DIR", "")
    return Synthesiser(Path(folder)) if folder else None
