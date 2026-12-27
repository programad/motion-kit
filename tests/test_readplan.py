"""A shot-local planning aid must keep all locks, durations and links."""
from itertools import product
from types import SimpleNamespace
import random
import unittest

from motionkit import expect
from motionkit.readplan import Plan, Read, suggest


def _enumerate(beats, cut):
    """Independent small-shot oracle. Generate legal times for each read first."""
    options = []
    for beat in beats:
        lo, hi = beat.window or (beat.start, beat.start)
        options.append(range(lo, min(cut - beat.hold, hi) + 1))
    schedules = set()
    for starts in product(*options):
        if any(a + b.hold > c for a, b, c in zip(starts, beats, starts[1:])):
            continue
        changes = [s - b.start for s, b in zip(starts, beats)]
        if all(changes[i] == changes[j]
               for i, a in enumerate(beats) for j, b in enumerate(beats)
               if i < j and a.link is not None and a.link == b.link):
            schedules.add((sum(map(abs, changes)), starts))
    return schedules


class ReadPlanning(unittest.TestCase):
    def test_clean_and_empty(self):
        self.assertEqual(suggest([], 10), Plan((), 0, True))
        beats = [Read(2, 4, (0, 5)), Read(6, 4)]
        self.assertEqual(suggest(iter(beats), 10, budget=0), Plan((2, 6), 0, True))

    def test_linked_reveals_match_the_existing_read_check(self):
        beats = (Read(24, 18, (0, 30), "pair"), Read(36, 18),
                 Read(60, 18, (36, 66), "pair"), Read(72, 12))
        answer = suggest(beats, 84)
        self.assertEqual(answer, Plan((18, 36, 54, 72), 12, True))

        def check(starts):
            entries = [(s / 24, label, "big" if label == "D" else "medium")
                       for s, label in zip(starts, "ABCD")]
            return expect.reads(SimpleNamespace(DUR=3.5, READS=entries), self.fail)

        self.assertEqual(len(check([b.start for b in beats])), 2)
        self.assertEqual(check(answer.starts), [])
        self.assertEqual(tuple(b.start for b in beats), (24, 36, 60, 72))

    def test_pinned_beat_freezes_its_link(self):
        beats = [Read(0, 2, (0, 3), "pair"), Read(5, 1, link="pair")]
        self.assertEqual(suggest(beats, 6), Plan((0, 5), 0, True))
        self.assertIsNone(suggest([Read(0, 1), *beats], 6))

    def test_incompatible_cycle_and_cut(self):
        self.assertIsNone(suggest([Read(1, 2, (0, 7), "a"), Read(2, 2, (0, 7)),
                                   Read(4, 1, (0, 7), "a")], 8, budget=0))
        self.assertIsNone(suggest([Read(7, 2)], 8))
        self.assertIsNone(suggest([Read(0, 9, (0, 7))], 8))
        self.assertIsNone(suggest([Read(0, 3), Read(2, 3)], 8))

    def test_allowed_window_excludes_original_start(self):
        self.assertEqual(suggest([Read(1, 3, (4, 6))], 7), Plan((4,), 3, True))

    def test_budget_does_not_claim_an_optimum_or_an_impossible_shot(self):
        beats = [Read(4, 3, (0, 11)), Read(5, 1, (0, 11))]
        legal = _enumerate(beats, 12)
        for limit in [0, 1, 2]:
            answer = suggest(beats, 12, budget=limit)
            self.assertFalse(answer.optimal)
            self.assertIn((answer.movement, answer.starts), legal)
        self.assertEqual(suggest(beats, 12), Plan((2, 5), 2, True))

    def test_reject_bad_inputs(self):
        for cut, budget in [(0, 2), (False, 2), (5.0, 1), (2, -1), (2, True)]:
            with self.assertRaises(ValueError):
                suggest([], cut, budget=budget)
        with self.assertRaises(TypeError):
            suggest([(0, 1)], 2)
        for bad in [Read(-1, 2), Read(8, 1), Read(0.0, 1), Read(True, 1), Read(0, 0),
                    Read(0, 1.5), Read(0, 1, (2, 1)), Read(0, 1, (0, 8)),
                    Read(0, 1, (-1, 1)), Read(0, 1, (0,)), Read(0, 1, (False, 1)),
                    Read(0, 1, link=" "), Read(0, 1, link=0)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                suggest([bad], 8)

    def _compare(self, beats, cut):
        expected = _enumerate(beats, cut)
        answer = suggest(beats, cut)
        if not expected:
            self.assertIsNone(answer, beats)
            self.assertIsNone(suggest(beats, cut, budget=0), beats)
            return
        cost, starts = min(expected)
        self.assertEqual(answer, Plan(starts, cost, True), beats)
        fallback = suggest(beats, cut, budget=0)
        self.assertIn((fallback.movement, fallback.starts), expected, beats)
        if fallback.optimal:
            self.assertEqual(fallback, answer, beats)

    def test_exhaustive_small_shots(self):
        for starts in product(range(4), repeat=3):
            for holds in product((1, 2), repeat=3):
                for links in [(None, None, None), ("x", None, "x"),
                              ("x", "x", "x"), (None, "x", "x")]:
                    self._compare([Read(s, h, (0, 3), k)
                                   for s, h, k in zip(starts, holds, links)], 4)

    def test_mixed_locks_and_interleaved_links(self):
        rng = random.Random(32)
        for _ in range(320):
            cut = rng.randrange(6, 15)
            starts = sorted(rng.sample(range(cut), rng.randrange(2, 6)))
            beats = []
            for s in starts:
                window = (max(s - 2, 0), min(s + 2, cut - 1)) if rng.randrange(4) else None
                beats.append(Read(s, rng.randrange(1, 4), window, rng.choice([None, "x", "y"])))
            self._compare(beats, cut)
