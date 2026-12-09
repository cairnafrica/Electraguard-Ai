"""Place names in rumour text, so a rumour about one state is not answered with another state's answer.

Sentence models place "Kano" and "Kaduna" close together, which is right for meaning and wrong for
rumours: the approved answer for one place says nothing about the other. The list covers the 36
states and the FCT, each optionally followed by an LGA label such as "LGA-2" as in the starter pack.
Names must be capitalised: "imo" is a common Yoruba word and "delta", "rivers" and "plateau" are
English ones. Lowercase text simply gets no place check, which leaves the score unchanged.
"""

import re

STATES = (
    "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa", "Benue", "Borno", "Cross River",
    "Delta", "Ebonyi", "Edo", "Ekiti", "Enugu", "Gombe", "Imo", "Jigawa", "Kaduna", "Kano", "Katsina",
    "Kebbi", "Kogi", "Kwara", "Lagos", "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau",
    "Rivers", "Sokoto", "Taraba", "Yobe", "Zamfara", "FCT", "Abuja",
)
PLACE_PATTERN = re.compile(
    r"\b(" + "|".join(state.replace(" ", r"[\s-]") for state in STATES) + r")\b(?:\s+(?i:lga)[\s-]?(\d+))?"
)


def places(text: str) -> frozenset[tuple[str, str | None]]:
    """(state, LGA number or None) for each place named in the text."""
    return frozenset(
        (re.sub(r"[\s-]+", " ", match.group(1)).casefold(), match.group(2))
        for match in PLACE_PATTERN.finditer(text)
    )


def places_conflict(first: str, second: str) -> bool:
    """True when both texts name places and none of them can be the same place.

    "Kano" fits "Kano LGA-1"; "Kano LGA-1" does not fit "Kano LGA-2" or "Kaduna".
    """
    first_places, second_places = places(first), places(second)
    if not first_places or not second_places:
        return False
    return not any(
        state == other_state and (lga is None or other_lga is None or lga == other_lga)
        for state, lga in first_places
        for other_state, other_lga in second_places
    )
