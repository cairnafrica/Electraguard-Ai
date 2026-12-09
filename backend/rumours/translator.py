"""Optional translation of Hausa, Yoruba and Igbo queries into English: NLLB-200 distilled 600M, int8, on the CPU.

Matching scores the translation as well as the original text, because the approved claims are written in
English. The model files are not in the repository (about 620 MB). `scripts/fetch-translation-model.sh`
downloads them and checks their hash; `RUMOUR_TRANSLATION_DIR` points at the folder. Unset, nothing is
translated. Nothing here makes a network call. NLLB-200 is licensed CC BY-NC 4.0 (non-commercial use).
"""

import logging
import threading
from functools import lru_cache
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

TOKENIZER_FILE = "tokenizer.json"
ENGLISH = "eng_Latn"
NLLB_CODES = {"ha": "hau_Latn", "yo": "yor_Latn", "ig": "ibo_Latn"}
MAX_TOKENS = 128
BEAM_SIZE = 2
CACHE_SIZE = 1024


class EnglishTranslator:
    """Translates short messages into English. Repeated messages are answered from a cache."""

    name = "NLLB-200 distilled 600M (CTranslate2, int8)"

    def __init__(self, model_dir: Path):
        import ctranslate2
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(str(model_dir / TOKENIZER_FILE))
        # Gunicorn already runs one request per thread; one thread each avoids oversubscribing the CPU.
        self._translator = ctranslate2.Translator(
            str(model_dir), device="cpu", compute_type="int8", inter_threads=1, intra_threads=1,
        )
        self._cache: dict[tuple[str, str], str] = {}
        self._lock = threading.Lock()

    def translate(self, text: str, lang: str) -> str:
        key = (lang, text)
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        english = self._run(text, NLLB_CODES[lang])
        with self._lock:
            if len(self._cache) >= CACHE_SIZE:
                self._cache.clear()
            self._cache[key] = english
        return english

    def _run(self, text: str, source_code: str) -> str:
        tokens = self._tokenizer.encode(text, add_special_tokens=False).tokens[:MAX_TOKENS]
        result = self._translator.translate_batch(
            [[source_code, *tokens, "</s>"]],
            target_prefix=[[ENGLISH]],
            beam_size=BEAM_SIZE,
            max_decoding_length=MAX_TOKENS * 2,
        )
        # The hypothesis starts with the target language code that was forced as the prefix.
        ids = [self._tokenizer.token_to_id(token) for token in result[0].hypotheses[0][1:]]
        return self._tokenizer.decode(ids)


@lru_cache(maxsize=1)
def load_translator() -> EnglishTranslator | None:
    model_dir = getattr(settings, "RUMOUR_TRANSLATION_DIR", "")
    if not model_dir:
        return None
    try:
        return EnglishTranslator(Path(model_dir))
    except Exception:
        logger.exception("Could not load the translation model from %s; queries are not translated.", model_dir)
        return None


def english_version(text: str, lang: str | None) -> str | None:
    """The English translation of a Hausa, Yoruba or Igbo text, or None when translation is off or not needed."""
    if lang not in NLLB_CODES:
        return None
    translator = load_translator()
    if translator is None:
        return None
    try:
        return translator.translate(text, lang)
    except Exception:
        logger.exception("Translation failed; matching uses the original text only.")
        return None
