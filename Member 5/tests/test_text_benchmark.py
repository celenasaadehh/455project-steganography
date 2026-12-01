"""Automated tests for text_benchmark.py: the text-steganalysis benchmark.

A benchmark is only worth its numbers if its corpus really contains the hard cases it claims, if
every hiding method really hides (and can be read back) what it is given, and if the counting is
right. So each part is checked on cases with a known answer: the corpus (at least 300 texts, the
hand-written category counts written in the module docstring, and the hard cases: Persian ZWNJ,
Indic joiners, ideographic variation selectors, tag-sequence flags, keycaps, French no-break spaces,
Thai zero-width spaces, a byte-order mark, soft hyphens, CRLF, signatures, trailing tabs, thin
spaces); each of the seven hiding methods against a result worked out by hand (the exact SNOW
whitespace for one letter, the exact letters, joiners, tags, selectors and spaces), its 80-column
rule, its reader, the visible text it leaves and what the censor's wipe does to it; the Wilson bound
against published values; the tables on hand-made rows (the summaries, the list of false alarms and
of misses); and, end to end on a small run, that every cover is itself clean, that the team's packet
is found every time and never in a clean text, what the wipe changes in clean texts, how much of a
message it leaves, and that the seeded salts give the same texts every run.

The counts of the categories taken from the team's files (README files, Research.md, i18n.js) change
whenever a teammate edits those files, so only a minimum size is checked for them.

Four known blind spots of detect.check_text are pinned down here so that a change to the detector
shows up: SNOW whitespace placed after the last visible character is never seen, a single variation
selector after an emoji is treated as normal (and survives the wipe), a zero-width joiner between two
Arabic letters counts as spelling (so method (h) is never seen and survives the wipe), and look-alike
letters outside detect.py's own list are not seen.

scikit-image is not needed here (texts only).

Run from the "Member 5" folder:
    python -m unittest tests.test_text_benchmark -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import common  # noqa: E402  (puts Member 1, 2 and 3 on the path; Member 2's code needs cryptography)
except ImportError as error:
    raise unittest.SkipTest(f"a dependency is missing ({error}): pip install -r requirements.txt")

import numpy as np  # noqa: E402

import detect  # noqa: E402
import text_benchmark as tb  # noqa: E402
from common import text_stega  # noqa: E402

CORPUS = tb.clean_corpus()
BY_CATEGORY = {name: [t["text"] for t in CORPUS if t["category"] == name] for name in tb.categories(CORPUS)}
LONG_COVER = " ".join(tb.ENGLISH)
ARABIC_COVER = "\n\n".join(tb.ARABIC)
JOINERS = "(h) joiners in Arabic words"


def record(method: str, secret, password=None) -> dict:
    return {"method": method, "message": secret, "password": password}


def visible(method: str, text: str) -> str:
    """What a reader sees: the text with each method's hidden channel taken out."""
    if method == "(b) SNOW whitespace":
        return "\n".join(line.rstrip(" \t") for line in text.split("\n")).rstrip("\n")
    if method == "(c) homoglyphs":
        return "".join(tb.LATIN_OF.get(ch, ch) for ch in text)
    if method == "(d) zero-width per word gap":
        return "".join(ch for ch in text if ch not in tb.GAP_SYMBOLS)
    if method == "(e) tag characters":
        return "".join(ch for ch in text if not 0xE0000 <= ord(ch) <= 0xE007F)
    if method == "(f) variation selectors":
        return tb.SELECTORS.sub("", text)
    if method == JOINERS:
        return text.replace(tb.ZWJ, "")
    return "".join(" " if ch in tb.SPACE_SYMBOLS else ch for ch in text)


