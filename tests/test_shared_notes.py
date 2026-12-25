"""The versioned DJ notes: reading `dj_notes/`, matching songs, and the local library."""
from __future__ import annotations

import json
import shutil
import subprocess
import textwrap
import time
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from brain import (
    bunch_store, collection_registry, library_index, note_files, order_constraints, plan_bunch_activation,
    plan_notes, plan_paths, plan_store, shared_notes,
)
from brain.api import api_dj_notes
from brain.api.common import ApiError
from brain.build_mix_plan import track_directives
from brain.mix_order_brief import order_from_brief, place_block_in_region
from brain.note_files import Order, SongName, clock, load, same_song, seconds, shift_for
from brain.plan_types import OrderConstraints

ROOT = Path(__file__).parents[1]

DECISION = """
[[song]]
artist = "The Firm"
title = "Executive Decision"
album = "The Album"
length = "3:43"

[[song.note]]
words = "The beat really starts at 0:14. Leave out the harmony before it."
strength = "must"
start = "0:13.54"
never_before = "0:13.4"
by = "Ernest"
date = 2026-12-24
"""

COVER = """
[[song]]
artist = "Dr. Dre"
title = "Deep Cover (feat. Snoop Doggy Dogg)"
length = "4:16.6"

[[song.note]]
words = "Start at the bass line."
start = "0:16.28"

[[song.copy]]
album = "First Round Knock Out"
length = "4:16.1"
shift = -0.95
"""

PAIR = """
[[order]]
songs = [
  { artist = "Dr. Dre", title = "Deep Cover (feat. Snoop Doggy Dogg)" },
  { artist = "Big Pun", title = "Twinz (Deep Cover 98) feat. Fat Joe" },
]
together = "this order"
words = "Pair them, Deep Cover first."
"""


class Files(unittest.TestCase):
    """A folder of note files and an empty library of its own."""

    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.notes = self.root / "dj_notes"
        self.notes.mkdir()
        self.index = self.root / "library.sqlite3"
        for target, name, value in (
            (note_files, "NOTES_DIR", self.notes),
            (collection_registry, "DEFAULT_REGISTRY", self.root / "none.json"),
            (library_index, "DEFAULT_INDEX", self.index),
            (bunch_store, "DEFAULT_INDEX", self.index),
            (plan_notes, "DEFAULT_INDEX", self.index),
            (plan_paths, "DEFAULT_PLANS_DIR", self.root / "plans"),
        ):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, text: str, name: str = "notes.toml") -> None:
        (self.notes / name).write_text(textwrap.dedent(text), encoding="utf-8")

    def song(self, track_id: str, artist: str, title: str, length: float, note: str = "", album: str = "") -> None:
        with closing(library_index.connect(self.index)) as db, db:
            db.execute(
                "INSERT INTO tracks(track_id,root,title,artist,album,duration_seconds,dj_notes,size_bytes,mtime_ns,"
                "first_seen_at,last_seen_at,available,tag_status) VALUES(?,?,?,?,?,?,?,1,1,1,1,1,'ok')",
                (track_id, "/", title, artist, album, length, note),
            )

    def note(self, track_id: str) -> str:
        with closing(library_index.connect(self.index)) as db:
            return db.execute("SELECT dj_notes FROM tracks WHERE track_id=?", (track_id,)).fetchone()[0]

    def type_note(self, track_id: str, text: str) -> None:
        with closing(library_index.connect(self.index)) as db, db:
            db.execute("UPDATE tracks SET dj_notes=? WHERE track_id=?", (text, track_id))

    def states(self) -> dict[str, str]:
        return {item.label: item.state for item in shared_notes.status().items}


