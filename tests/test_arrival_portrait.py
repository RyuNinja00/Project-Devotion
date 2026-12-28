"""Neutral profile creation and first portrait lifecycle, no provider calls."""
import base64
import struct
import zlib
from unittest.mock import patch
from test_devotion import Base, app, S

# Tiny valid PNG fixture, separate from bundled character art.
def chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload +
            struct.pack(">I", zlib.crc32(kind + payload)))


PNG = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(b"\x00\x30\x70\xB0")) + chunk(b"IEND", b""))


class ArrivalPortraitTests(Base):
    def portrait(self, **updates):
        return dict(data=base64.b64encode(PNG).decode(), label="Neutral portrait",
                    confirmed=True, **updates)

    def resident(self, **updates):
        return dict(name="Morgan", age=34, traits="A thoughtful cartographer.",
                    role="Resident", look="Short dark hair, blue jacket.",
                    greeting="Hello there.", **updates)

    def media_count(self):
        with app.db() as c:
            return c.execute("select count(*) from media").fetchone()[0]

    def test_create_with_initial_primary_and_replace_explicitly(self):
        before = self.media_count()
        i = self.do("profile", **self.resident(), arrivalPortrait=self.portrait())
        r = self.person(i)
        self.assertEqual(len(r["photos"]), 1)
        first = r["photos"][0]["id"]
        self.assertEqual(r["refs"], [first])
        self.assertEqual(self.media_count(), before + 1)
        second = self.do("upload", id=i, **self.portrait())
        self.assertEqual(self.person(i)["refs"], [first])
        self.do("photo", id=i, photo=second, op="primary")
        self.assertEqual(self.person(i)["refs"][0], second)
        self.reload()
        self.assertEqual(self.person(i)["refs"][0], second)

    def test_invalid_initial_portrait_does_not_create_resident_or_media(self):
        before = self.media_count()
        count = len(self.s["people"])
        for value in (None, {}, {"confirmed": False, "data": "x"},
                      {"confirmed": True, "data": "!!!!"},
                      {"confirmed": True, "data": base64.b64encode(b"not an image").decode()}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.do("profile", **self.resident(), arrivalPortrait=value)
                self.reload()
                self.assertEqual(len(self.s["people"]), count)
                self.assertEqual(self.media_count(), before)

    def test_existing_profile_cannot_replace_primary_through_creation_field(self):
        old = self.person("elena")["refs"][:]
        before = self.media_count()
        with self.assertRaises(ValueError):
            self.do("profile", id="elena", arrivalPortrait=self.portrait())
        self.reload()
        self.assertEqual(self.person("elena")["refs"], old)
        self.assertEqual(self.media_count(), before)

    def test_manual_create_still_works_without_portrait(self):
        i = self.do("profile", **self.resident())
        self.assertEqual(self.person(i)["refs"], [])
        self.assertEqual(self.person(i)["photos"], [])
        self.assertEqual(self.person(i)["traits"], "A thoughtful cartographer.")

    def test_duplicate_profile_never_leaves_media(self):
        before = self.media_count()
        self.do("profile", **self.resident())
        with self.assertRaises(ValueError):
            self.do("profile", **self.resident(), arrivalPortrait=self.portrait())
        self.assertEqual(self.media_count(), before)

    def test_failure_after_media_insert_rolls_back_profile_and_portrait(self):
        before = self.media_count()
        count = len(self.s["people"])
        with patch.object(S, "migrate", side_effect=ValueError("fixture rollback")):
            with self.assertRaises(ValueError):
                self.do("profile", **self.resident(), arrivalPortrait=self.portrait())
        self.reload()
        self.assertEqual(len(self.s["people"]), count)
        self.assertEqual(self.media_count(), before)
