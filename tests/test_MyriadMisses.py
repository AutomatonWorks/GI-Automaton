import itertools
import random

from gi_automaton.myriad_melodies.Misses import MAX_NOTES_BETWEEN, MIN_NOTES_BETWEEN, MissPlan


def _Missed(plan: MissPlan, notes: int) -> list[int]:
    return [index for index in range(notes) if plan.Take()]


def test_ZeroMissesPlaysEveryNote():
    assert _Missed(MissPlan(0, 0), 500) == []


def test_MissesAreCappedAndSpreadOut():
    missed = _Missed(MissPlan(3, 0, random.Random(7)), 1000)
    assert len(missed) == 3
    playedBetween = [missed[0]] + [(later - earlier) - 1 for earlier, later in itertools.pairwise(missed)]
    assert all(MIN_NOTES_BETWEEN <= played <= MAX_NOTES_BETWEEN for played in playedBetween)


def test_ANewSongGetsItsOwnMisses():
    plan = MissPlan(2, 0, random.Random(3))
    assert len(_Missed(plan, 300)) == 2
    plan.Reset()
    assert len(_Missed(plan, 300)) == 2


def test_TheExtraAddsUpToThatManyMoreMissesPerSong():
    plan = MissPlan(5, 5, random.Random(11))
    counts = set()
    for _ in range(200):
        plan.Reset()
        counts.add(len(_Missed(plan, 1000)))
    assert counts == set(range(5, 11))