class ReadingTest(Files):
    def test_the_repo_s_own_notes_are_well_formed(self) -> None:
        book = load(ROOT / "dj_notes")
        self.assertEqual(book.problems, [])
        self.assertGreater(len(book.songs), 20)
        self.assertGreater(len(book.orders), 8)

    def test_times_read_the_way_a_player_shows_them(self) -> None:
        self.assertEqual((seconds("2:47.5"), seconds("1:00:03"), seconds(12)), (167.5, 3603.0, 12.0))
        self.assertEqual((clock(167.2), clock(180), clock(42.98), clock(256.6, decimals=1)), ("2:47.2", "3:00", "0:42.98", "4:16.6"))
        for wrong in ("2:75", "soon", -1, True, None):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                seconds(wrong)

    def test_a_broken_entry_is_reported_and_hides_nothing_else(self) -> None:
        cases = {
            "`words` is for plain words": 'words = "Use cue_seconds=12 here"',
            "no planner setting in words": 'words = "It says full_track in the tag"',
            "end before start": 'words = "x"\nskip = ["2:00", "1:00"]',
            "past the end": 'words = "x"\nleave_by = "9:00"',
            "unknown field": 'words = "x"\nstarts = "0:10"',
            "unknown setting": 'words = "x"\nsettings = "warp_speed=9"',
            "strength": 'words = "x"\nstrength = "maybe not"',
            "no words": 'start = "0:10"',
            "limit without a start": 'words = "x"\nnever_before = "0:10"',
        }
        for name, note in cases.items():
            with self.subTest(name):
                self.write(DECISION + f'\n[[song]]\nartist = "A"\ntitle = "B"\nlength = "4:00"\n[[song.note]]\n{note}\n')
                book = load(self.notes)
                self.assertEqual([song.title for song in book.songs], ["Executive Decision"])
                self.assertEqual(len(book.problems), 1)
                self.assertIn("notes.toml, song 2 (A — B)", book.problems[0])

    def test_a_file_that_is_not_toml_is_reported(self) -> None:
        self.write(DECISION)
        self.write("[[song]\nbroken", "other.toml")
        book = load(self.notes)
        self.assertEqual((len(book.songs), len(book.problems)), (1, 1))


class MatchingTest(Files):
    def test_a_time_point_only_fits_the_recording_it_was_heard_on(self) -> None:
        self.write(COVER)
        song = load(self.notes).songs[0]
        self.assertEqual(shift_for(song, "Dr. Dre", "Deep Cover (ft. Snoop Dogg)", 256.65), 0.0)
        self.assertEqual(shift_for(song, "Dr. Dre", "Deep Cover", 256.1), -0.95)  # a compared copy
        self.assertIsNone(shift_for(song, "Dr. Dre", "Deep Cover", 255.2))  # nobody compared this one
        self.assertIsNone(shift_for(song, "Dr. Dre", "Deep Cover (Instrumental)", 256.6))
        self.assertIsNone(shift_for(song, "Dr. Dre", "Deep Cover", None))

    def test_names_survive_the_ways_music_is_tagged(self) -> None:
        self.write(DECISION.replace("The Firm", "The Notorious B.I.G.").replace("Executive Decision", "Who Shot Ya"))
        song = load(self.notes).songs[0]
        for artist, title in (("The_Notorious_BIG", "Who_Shot_Ya"), ("Various Artists", "Notorious B.I.G. - Who Shot Ya")):
            with self.subTest(artist=artist):
                self.assertEqual(shift_for(song, artist, title, 223.0), 0.0)

    def test_an_order_note_means_the_song_on_any_pressing_but_not_a_remix(self) -> None:
        name = SongName("Jay-Z", "Can I Live")
        self.assertTrue(same_song(name, "Jay-Z", "Can I Live (Album Version)"))
        self.assertTrue(same_song(SongName("Dr. Dre", "Deep Cover"), "Dr. Dre & Snoop Doggy Dogg", "Deep Cover"))
        self.assertFalse(same_song(name, "Jay-Z", "Can I Live (Remix)"))
        self.assertFalse(same_song(name, "Jay-Z", "Can I Live II"))
        intro = SongName("Nas", "Album Intro", album="It Was Written")
        self.assertTrue(same_song(intro, "Nas", "Album Intro", "1996 - It Was Written"))
        self.assertFalse(same_song(intro, "Nas", "Album Intro", "I Am..."))


