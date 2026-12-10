from datetime import datetime
from io import BytesIO

from django.test import TestCase
from PIL import Image

from reference.models import KnownPollingUnit

from .photo_checks import WAT, check_photo, distance_km, read_metadata


def dms(value):
    degrees = int(value)
    minutes_full = (value - degrees) * 60
    minutes = int(minutes_full)
    return (float(degrees), float(minutes), round((minutes_full - minutes) * 60, 4))


def photo(position=None, taken=None):
    exif = Image.Exif()
    if position is not None:
        lat, lng = position
        exif[0x8825] = {1: "N" if lat >= 0 else "S", 2: dms(abs(lat)), 3: "E" if lng >= 0 else "W", 4: dms(abs(lng))}
    if taken is not None:
        exif[0x8769] = {0x9003: taken}
    result = BytesIO()
    Image.new("RGB", (8, 8), "green").save(result, format="JPEG", exif=exif)
    return result.getvalue()


class PhotoCheckTests(TestCase):
    unit = (12.0022, 8.5920)  # synthetic unit at Kano's centre

    @classmethod
    def setUpTestData(cls):
        KnownPollingUnit.objects.create(code="SIM-CHECK-1", latitude=cls.unit[0], longitude=cls.unit[1])
        KnownPollingUnit.objects.create(code="SIM-CHECK-2")

    def test_distance(self):
        self.assertAlmostEqual(distance_km((6.6018, 3.3515), (12.0022, 8.5920)), 830, delta=15)
        self.assertEqual(distance_km(self.unit, self.unit), 0)

    def test_reads_position_and_time(self):
        position, taken = read_metadata(photo((12.01, 8.6), "2026:12:12 09:30:00"))
        self.assertAlmostEqual(position[0], 12.01, places=4)
        self.assertAlmostEqual(position[1], 8.6, places=4)
        self.assertEqual(taken, datetime(2026, 12, 12, 9, 30, tzinfo=WAT))
        self.assertEqual(read_metadata(photo((-1.5, -2.25)))[0][0], -1.5)
        self.assertEqual(read_metadata(b"not a photo"), (None, None))

    def test_place_bands(self):
        day = datetime(2026, 12, 12, 10, 0, tzinfo=WAT)
        self.assertEqual(check_photo(photo((12.005, 8.595)), "SIM-CHECK-1", day)[0], "at_unit")
        self.assertEqual(check_photo(photo((12.03, 8.60)), "SIM-CHECK-1", day)[0], "nearby")
        self.assertEqual(check_photo(photo((6.60, 3.35)), "SIM-CHECK-1", day)[0], "far")
        self.assertEqual(check_photo(photo(), "SIM-CHECK-1", day)[0], "no_location")
        # Nothing to compare with: a unit without a position, or no unit at all.
        self.assertEqual(check_photo(photo((12.0, 8.6)), "SIM-CHECK-2", day)[0], "")
        self.assertEqual(check_photo(photo((12.0, 8.6)), "", day)[0], "")

    def test_time_bands_use_west_africa_time(self):
        late = datetime(2026, 12, 12, 22, 30, tzinfo=WAT)  # 21:30 UTC, still the 12th in Nigeria
        self.assertEqual(check_photo(photo(taken="2026:12:12 23:10:00"), "", late)[1], "same_day")
        self.assertEqual(check_photo(photo(taken="2026:12:11 23:10:00"), "", late)[1], "other_day")
        self.assertEqual(check_photo(photo(), "", late)[1], "no_time")
        self.assertEqual(check_photo(photo(taken="2026:12:12 23:10:00"), "", None)[1], "")
        self.assertEqual(check_photo(photo(taken="not a time"), "", late)[1], "no_time")
