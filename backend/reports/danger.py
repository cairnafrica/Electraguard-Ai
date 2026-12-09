"""Danger words in English, Pidgin, Hausa, Yoruba and Igbo, shared by the rumour check and triage.

Terms are written without tone marks and dots because text is folded to plain ASCII before matching,
so a report typed with or without diacritics is treated the same. The Hausa, Yoruba and Igbo terms
have not yet had a native-speaker review.
"""

import re
from unicodedata import normalize

DANGER_TERMS = (
    # English and Pidgin
    "violence", "attack", "attacking", "attacked", "killed", "kill", "killing", "shooting", "shoot", "shot",
    "gunfire", "gunmen", "gun", "guns", "gunshot", "gunshots", "thugs", "bandits", "bomb", "machete",
    "cutlass", "cutlasses", "knife", "stab", "stabbed", "stabbing", "weapon", "weapons", "armed", "arson",
    "burning", "bleed", "bleeding", "blood", "injured", "wounded", "hurt", "danger", "emergency",
    # Hausa
    "bindiga", "harbi", "wuka", "makamai", "kashe", "kisa", "rauni", "yan daba",
    # Yoruba
    "ibon", "yinbon", "eje", "farapa", "iwa ipa", "ajinigbe",
    # Igbo
    "gbaa egbe", "gbara egbe", "ji egbe", "agba egbe", "mma agha", "obara", "meruru", "gburu", "tigburu",
    "omempu",
)
DANGER_PATTERN = re.compile(r"\b(" + "|".join(sorted(DANGER_TERMS, key=len, reverse=True)) + r")\b")


def has_danger_signal(text: str) -> bool:
    folded = normalize("NFKD", text or "").encode("ascii", "ignore").decode().casefold()
    return bool(DANGER_PATTERN.search(folded))