class AddingTest(Files):
    def setUp(self) -> None:
        super().setUp()
        self.write(DECISION)
        self.song("/firm.mp3", "The Firm", "Executive Decision", 223.0)

    def test_a_note_reaches_the_planner_and_adding_twice_changes_nothing(self) -> None:
        self.assertEqual(self.states(), {"The Firm — Executive Decision": "new"})
        self.assertEqual(len(shared_notes.add()), 1)
        text = self.note("/firm.mp3")
        read = track_directives({"dj_notes": text})
        self.assertEqual((read["cue_seconds"], read["mandatory_start_seconds"]), (13.54, 13.4))
        self.assertIn("[Ernest 2026-12-24, must] The beat really starts at 0:14.", text)
        self.assertEqual(shared_notes.add(), [])
        self.assertEqual(self.note("/firm.mp3"), text)

    def test_what_a_person_typed_stays_and_wins(self) -> None:
        self.type_note("/firm.mp3", "I like it from the top; cue_seconds=20")
        shared_notes.add()
        text = self.note("/firm.mp3")
        self.assertTrue(text.endswith("I like it from the top; cue_seconds=20"))
        self.assertEqual(track_directives({"dj_notes": text})["cue_seconds"], 20)
        [item] = shared_notes.status().items
        self.assertEqual(item.songs[0].own_settings, ["cue_seconds=20"])

    def test_a_newer_note_in_the_file_replaces_the_line_only(self) -> None:
        self.type_note("/firm.mp3", "typed by hand")
        shared_notes.add()
        self.write(DECISION.replace("0:13.54", "0:14.84"))
        self.assertEqual(self.states(), {"The Firm — Executive Decision": "changed"})
        shared_notes.add()
        text = self.note("/firm.mp3")
        self.assertIn("cue_seconds=14.84", text)
        self.assertNotIn("13.54", text)
        self.assertEqual(text.count("[dj_notes/"), 1)
        self.assertTrue(text.endswith("\ntyped by hand"))

    def test_an_edited_line_and_a_deleted_note_stay_the_way_a_person_left_them(self) -> None:
        shared_notes.add()
        edited = self.note("/firm.mp3").replace("cue_seconds=13.54", "cue_seconds=30")
        self.type_note("/firm.mp3", edited)
        self.assertEqual(self.states(), {"The Firm — Executive Decision": "edited"})
        self.assertEqual((shared_notes.add(), self.note("/firm.mp3")), ([], edited))
        self.type_note("/firm.mp3", "")
        self.assertEqual(self.states(), {"The Firm — Executive Decision": "removed"})
        self.assertEqual((shared_notes.add(), self.note("/firm.mp3")), ([], ""))

    def test_take_out_and_ask_for_it_again(self) -> None:
        self.type_note("/firm.mp3", "typed by hand")
        [item] = shared_notes.add()
        shared_notes.remove([item.key])
        self.assertEqual(self.note("/firm.mp3"), "typed by hand")
        self.assertEqual(shared_notes.add(), [])  # it stays out
        self.assertEqual(len(shared_notes.add([item.key])), 1)
        self.assertIn("cue_seconds=13.54", self.note("/firm.mp3"))
        with self.assertRaises(KeyError):
            shared_notes.add(["no such note"])

    def test_dry_run_and_other_recordings_change_nothing(self) -> None:
        self.song("/live.mp3", "The Firm", "Executive Decision (Live)", 301.0)
        self.assertEqual(len(shared_notes.add(dry_run=True)), 1)
        self.assertEqual((self.note("/firm.mp3"), self.note("/live.mp3")), ("", ""))
        shared_notes.add()
        self.assertEqual(self.note("/live.mp3"), "")

    def test_a_copy_that_runs_earlier_gets_its_own_times(self) -> None:
        self.write(COVER)
        self.song("/a.mp3", "Dr. Dre", "Deep Cover", 256.6)
        self.song("/b.mp3", "Dr. Dre", "Deep Cover", 256.1)
        shared_notes.add()
        cues = [track_directives({"dj_notes": self.note(name)})["cue_seconds"] for name in ("/a.mp3", "/b.mp3")]
        self.assertEqual(cues, [16.28, 15.33])

    def test_added_since_counts_the_songs_a_built_mix_does_not_follow(self) -> None:
        before = time.time() - 5
        shared_notes.add()
        self.assertEqual(shared_notes.added_since(before, ["/firm.mp3"]), 1)
        self.assertEqual(shared_notes.added_since(before, ["/other.mp3"]), 0)
        self.assertEqual(shared_notes.added_since(time.time() + 5, ["/firm.mp3"]), 0)


