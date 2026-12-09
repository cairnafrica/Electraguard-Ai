"""Multilingual sentence encoder for rumour matching: LaBSE, exported to ONNX and run on the CPU.

The model files are not in the repository (about 470 MB). `scripts/fetch-rumour-model.sh` downloads
them and checks their hash; `RUMOUR_MODEL_DIR` points at the folder. Without it, matching falls back
to TF-IDF. Nothing here makes a network call.
"""

import logging
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

MODEL_FILE = Path("onnx") / "model_quantized.onnx"
TOKENIZER_FILE = "tokenizer.json"
MAX_TOKENS = 128
BATCH_SIZE = 32
CACHE_SIZE = 4096


class SentenceEncoder:
    """Turns texts into unit-length vectors whose dot product is their cosine similarity."""

    name = "LaBSE (ONNX, int8)"

    def __init__(self, model_dir: Path):
        import onnxruntime
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(str(model_dir / TOKENIZER_FILE))
        self._tokenizer.enable_truncation(MAX_TOKENS)
        self._tokenizer.enable_padding()
        options = onnxruntime.SessionOptions()
        # Gunicorn already runs one request per thread; one ONNX thread each avoids oversubscribing the CPU.
        options.intra_op_num_threads = 1
        self._session = onnxruntime.InferenceSession(
            str(model_dir / MODEL_FILE), options, providers=["CPUExecutionProvider"],
        )
        self._cache: dict[str, np.ndarray] = {}
        self._lock = threading.Lock()

    def encode(self, texts: list[str]) -> np.ndarray:
        """One row per text. Approved claims repeat on every query, so vectors are cached by text."""
        with self._lock:
            missing = list(dict.fromkeys(text for text in texts if text not in self._cache))
        if missing:
            vectors = self._run(missing)
            with self._lock:
                if len(self._cache) + len(missing) > CACHE_SIZE:
                    self._cache.clear()
                self._cache.update(zip(missing, vectors))
        with self._lock:
            return np.vstack([self._cache[text] for text in texts])

    def _run(self, texts: list[str]) -> np.ndarray:
        rows = []
        for start in range(0, len(texts), BATCH_SIZE):
            encodings = self._tokenizer.encode_batch(texts[start:start + BATCH_SIZE])
            ids = np.array([encoding.ids for encoding in encodings], dtype=np.int64)
            mask = np.array([encoding.attention_mask for encoding in encodings], dtype=np.int64)
            hidden = self._session.run(
                None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)},
            )[0]
            # The export has no pooling layer, so the sentence vector is the [CLS] token's state.
            # On the claim-matching set this beat averaging all tokens (docs/eval/claim-matching.md).
            cls = hidden[:, 0]
            rows.append(cls / np.linalg.norm(cls, axis=1, keepdims=True))
        return np.vstack(rows)


@lru_cache(maxsize=1)
def load_encoder() -> SentenceEncoder | None:
    model_dir = getattr(settings, "RUMOUR_MODEL_DIR", "")
    if not model_dir:
        return None
    try:
        return SentenceEncoder(Path(model_dir))
    except Exception:
        logger.exception("Could not load the rumour model from %s; matching uses TF-IDF.", model_dir)
        return None