class CorpusTests(unittest.TestCase):
    def test_at_least_300_texts_and_the_docstring_counts_are_right(self):
        self.assertGreaterEqual(len(CORPUS), 300)
        written = [t for t in CORPUS if t["source"] == tb.WRITTEN]
        self.assertIn(f"{len(written)} texts in {len(tb.HAND_WRITTEN)} categories written for this benchmark",
                      tb.__doc__.replace("\n", " "))
        for name, texts in tb.HAND_WRITTEN:
            with self.subTest(category=name):
                self.assertGreaterEqual(len(texts), 6)
                self.assertEqual(len(BY_CATEGORY[name]), len(texts))          # no text written twice
                self.assertIn(f"{name} ({len(texts)})", tb.__doc__)

    def test_no_text_twice_and_every_id_unique(self):
        self.assertEqual(len({t["text"] for t in CORPUS}), len(CORPUS))
        self.assertEqual(len({t["id"] for t in CORPUS}), len(CORPUS))

    def test_the_local_files_are_read_and_fingerprinted(self):
        self.assertGreaterEqual(len(BY_CATEGORY[tb.INTERFACE]), 50)
        self.assertTrue(all(tb.ARABIC_LETTER.search(t) for t in BY_CATEGORY[tb.INTERFACE]))
        self.assertGreaterEqual(len(BY_CATEGORY["Markdown: team README files"]), 30)
        self.assertGreaterEqual(len(BY_CATEGORY["Markdown: Member 2's research notes"]), 30)
        sources = {t["source"] for t in CORPUS if t["source"] != tb.WRITTEN}
        self.assertEqual(len(sources), 3)
        self.assertTrue(all(f"(sha256 {tb.fingerprint(paths)})" in " ".join(sources)
                            for paths in (tb.README_FILES, tb.RESEARCH_NOTES, tb.INTERFACE_FILE)))

    def test_the_hard_cases_are_really_there(self):
        def anywhere(category: str, *pieces: str) -> bool:
            return all(any(p in t for t in BY_CATEGORY[category]) for p in pieces)

        self.assertTrue(anywhere("Persian, with ZWNJ", "\u200c"))
        self.assertTrue(anywhere("Hindi and other Indic", "्\u200d", "्\u200c", "්\u200d"))
        self.assertTrue(anywhere("Chinese and Japanese", "\U000E0100", "\ufe00", "\u3000"))
        self.assertTrue(anywhere("Emoji and social media", tb.ENGLAND, tb.SCOTLAND, tb.WALES, "\ufe0f\u20e3",
                                 "\ufe0e", "\U0001F3FD", "\u200d\U0001F466", "\U0001F1EB\U0001F1F7",
                                 "\u200d\U0001FA79", "\U0001F642\u200d↕\ufe0f"))
        self.assertTrue(anywhere("French, with no-break spaces", "\u202f!", "\u202f?", "\u00a0:", "\u202f;"))
        self.assertTrue(anywhere("Right-to-left with direction marks", "\u200e", "\u200f"))
        self.assertTrue(anywhere("Thai and Khmer, with zero-width spaces", "น\u200b", "ា\u200b"))
        self.assertTrue(anywhere("Copied from web pages and word processors", "\ufeff", "\u00ad", "\u2060",
                                 "y\u00a0t", "\u061c"))
        self.assertTrue(anywhere("E-mails", "\n-- \n", "on \nFriday"))
        self.assertTrue(anywhere("Code", "\t\n", "    \n"))
        self.assertTrue(anywhere("Numbers with thin spaces", "\u2009"))
        for text in BY_CATEGORY["Windows line breaks, CRLF"]:
            self.assertIn("\r\n", text)
            self.assertEqual(text.count("\n"), text.count("\r\n"))