class SavingTest(Files):
    TYPED = "Come in on the hook (Ernest, 2026-10-02); cue_seconds=45.2; exit_before_seconds=200"

    def test_a_typed_note_comes_back_with_the_same_settings(self) -> None:
        self.song("/a.mp3", "Case", "Touch Me Tease Me", 262.4, self.TYPED, album="Case [FLAC]")
        self.assertEqual(shared_notes.save(), ["Case — Touch Me Tease Me"])
        self.assertEqual(shared_notes.save(), [])
        book = load(self.notes)
        self.assertEqual(book.problems, [])
        self.assertEqual(book.songs[0].album, "Case")
        back = track_directives({"dj_notes": "; ".join(shared_notes.planner_settings(book.songs[0]))})
        self.assertEqual(back, track_directives({"dj_notes": self.TYPED}))
        # Here it is typed already, so nothing is added on top of it.
        self.assertEqual(self.states(), {"Case — Touch Me Tease Me": "typed"})
        self.assertEqual((shared_notes.add(), self.note("/a.mp3")), ([], self.TYPED))

    def test_planner_settings_move_with_a_copy_but_a_start_at_the_top_stays(self) -> None:
        self.write('''
[[song]]
artist = "Case"
title = "Touch Me Tease Me"
length = "4:22.4"

[[song.note]]
words = "x"
settings = "cue_seconds=0; trust_cue_seconds; ride_beats=64; exit_before_seconds=172.35"

[[song.copy]]
length = "4:23.4"
shift = 0.27
''')
        (song,) = load(self.notes).songs
        self.assertEqual(shared_notes.planner_settings(song),
                         ["cue_seconds=0", "trust_cue_seconds", "ride_beats=64", "exit_before_seconds=172.35"])
        self.assertEqual(shared_notes.planner_settings(song, 0.27),
                         ["cue_seconds=0", "trust_cue_seconds", "ride_beats=64", "exit_before_seconds=172.62"])

    def test_a_copy_added_to_a_saved_note_by_hand_is_kept(self) -> None:
        self.song("/a.mp3", "Case", "Touch Me Tease Me", 262.4, self.TYPED)
        shared_notes.save()
        saved = self.notes / shared_notes.SAVE_FILE
        copy = '\n[[song.copy]]\nalbum = "Best Of"\nlength = "4:23.4"\nshift = 0.27\n'
        saved.write_text(saved.read_text() + copy)
        self.assertEqual(shared_notes.save(), [])
        self.assertTrue(saved.read_text().endswith(copy))
        with closing(library_index.connect(self.index)) as db, db:
            db.execute("UPDATE tracks SET dj_notes = 'Long blend; cue_seconds=12'")
        self.assertEqual(len(shared_notes.save()), 1)
        (song,) = load(self.notes).songs
        self.assertEqual((song.notes[0].words, len(song.copies)), ("Long blend", 1))
        self.assertTrue(saved.read_text().endswith(copy))

    def test_notes_saved_on_another_computer_are_kept(self) -> None:
        self.song("/a.mp3", "Case", "Touch Me Tease Me", 262.4, self.TYPED)
        shared_notes.save()
        with closing(library_index.connect(self.index)) as db, db:
            db.execute("DELETE FROM tracks")
        self.song("/b.mp3", "112", "Cupid", 252.0, "Long blend; cue_seconds=10")
        shared_notes.save()
        self.assertEqual({song.title for song in load(self.notes).songs}, {"Touch Me Tease Me", "Cupid"})


