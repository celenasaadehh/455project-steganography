"""Automated tests for the website's extras (Member 3's extras.py).

extras.py adds four features on top of Member 1's and Member 2's carriers:
  * self-destruct date: written in front of the message before it is hidden;
  * split secret: 2-of-2 XOR sharing, part 1 = random pad R, part 2 = message XOR R;
  * spread over several pictures: the message cut into numbered pieces;
  * QR code of a stego text.
These tests call extras.py directly. The website tests (test_integration.py) check the
same features through the real Hide and Reveal pages.

Run from the "Member 5" folder:
    python -m unittest tests.test_extras -v
"""
from __future__ import annotations

import itertools
import os
import sys
import unittest
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
from common import image_stego, text_stega, to_bytes  # noqa: E402

try:
    import extras  # noqa: E402  (Member 3)
except ImportError:  # pragma: no cover
    raise unittest.SkipTest("Member 3's extras.py is not in the repository")


def body(share: bytes) -> bytes:
    return extras.parse_share(share)[2]


class SplitSecretTests(unittest.TestCase):
    """Two halves: each alone is random noise, both together give the message."""

    SECRET = "Meet me at the library at 5pm. مرحبا 🔐".encode("utf-8")

    def test_the_two_halves_rebuild_the_message_in_either_order(self):
        for secret in (self.SECRET, b"x", bytes(range(256)) * 4):
            with self.subTest(length=len(secret)):
                first, second = extras.split_secret(secret)
                self.assertEqual(extras.join_shares(first, second), secret)
                self.assertEqual(extras.join_shares(second, first), secret)
                self.assertEqual(extras.combine([second, first]), secret)

    def test_halves_are_labelled_with_one_id_and_their_part_number(self):
        first, second = extras.split_secret(self.SECRET)
        (id1, part1, body1), (id2, part2, body2) = extras.parse_share(first), extras.parse_share(second)
        self.assertEqual(id1, id2)
        self.assertEqual((part1, part2), (1, 2))
        self.assertEqual(len(body1), len(self.SECRET))
        self.assertEqual(len(body2), len(self.SECRET))
        self.assertNotIn(self.SECRET, first + second)

    def test_each_half_alone_gives_no_information(self):
        # A one-time pad: whatever the message, each half on its own is uniformly random.
        # 1. The same message split twice gives completely different halves.
        a1, a2 = extras.split_secret(self.SECRET)
        b1, b2 = extras.split_secret(self.SECRET)
        self.assertNotEqual(body(a1), body(b1))
        self.assertNotEqual(body(a2), body(b2))
        # 2. For a message of all "A"s, both halves still use every byte value about equally often
        #    (chi-square test with 255 degrees of freedom: random data averages 255 and goes above 420
        #    about once in 3 billion runs; a half that leaked the "A"s would score in the millions).
        secret = b"A" * 65536
        for name, half in zip(("part 1", "part 2"), (body(h) for h in extras.split_secret(secret))):
            with self.subTest(half=name):
                counts = Counter(half)
                expected = len(half) / 256
                chi_square = sum((counts.get(v, 0) - expected) ** 2 / expected for v in range(256))
                self.assertLess(chi_square, 420)
        # 3. Any half fits any message of the same length: for a given part 2, every candidate
        #    message has a part 1 that the real join_shares() turns into that message, so part 2
        #    alone rules nothing out.
        _, part2 = extras.split_secret(b"attack at dawn!")
        ident = extras.parse_share(part2)[0]
        for guess in (b"attack at dawn!", b"retreat at ten.", b"\x00" * 15):
            with self.subTest(guess=guess):
                pad = bytes(x ^ y for x, y in zip(body(part2), guess))
                made_up_part1 = extras.SPLIT_MAGIC + ident + b"\x01" + pad
                self.assertEqual(extras.join_shares(made_up_part1, part2), guess)

    def test_wrong_combinations_are_refused_with_a_clear_reason(self):
        first, second = extras.split_secret(self.SECRET)
        other_first, other_second = extras.split_secret(b"x" * len(self.SECRET))
        cases = {
            "the same half twice": ([first, first], "same half twice"),
            "a shortened half": ([first[:-1], second], "different messages"),
            "halves of two messages": ([first, other_second], "different messages"),
            "one half alone": ([first], "Add the other half"),
            "three halves": ([first, second, other_first], "exactly two halves"),
            "a half and a normal message": ([first, b"plain message"], "different messages"),
        }
        for name, (raws, reason) in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(extras.ShareMismatch) as caught:
                    extras.combine(raws)
                self.assertIn(reason, str(caught.exception))

    def test_a_normal_message_is_not_mistaken_for_a_half(self):
        for message in (b"", b"plain message", b"\x1fSPLIT", extras.SPLIT_MAGIC):
            with self.subTest(message=message):
                self.assertIsNone(extras.parse_share(message))