class MethodTests(unittest.TestCase):
    def test_snow_known_answer(self):
        # length byte 1 and "A" = 00000001 01000001, padded to 000 000 010 100 000 100: 0, 0, 2, 4, 0, 4 spaces.
        stego = tb.snow_hide("short line", b"A")
        self.assertEqual(stego, "short line\t" + "\t" + "\t" + "  \t" + "    \t" + "\t" + "    \t")
        self.assertEqual(tb.snow_reveal(stego), b"A")

    def test_snow_keeps_lines_under_80_columns_and_adds_lines_at_the_end(self):
        cover = "x" * 79 + "\r\nshort\r\n" + "y" * 90
        stego = tb.snow_hide(cover, b"a longer secret")
        lines = stego.split("\r\n")
        self.assertEqual(lines[0], "x" * 79)                      # no room left on a 79-column line
        self.assertTrue(lines[1].startswith("short\t"))
        self.assertTrue(all(tb._columns(line) < tb.SNOW_LINE for line in lines[1:2] + lines[3:]))
        self.assertGreater(len(lines), 3)                          # blank lines added, with the cover's CR LF
        self.assertEqual(tb.snow_reveal(stego), b"a longer secret")
        self.assertEqual(tb._columns("ab\tc"), 9)

    def test_homoglyph_known_answer(self):
        stego = tb.homoglyph_hide("a" * 16, b"\xff")             # bits 00000001 11111111
        self.assertEqual(stego, "a" * 7 + "а" * 9)
        self.assertEqual(tb.homoglyph_reveal(stego), b"\xff")
        self.assertTrue(all(detect.LATIN_FOR[c] == latin for latin, c in tb.CYRILLIC_FOR.items()))

    def test_zero_width_per_gap_known_answer(self):
        cover = " ".join(["w"] * 17)                               # 16 gaps
        stego = tb.gaps_hide(cover, b"\x80")                       # bits 00000001 10000000
        self.assertEqual([stego.count(s) for s in tb.GAP_SYMBOLS], [14, 2])
        self.assertTrue(stego.startswith("w \u200bw \u200bw \u200bw \u200bw \u200bw \u200bw \u200bw \u200cw \u200cw"))
        self.assertEqual(tb.gaps_reveal(stego), b"\x80")

    def test_tag_characters_known_answer(self):
        stego = tb.tags_hide("Hello there", b"hi")
        self.assertEqual(stego, "Hello \U000E0068\U000E0069there")
        self.assertEqual(tb.tags_reveal(stego + f" {tb.SCOTLAND}"), b"hi")      # a real flag is not data
        self.assertEqual(tb.tags_hide("Hello", b"x"), "Hello\U000E0078")          # no space: at the end
        with self.assertRaises(ValueError):
            tb.tags_hide("Hello there", "é".encode())

    def test_variation_selectors_known_answer(self):
        self.assertEqual([tb.selector(b) for b in (0, 15, 16, 255)], ["\ufe00", "\ufe0f", "\U000E0100", "\U000E01EF"])
        self.assertEqual(tb.selectors_hide("Hi \U0001F600", b"A"), "Hi \U0001F600\U000E0131")
        self.assertEqual(tb.selector_placement("Hi \U0001F600"), "after an emoji")
        # never inside a flag, a skin-tone emoji or a keycap: then after the first letter
        self.assertEqual(tb.selectors_hide("Go \U0001F1EB\U0001F1F7 ok \U0001F44F\U0001F3FD", b"A"),
                         "G\U000E0131o \U0001F1EB\U0001F1F7 ok \U0001F44F\U0001F3FD")
        self.assertEqual(tb.selectors_reveal(tb.selectors_hide("Hello ❤\ufe0f", bytes(range(256)))),
                         bytes(range(256)))

    def test_unusual_spaces_known_answer(self):
        cover = " ".join("abcdefghi")                              # 8 spaces
        stego = tb.spaces_hide(cover, b"\x1b")                     # 00 00 00 01 | 00 01 10 11
        gaps = [ch for ch in stego if not ch.isalpha()]
        self.assertEqual(gaps, [" ", " ", " ", "\u2004", " ", "\u2004", "\u2005", "\u2006"])
        self.assertEqual(tb.spaces_reveal(stego), b"\x1b")

    def test_joiners_in_arabic_words_known_answer(self):
        cover = "ب" * 17                                           # 16 joined pairs
        stego = tb.joiners_hide(cover, b"\x80")                    # bits 00000001 10000000
        self.assertEqual(stego, "ب" * 8 + "\u200dب" + "\u200dب" + "ب" * 7)
        self.assertEqual(tb.joiners_reveal(stego), b"\x80")
        self.assertEqual(tb.joiner_gaps("بتل"), [1, 2])
        self.assertEqual(tb.joiner_gaps("لا دب"), [])             # lam-alef, a letter that joins only before it
        with self.assertRaises(ValueError):
            tb.joiners_hide("ب\u200dب" + "ب" * 20, b"x")           # a cover that already has joiners

    def test_every_method_reads_back_keeps_the_visible_text_and_is_wiped(self):
        for method in tb.METHODS:
            cover = ARABIC_COVER if method.name == JOINERS else LONG_COVER
            for secret in (b"x", b"meet me"):
                with self.subTest(method=method.name, secret=secret):
                    stego = method.hide(cover, secret)
                    self.assertNotEqual(stego, cover)
                    self.assertEqual(method.reveal(stego), secret)
                    self.assertEqual(visible(method.name, stego), cover)
                    wiped = detect.wipe_text(stego)["text"]
                    self.assertEqual(tb.message_gone(record(method.name, secret), wiped), method.name != JOINERS)
        stego = text_stega.hide(LONG_COVER, "x")
        self.assertFalse(tb.message_gone(record(tb.TEAM, "x"), stego))
        self.assertTrue(tb.message_gone(record(tb.TEAM, "x"), detect.wipe_text(stego)["text"]))

    def test_covers_that_are_too_short_are_refused(self):
        for hide in (tb.homoglyph_hide, tb.gaps_hide, tb.spaces_hide, tb.joiners_hide):
            with self.subTest(method=hide.__name__), self.assertRaises(ValueError):
                hide("a cat بتث", b"x")
        with self.assertRaises(ValueError):
            tb.snow_reveal("no whitespace here")