class OrderTest(Files):
    def setUp(self) -> None:
        super().setUp()
        self.meta = plan_store.create("Mix")
        self.rows = [
            {"track_id": f"/{n}.mp3", "artist": artist, "title": title, "bpm": 92.0 + n, "key": "Am", "duration_seconds": 240.0}
            for n, (artist, title) in enumerate((
                ("Big Pun", "Twinz (Deep Cover 98) feat. Fat Joe"), ("Nas", "Halftime"), ("Jay-Z", "Regrets"),
                ("Dr. Dre", "Deep Cover (feat. Snoop Doggy Dogg)"), ("AZ", "Rather Unique"), ("Mobb Deep", "Trife Life"),
                ("Nas", "The Message"), ("LL Cool J", "Make It Hot"), ("DeBarge", "I Like It"), ("Raekwon", "Criminology"),
            ))
        ]

    def constraints(self, given: OrderConstraints = OrderConstraints()) -> OrderConstraints:
        return order_constraints.with_dj_notes(self.meta.slug, self.rows, given)

    def test_only_added_notes_count_and_the_listed_order_is_kept(self) -> None:
        self.write(PAIR)
        self.assertEqual(self.constraints().groups, ())
        shared_notes.add()
        self.assertEqual(self.constraints().groups, (("/3.mp3", "/0.mp3"),))

    def test_a_bunch_in_this_mix_comes_first(self) -> None:
        self.write(PAIR)
        shared_notes.add()
        joined = self.constraints(OrderConstraints(groups=(("/1.mp3", "/3.mp3"),)))
        self.assertEqual(joined.groups, (("/1.mp3", "/3.mp3", "/0.mp3"),))
        blocked = self.constraints(OrderConstraints(groups=(("/3.mp3", "/1.mp3"),)))
        self.assertEqual(blocked.groups, (("/3.mp3", "/1.mp3"),))
        self.assertTrue(any("not followed" in note for note in blocked.notes))

    def test_any_order_turns_a_pair_round_where_a_bunch_needs_it(self) -> None:
        self.write(PAIR.replace("this order", "any order"))
        shared_notes.add()
        joined = self.constraints(OrderConstraints(groups=(("/3.mp3", "/1.mp3"),)))
        self.assertEqual(joined.groups, (("/0.mp3", "/3.mp3", "/1.mp3"),))

    def test_switched_off_waiting_and_other_mixes(self) -> None:
        self.write(PAIR + """
[[order]]
songs = [{ artist = "LL Cool J", title = "Make It Hot" }, { artist = "Warren G", title = "I Want It All" }]
words = "Same beat."

[[order]]
songs = [{ artist = "Nas", title = "Halftime" }]
place = "near the end"
only_in = ["another-mix"]
words = "Late, in that mix."
""")
        shared_notes.add()
        said = self.constraints().notes
        self.assertTrue(any("Make It Hot belongs with I Want It All, not in this mix" in note for note in said))
        self.assertFalse(any("Halftime" in note for note in said))
        key = next(order.key for order in shared_notes.added_orders() if order.ordered)
        plan_bunch_activation.set_order_note(self.meta.slug, key, False)
        self.assertEqual(self.constraints().groups, ())
        plan_bunch_activation.set_order_note(self.meta.slug, key, True)
        self.assertEqual(len(self.constraints().groups), 1)

    def test_a_place_moves_a_song_to_where_it_blends_best_in_that_part(self) -> None:
        order = [str(n) for n in range(10)]
        best_at_nine = lambda ids: -abs(ids.index("2") - 9)
        self.assertEqual(place_block_in_region(order, ["2"], "near_end", score=best_at_nine).index("2"), 9)
        self.assertEqual(place_block_in_region(order, ["2"], "near_end", score=best_at_nine, ends=(None, "9")).index("2"), 8)
        # A block that is already there is left alone, so a model's review of the order can agree with it.
        self.assertEqual(place_block_in_region(order, ["8"], "near_end"), order)
        self.assertEqual(place_block_in_region(order, ["9"], "near_start", ends=("0", "9")), order)

    def test_the_whole_way_to_a_running_order(self) -> None:
        with patch("brain.mix_order_brief._snare_confidence", return_value={}):
            ordered, notes, _ = order_from_brief(
                self.rows, "", engine="none", regions=[{"ids": ["/2.mp3"], "where": "near_end"}, {"ids": ["/gone.mp3"], "where": "early"}],
            )
        self.assertGreaterEqual([row["track_id"] for row in ordered].index("/2.mp3"), 8)
        self.assertEqual(len(ordered), len(self.rows))