class SpreadTests(unittest.TestCase):
    """A long message cut into numbered pieces, one per picture."""

    SECRET = os.urandom(1000)

    def test_chain_pieces_and_combine_rebuild_the_message_in_any_order(self):
        pieces = extras.chain_pieces(self.SECRET, [300, 400, 500])
        self.assertEqual([index for index, _ in pieces], [0, 1, 2])
        datas = [piece for _, piece in pieces]
        for order in itertools.permutations(datas):
            with self.subTest(order=[datas.index(d) + 1 for d in order]):
                self.assertEqual(extras.combine(list(order)), self.SECRET)

    def test_every_piece_is_numbered_and_fits_its_picture(self):
        room = [300, 400, 500]
        pieces = extras.chain_pieces(self.SECRET, room)
        for k, (index, piece) in enumerate(pieces):
            ident, number, total, _ = extras.parse_piece(piece)
            self.assertEqual((number, total), (k, 3))
            self.assertLessEqual(len(piece), room[index])
        self.assertEqual(len({extras.parse_piece(p)[0] for _, p in pieces}), 1)   # one id for the whole message

    def test_only_the_pictures_that_are_needed_are_used(self):
        pieces = extras.chain_pieces(b"short", [300, 400, 500])
        self.assertEqual(len(pieces), 1)
        self.assertEqual(extras.combine([pieces[0][1]]), b"short")

    def test_pictures_too_small_to_help_are_skipped(self):
        pieces = extras.chain_pieces(self.SECRET, [10, extras.CHAIN_HEAD, 600, 600])
        self.assertEqual([index for index, _ in pieces], [2, 3])
        self.assertEqual(extras.combine([p for _, p in pieces]), self.SECRET)

    def test_not_enough_room_gives_none(self):
        self.assertIsNone(extras.chain_pieces(self.SECRET, [300, 300]))
        self.assertIsNone(extras.chain_pieces(self.SECRET, []))

    def test_missing_pieces_are_named(self):
        datas = [p for _, p in extras.chain_pieces(self.SECRET, [200] * 6)]
        self.assertEqual(len(datas), 6)
        cases = {
            "one missing": (datas[:1] + datas[2:], "Add picture 2 of 6."),
            "two missing": ([datas[0], datas[2], datas[4], datas[5]], "Add pictures 2 and 4 of 6."),
            "three missing": (datas[1:4], "Add pictures 1, 5 and 6 of 6."),
        }
        for name, (given, message) in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(extras.ShareMismatch) as caught:
                    extras.combine(given)
                self.assertIn(message, str(caught.exception))

    def test_pieces_of_two_different_messages_are_refused(self):
        a = [p for _, p in extras.chain_pieces(self.SECRET, [600, 600])]
        b = [p for _, p in extras.chain_pieces(self.SECRET, [600, 600])]      # same text, new id
        with self.assertRaises(extras.ShareMismatch):
            extras.combine([a[0], b[1]])


class SelfDestructTests(unittest.TestCase):
    """The date is written inside the message, so it travels with it through hiding."""

    WHEN = datetime(2026, 12, 3, 18, 30, tzinfo=timezone.utc)

    def test_the_date_survives_hiding_and_revealing_in_text(self):
        wrapped = extras.wrap_expiry("see you at the demo", self.WHEN)
        for password in ("demo pass", None):
            with self.subTest(password=password):
                stego = text_stega.hide("Hello there, see you at lunch tomorrow.", wrapped, password)
                self.assertNotIn("2026-12-03", stego)
                self.assertEqual(extras.unwrap_expiry(text_stega.reveal(stego, password)),
                                 ("see you at the demo", self.WHEN))

    def test_the_date_survives_hiding_and_revealing_in_a_picture(self):
        wrapped = extras.wrap_expiry("مرحبا 🔐 picture", self.WHEN)
        picture = image_stego.embed(to_bytes(common.noise_image()), wrapped, password="demo pass").image
        revealed = image_stego.extract(picture, password="demo pass").decode("utf-8")
        self.assertEqual(extras.unwrap_expiry(revealed), ("مرحبا 🔐 picture", self.WHEN))

    def test_the_date_is_kept_to_the_minute_in_utc(self):
        beirut = datetime(2026, 12, 3, 20, 30, 45, tzinfo=timezone(timedelta(hours=2)))   # UTC+2, with seconds
        text, when = extras.unwrap_expiry(extras.wrap_expiry("x", beirut))
        self.assertEqual(text, "x")
        self.assertEqual(when, beirut.astimezone(timezone.utc).replace(second=0, microsecond=0))
        self.assertEqual(when.tzinfo, timezone.utc)

    def test_messages_without_a_date_pass_through_unchanged(self):
        for message in ("plain", "", "\x1eexp=not a date\x1ehello", "\x1eexp=2026-12-03T18:30Z no end"):
            with self.subTest(message=message):
                self.assertEqual(extras.unwrap_expiry(message), (message, None))
        self.assertEqual(extras.wrap_expiry("plain", None), "plain")

    def test_split_halves_keep_the_date(self):
        wrapped = extras.wrap_expiry("split and timed", self.WHEN).encode("utf-8")
        first, second = extras.split_secret(wrapped)
        self.assertEqual(extras.unwrap_expiry(extras.combine([second, first]).decode("utf-8")),
                         ("split and timed", self.WHEN))


class QrCodeTests(unittest.TestCase):
    def setUp(self):
        try:
            import segno  # noqa: F401
        except ImportError:
            self.skipTest("segno is not installed (pip install -r requirements.txt)")

    def test_a_stego_text_becomes_a_png_qr_code(self):
        stego = text_stega.hide("Scan me.", "via QR")
        uri = extras.qr_png_data_uri(stego)
        self.assertTrue(uri.startswith("data:image/png;base64,"))

    def test_text_too_long_for_a_qr_code_gives_a_clear_error(self):
        with self.assertRaises(extras.QrTooLong) as caught:
            extras.qr_png_data_uri("x" * 5000)
        self.assertIn("too long for a QR code", str(caught.exception))
        self.assertTrue(issubclass(extras.QrTooLong, ValueError))


if __name__ == "__main__":
    unittest.main()