class KnownBlindSpotTests(unittest.TestCase):
    def test_snow_after_the_last_visible_character_is_seen(self):
        cover = tb.ENGLISH[0]                                      # one line of more than 80 columns
        stego = tb.snow_hide(cover, b"secret message")
        self.assertEqual(tb.snow_placement(cover, stego), "only after the last visible character")
        result = tb.assess(stego)
        # Two or more spaces, or a tab, at the very end of a text now count (one space at the end does not).
        self.assertNotEqual(result["levels"]["line-end spaces and tabs"], "none")
        self.assertNotEqual(result["blind"], "none")
        self.assertTrue(tb.message_gone(record("(b) SNOW whitespace", b"secret message"),
                                        detect.wipe_text(stego)["text"]))         # the wipe still removes it
        inside = tb.snow_hide("Line one\nLine two\nLine three\nLine four\nLine five\nend", b"secret message")
        self.assertEqual(tb.snow_placement("Line one\nLine two\nLine three\nLine four\nLine five\nend", inside),
                         "on line ends inside the text")
        self.assertEqual(tb.assess(inside)["blind"], "likely")

    def test_one_selector_after_an_emoji_is_not_seen_and_survives_the_wipe(self):
        stego = tb.selectors_hide("New puppy \U0001F436", b"k")
        self.assertEqual(tb.assess(stego)["blind"], "none")
        self.assertFalse(tb.message_gone(record("(f) variation selectors", b"k"), detect.wipe_text(stego)["text"]))
        longer = tb.selectors_hide("New puppy \U0001F436", b"key")
        self.assertEqual(tb.assess(longer)["blind"], "possible")
        self.assertEqual(tb.left_in(record("(f) variation selectors", b"key"), detect.wipe_text(longer)["text"]),
                         "part")                                   # the wipe keeps the first selector: "k"

    def test_joiners_inside_arabic_words_are_not_seen_and_survive_the_wipe(self):
        stego = tb.joiners_hide(ARABIC_COVER, b"meet at noon")
        self.assertGreaterEqual(stego.count(tb.ZWJ), 16)
        result = tb.assess(stego)
        self.assertEqual((result["blind"], result["found"]), ("none", False))
        self.assertEqual(tb.left_in(record(JOINERS, b"meet at noon"), detect.wipe_text(stego)["text"]), "all")

    def test_look_alikes_outside_the_detectors_list_are_not_seen(self):
        self.assertEqual(tb.assess("Hellօ wօrld and gօod mօrning")["blind"], "none")   # Armenian o
        self.assertEqual(tb.assess("Pɑris is the cɑpitɑl")["blind"], "none")             # Latin alpha
        self.assertEqual(tb.assess("Pаris is the cаpitаl")["blind"], "likely")           # Cyrillic a