class ApiTest(Files):
    def setUp(self) -> None:
        super().setUp()
        self.write(DECISION + PAIR)
        self.song("/firm.mp3", "The Firm", "Executive Decision", 223.0)
        self.song("/dre.mp3", "Dr. Dre", "Deep Cover (feat. Snoop Doggy Dogg)", 256.6)
        self.song("/pun.mp3", "Big Pun", "Twinz (Deep Cover 98)", 228.0)
        self.slug = plan_store.create("Mix").slug
        plan_store.set_active(self.slug)
        self.paths = plan_paths.resolve(self.slug)
        self.paths.selection.write_text(json.dumps({"track_ids": ["/firm.mp3", "/dre.mp3", "/pun.mp3"]}))
        self.reloads = 0
        self.app = SimpleNamespace(reload=self._reload)

    def _reload(self) -> None:
        self.reloads += 1

    def call(self, handler, body=None, query=None) -> dict:
        return handler(self.app, {}, "POST", body or {}, query or {})[0]

    def test_show_add_switch_off_and_take_out(self) -> None:
        shown = self.call(api_dj_notes.show)
        self.assertEqual((shown["plan"], shown["counts"]["new"], [item["in_set"] for item in shown["items"]]), (self.slug, 2, [True, True]))
        self.assertEqual((self.reloads, self.note("/firm.mp3")), (0, ""))
        self.paths.mix_plan.write_text("{}")
        added = self.call(api_dj_notes.add)
        self.assertEqual((added["counts"]["added"], len(added["touched"]), self.reloads), (2, 2, 1))
        song, order = added["items"]
        self.assertTrue(order["followed"])
        off = self.call(api_dj_notes.order, {"plan": self.slug, "key": order["key"], "enabled": False})
        self.assertFalse(off["items"][1]["followed"])
        self.call(api_dj_notes.remove, {"keys": [song["key"]]})
        self.assertEqual(self.note("/firm.mp3"), "")

    def test_a_song_that_is_not_in_the_set_is_named(self) -> None:
        self.paths.selection.write_text(json.dumps({"track_ids": ["/dre.mp3"]}))
        order = self.call(api_dj_notes.show)["items"][1]
        self.assertEqual((order["in_set"], order["waits_for"]), (True, ["Twinz (Deep Cover 98) feat. Fat Joe"]))

    def test_bad_requests_are_refused_plainly(self) -> None:
        for handler, body in (
            (api_dj_notes.remove, {}), (api_dj_notes.add, {"keys": []}), (api_dj_notes.add, {"keys": "all"}),
            (api_dj_notes.order, {"plan": self.slug, "key": "order-none", "enabled": True}),
            (api_dj_notes.order, {"plan": "no-such-plan", "key": "x", "enabled": True}),
        ):
            with self.subTest(body=body), self.assertRaises(ApiError):
                self.call(handler, body)

    def test_it_works_before_there_is_any_mix(self) -> None:
        with patch.object(plan_store, "get_active", return_value=None):
            shown = self.call(api_dj_notes.show)
        self.assertEqual((shown["plan"], shown["counts"]["new"]), (None, 2))


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class PageTest(unittest.TestCase):
    def test_the_curate_panel(self) -> None:
        result = subprocess.run(
            [shutil.which("node"), str(ROOT / "tests" / "dj_notes_frontend.cjs")], cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
