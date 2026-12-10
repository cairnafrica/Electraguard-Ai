"""How far from the chosen polling unit, and on which day, a photo says it was taken.

The phone's camera often writes a position and a time into the photo. The ElectraGuard app reads
them on the phone (ui/MediaCapture/photoCheck.ts) and sends only the answer. A photo that reaches
the server with its metadata is read here once, before it is cleaned. Either way only a coarse answer is kept ("within 1 km of the unit",
"the same day"). The position itself is never stored or logged, and the cleaned photo has no
metadata at all. Both answers come from the photo file, which the sender controls, so a
reviewer reads them as a hint, not as proof.
"""
from datetime import datetime
from io import BytesIO
from math import asin, cos, radians, sin, sqrt
from zoneinfo import ZoneInfo

from PIL import Image

WAT = ZoneInfo("Africa/Lagos")
GPS_IFD, EXIF_IFD = 0x8825, 0x8769
AT_UNIT_KM, NEARBY_KM = 1.0, 5.0


class Place:
    AT_UNIT, NEARBY, FAR, NO_LOCATION = "at_unit", "nearby", "far", "no_location"


class Time:
    SAME_DAY, OTHER_DAY, NO_TIME = "same_day", "other_day", "no_time"


PLACE_CHECKS = (Place.AT_UNIT, Place.NEARBY, Place.FAR, Place.NO_LOCATION)
TIME_CHECKS = (Time.SAME_DAY, Time.OTHER_DAY, Time.NO_TIME)


def distance_km(a, b):
    """Great-circle distance between two (latitude, longitude) pairs."""
    lat1, lng1, lat2, lng2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371.0 * asin(min(1.0, sqrt(h)))


def _degrees(value, ref):
    d, m, s = (float(part) for part in value)
    degrees = d + m / 60 + s / 3600
    return -degrees if ref in ("S", "W") else degrees


def read_metadata(raw):
    """(position or None, local datetime or None) from a photo's EXIF. Never raises."""
    try:
        with Image.open(BytesIO(raw)) as image:
            exif = image.getexif()
            gps = exif.get_ifd(GPS_IFD)
            stamp = exif.get_ifd(EXIF_IFD).get(0x9003) or exif.get(0x0132)
    except Exception:  # noqa: BLE001 - an unreadable header only means "no answer"
        return None, None
    position = None
    try:
        if gps.get(2) and gps.get(4):
            position = (_degrees(gps[2], gps.get(1)), _degrees(gps[4], gps.get(3)))
            if not (-90 <= position[0] <= 90 and -180 <= position[1] <= 180) or position == (0.0, 0.0):
                position = None
    except (TypeError, ValueError, ZeroDivisionError):
        position = None
    taken = None
    if isinstance(stamp, str):
        try:
            # Cameras write local time without a zone; for Nigeria that is West Africa Time.
            taken = datetime.strptime(stamp.strip("\x00 "), "%Y:%m:%d %H:%M:%S").replace(tzinfo=WAT)
        except ValueError:
            taken = None
    return position, taken


def unit_position(code):
    from reference.models import KnownPollingUnit

    if not code:
        return None
    row = KnownPollingUnit.objects.filter(pk=code, latitude__isnull=False).values_list("latitude", "longitude").first()
    return tuple(row) if row else None


def check_photo(raw, polling_unit_code, occurred_at):
    """("at_unit"|"nearby"|"far"|"no_location"|"", "same_day"|"other_day"|"no_time"|"").

    An empty answer means there was nothing to compare with: the unit has no position, or the
    report has no time.
    """
    position, taken = read_metadata(raw)
    place = ""
    unit = unit_position(polling_unit_code)
    if unit is not None:
        if position is None:
            place = Place.NO_LOCATION
        else:
            km = distance_km(position, unit)
            place = Place.AT_UNIT if km <= AT_UNIT_KM else Place.NEARBY if km <= NEARBY_KM else Place.FAR
    time = ""
    if occurred_at is not None:
        if taken is None:
            time = Time.NO_TIME
        else:
            time = Time.SAME_DAY if taken.date() == occurred_at.astimezone(WAT).date() else Time.OTHER_DAY
    return place, time