class MeasureTests(unittest.TestCase):
    def test_assess_reads_each_detector(self):
        team = tb.assess(text_stega.hide("Hello there, see you at lunch tomorrow.", "hi"))
        self.assertTrue(team["found"])
        self.assertEqual(team["levels"]["invisible characters"], "strong")
        self.assertEqual(team["blind"], "likely")
        self.assertEqual(set(team["levels"]), set(tb.DETECTORS.values()))
        french = tb.assess("Bonjour\u202f! Ça va\u202f?")
        self.assertEqual((french["blind"], french["found"], tb.fired(french)), ("none", False, []))
        title = tb.assess("Mme\u00a0Durand vous attend.")            # typeset French: a known false alarm
        self.assertEqual(tb.fired(title), ["unusual spaces (weak)"])
        self.assertEqual(title["blind"], "possible")

    def test_wilson_upper_bound_known_values(self):
        self.assertAlmostEqual(tb.wilson_upper(0, 100), 3.8415 / 103.8415, places=4)
        self.assertAlmostEqual(tb.wilson_upper(5, 10), 0.7634, places=4)
        self.assertAlmostEqual(tb.wilson_upper(10, 10), 1.0, places=12)
        self.assertEqual(tb.wilson_upper(0, 0), 1.0)

    @staticmethod
    def stego_row(blind, found=False, gone=True, part=False, signs=(), level="none", ids=("t1",), chars=10):
        return {"method": "m", "variant": "v", "message_bytes": 1, "cover_category": "c", "blind": blind,
                "found": found, "gone_after_wipe": gone, "part_left_after_wipe": part, "fired": list(signs),
                "meant_detector": "x", "meant_level": level, "meant_detail": "d", "cover_ids": list(ids),
                "cover_chars": chars}

    def test_stego_summary_counts(self):
        row = self.stego_row
        rows = [row("likely", signs=["x (strong)"], chars=10), row("possible", signs=["x (weak)"], chars=20),
                row("none", gone=False, chars=30), row("none", found=True, part=True, ids=("t1", "t2"), chars=40),
                row("likely", found=True, signs=["x (strong)"], chars=50)]
        (summary,) = tb.summarise_stego(rows)
        self.assertEqual((summary["stego_texts"], summary["likely_pct"], summary["possible_or_likely_pct"]), (5, 40.0, 60.0))
        self.assertEqual((summary["found_own_format_pct"], summary["missed"]), (40.0, 1))
        self.assertEqual((summary["message_gone_after_wipe_pct"], summary["part_left_after_wipe_pct"]), (80.0, 20.0))
        self.assertEqual((summary["median_cover_chars"], summary["clean_texts_used"], summary["most_uses_of_one_text"]),
                         (30, 2, 5))
        self.assertEqual(summary["signs_given"], "x (strong): 2; x (weak): 1")

    def test_misses_are_every_text_not_likely_and_not_found(self):
        row = self.stego_row
        rows = [row("likely", level="strong"), row("possible", level="weak"), row("none"), row("none", found=True)]
        misses = tb.miss_rows(rows)
        self.assertEqual([(m["blind"], m["its_level"]) for m in misses], [("possible", "weak"), ("none", "none")])

    def test_clean_summary_counts(self):
        def row(category, blind, unchanged=True, signs=(), source="s", text="abc"):
            return {"id": f"{category}-{blind}", "category": category, "source": source, "text": text,
                    "blind": blind, "found": False, "unchanged_by_wipe": unchanged, "fired": list(signs),
                    "details": [f"{s} said so" for s in signs]}

        rows = [row("A", "none", source=tb.WRITTEN), row("A", "possible", False, ["y (weak)"], tb.WRITTEN, "abcde"),
                row("B", "likely", False, ["z (strong)"]), row("B", "none"), row("B", "none")]
        table = {r["category"]: r for r in tb.summarise_clean(rows)}
        self.assertEqual((table["A"]["possible_or_likely_pct"], table["A"]["likely"], table["A"]["median_chars"]),
                         (50.0, 0, 4))
        self.assertEqual(table["A"]["possible_or_likely_upper_95_pct"], round(100 * tb.wilson_upper(1, 2), 1))
        self.assertEqual(table["B"]["unchanged_by_wipe_pct"], 66.7)
        written, files, mean = table[tb.ALL_WRITTEN], table[tb.ALL_FILES], table[tb.MEAN_ROW]
        self.assertEqual((written["texts"], written["possible_or_likely"], written["likely"]), (2, 1, 0))
        self.assertEqual((files["texts"], files["possible_or_likely"], files["likely"]), (3, 1, 1))
        self.assertEqual(written["possible_or_likely_upper_95_pct"], "")          # no bound on a mix of strata
        self.assertAlmostEqual(mean["possible_or_likely_pct"], (50 + 33.3) / 2, delta=0.06)   # each category once
        self.assertAlmostEqual(mean["likely_pct"], (0 + 33.3) / 2, delta=0.06)
        self.assertEqual(files["false_alarm_signs"], "z (strong): 1")
        alarms = tb.false_alarm_rows(rows)
        self.assertEqual([(a["id"], a["blind"], a["signs"]) for a in alarms],
                         [("A-possible", "possible", "y (weak)"), ("B-likely", "likely", "z (strong)")])

    def test_shown_writes_invisible_characters_out(self):
        self.assertEqual(tb.shown("a\u200bb\r\n\tc\u00a0d"), "a<U+200B>b<CR><LF><TAB>c<U+00A0>d")
        self.assertEqual(tb.shown("x" * 200, limit=3), "xxx...")
        self.assertEqual(tb.shown("شُكرًا"), "شُكرًا")                     # Arabic marks stay as they are

    def test_cover_picker_joins_texts_until_there_is_room(self):
        pool = [{"text": f"w{i} w w", "category": "c"} for i in range(4)]
        picker = tb.CoverPicker(pool, np.random.default_rng(0))
        cover, used = picker.take(5, lambda c: c.count(" "))
        self.assertEqual(len(used), 3)                            # 2 + 2 + 2 spaces
        self.assertEqual(cover, "\n\n".join(t["text"] for t in used))
        second, _ = picker.take(0, lambda c: tb.UNLIMITED)
        self.assertNotIn(second, [t["text"] for t in used])
        with self.assertRaises(ValueError):
            picker.take(100, lambda c: c.count(" "))


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tb.run(lengths=(1, 16), covers=2, team_covers=1, passwords=(None,))
        cls.clean = {r["id"]: r for r in cls.data["clean_rows"]}

    def test_every_cover_is_itself_clean(self):
        self.assertEqual(len(self.data["records"]), 2 * 2 + len(tb.METHODS) * 2 * 2)
        for item in self.data["records"]:
            result = tb.assess(item["cover"])
            self.assertEqual((result["blind"], result["found"]), ("none", False), item["cover"][:40])
            self.assertTrue(all(self.clean[i]["blind"] == "none" for i in item["cover_ids"]))

    def test_the_team_packet_is_found_every_time_and_never_in_a_clean_text(self):
        team = [r for r in self.data["stego_rows"] if r["method"] == tb.TEAM]
        self.assertTrue(team and all(r["found"] and r["gone_after_wipe"] for r in team))
        self.assertFalse(any(r["found"] for r in self.data["clean_rows"]))
        for method in ("(d) zero-width per word gap", "(e) tag characters"):    # 16+ joiners, or any tag
            rows = [r for r in self.data["stego_rows"] if r["method"] == method]
            self.assertTrue(rows and all(r["blind"] == "likely" and r["meant_level"] == "strong" for r in rows))
        homoglyphs = [r for r in self.data["stego_rows"] if r["method"] == "(c) homoglyphs"]
        self.assertTrue(homoglyphs and all(r["blind"] != "none" for r in homoglyphs))
        joiners = [r for r in self.data["stego_rows"] if r["method"] == JOINERS]
        self.assertTrue(joiners and all(r["blind"] == "none" and not r["gone_after_wipe"] for r in joiners))

    def test_what_the_wipe_changes_in_clean_texts(self):
        self.assertTrue(all(r["unchanged_by_wipe"] for r in self.data["clean_rows"] if r["category"] == "English prose"))
        self.assertTrue(all(r["unchanged_by_wipe"] for r in self.data["clean_rows"]        # direction marks in
                            if r["category"] == "Right-to-left with direction marks"))     # right-to-left text are normal
        signature = self.clean["e-mails-001"]                      # "-- " signature line, not flagged
        self.assertEqual((signature["blind"], signature["unchanged_by_wipe"]), ("none", False))
        changes = {c["id"]: c for c in tb.wipe_changes(self.data["clean_rows"])}
        self.assertEqual(changes["e-mails-001"]["changes"], "' ' -> ''")
        self.assertEqual(changes["numbers-with-thin-spaces-001"]["changes"], "'<U+2009>' -> ' '")
        self.assertEqual(len(changes), sum(not r["unchanged_by_wipe"] for r in self.data["clean_rows"]))

    def test_how_much_of_a_message_the_wipe_leaves(self):
        def selectors(secret: bytes) -> dict:
            cover = "New puppy \U0001F436"
            return {"method": "(f) variation selectors", "variant": "after an emoji", "message_bytes": len(secret),
                    "cover": cover, "cover_category": "c", "cover_ids": ["c"], "stego": tb.selectors_hide(cover, secret),
                    "message": secret, "password": None}

        one, four = tb.measure_stego([selectors(b"k"), selectors(b"keys")])
        self.assertEqual((one["gone_after_wipe"], one["part_left_after_wipe"], one["blind"]), (False, False, "none"))
        self.assertEqual((four["gone_after_wipe"], four["part_left_after_wipe"]), (True, True))
        self.assertEqual((four["meant_detector"], four["meant_level"]), ("tags and variation selectors", "weak"))

    def test_longer_clean_documents_raise_more_alarms(self):
        joined = {r["category"]: r for r in tb.joined_documents(self.data["clean_rows"])}
        self.assertEqual(len(joined), len(tb.HAND_WRITTEN))
        for name in ("E-mails", "Code", "Numbers with thin spaces"):
            self.assertEqual(joined[name]["joined_document"], "likely", name)
            self.assertLess(joined[name]["single_texts_likely"], joined[name]["texts_joined"])
        self.assertEqual(joined["English prose"]["joined_document"], "none")

    def test_methods_table_gives_the_variants(self):
        table = tb.methods_table(self.data["stego_rows"])
        self.assertEqual([r["method"] for r in table if r["variant"] == "all"], list(tb.METHOD_NAMES))
        snow = [r for r in table if r["method"] == "(b) SNOW whitespace" and r["variant"] != "all"]
        self.assertEqual(sum(r["stego_texts"] for r in snow), 4)

    def test_seeded_salts_give_the_same_texts_every_run(self):
        quiet = {r["id"] for r in self.data["clean_rows"] if r["blind"] == "none"}
        runs = [tb.build_stego(self.data["clean"], quiet, np.random.default_rng(5), lengths=(1,), covers=1,
                               team_covers=1, passwords=(tb.PASSWORD,)) for _ in range(2)]
        self.assertEqual([r["stego"] for r in runs[0]], [r["stego"] for r in runs[1]])
        locked = runs[0][0]
        self.assertEqual(text_stega.reveal(locked["stego"], tb.PASSWORD), locked["message"])


if __name__ == "__main__":
    unittest.main()
