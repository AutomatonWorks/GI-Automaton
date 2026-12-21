import time

from MyriadFakes import FakeKeys, WaitFor

from gi_automaton.myriad_melodies.detection.Detector import NoteKind
from gi_automaton.myriad_melodies.Hitter import NoteHitter

RELEASE_TOLERANCE_S = 0.004


class _Rig:
    def __init__(self, holdTimeoutS: float = 5.0) -> None:
        self.keys = FakeKeys()
        self.errors: list[BaseException] = []
        self.logs: list[tuple[str, str]] = []
        self.hitter = NoteHitter(self.keys, 6, tapS=0.005, holdTimeoutS=holdTimeoutS,
                                 log=lambda level, text: self.logs.append((level, text)),
                                 onError=self.errors.append)
        self.hitter.Start()
        self.hitter.SetEnabled(True)

    def Stop(self) -> None:
        self.hitter.Stop()
        assert self.errors == []

    def Released(self, lane: int) -> float:
        assert WaitFor(lambda: any(each == lane for each, _ in self.keys.upTimes))
        return next(at for each, at in self.keys.upTimes if each == lane)

    def Reasons(self) -> list[str]:
        return [text for _, text in self.logs if "released after" in text]


def test_HitsWaitForTheirDueTimeAndRunInOrder():
    rig = _Rig()
    now = time.perf_counter()
    rig.hitter.Schedule(2, NoteKind.TAP, now + 0.08)
    rig.hitter.Schedule(2, NoteKind.TAP, now + 0.16)
    time.sleep(0.04)
    assert rig.keys.events == []
    assert WaitFor(lambda: rig.keys.events.count(("up", 2)) == 2)
    assert rig.hitter.Counts() == (2, 0)
    rig.Stop()


def test_DisabledHitterIgnoresSchedules():
    rig = _Rig()
    rig.hitter.SetEnabled(False)
    rig.hitter.Schedule(1, NoteKind.TAP, time.perf_counter())
    rig.hitter.ScheduleRelease(0, time.perf_counter())
    time.sleep(0.1)
    assert rig.keys.events == []
    rig.Stop()


def test_AReleasePlannedWhileHoldingLetsGoOnTime():
    rig = _Rig()
    now = time.perf_counter()
    rig.hitter.Schedule(3, NoteKind.HOLD, now, holdId=1)
    assert WaitFor(lambda: rig.keys.Held() == {3})
    releaseAt = now + 0.15
    rig.hitter.ScheduleRelease(1, releaseAt)
    assert abs(rig.Released(3) - releaseAt) <= RELEASE_TOLERANCE_S
    assert WaitFor(lambda: rig.Reasons() != [])
    assert rig.Reasons()[0].startswith("hold lane 4 released after ") and rig.Reasons()[0].endswith("(planned)")
    rig.Stop()


def test_AReleasePlannedBeforeThePressIsKept():
    rig = _Rig()
    now = time.perf_counter()
    releaseAt = now + 0.12
    rig.hitter.ScheduleRelease(5, releaseAt)
    rig.hitter.Schedule(0, NoteKind.HOLD, now + 0.05, holdId=5)
    assert abs(rig.Released(0) - releaseAt) <= RELEASE_TOLERANCE_S
    rig.Stop()


def test_AReleaseSoonerThanATapStillHoldsForATap():
    rig = _Rig()
    now = time.perf_counter()
    rig.hitter.ScheduleRelease(2, now)
    rig.hitter.Schedule(1, NoteKind.HOLD, now, holdId=2)
    released = rig.Released(1)
    [(_, pressed)] = rig.keys.downTimes
    assert released - pressed >= 0.005
    assert any("kept down for a tap" in text for _, text in rig.logs)
    rig.Stop()


def test_AHoldWithNoReleaseGivesUpAtTheTimeoutAndWarns():
    rig = _Rig(holdTimeoutS=0.1)
    now = time.perf_counter()
    rig.hitter.Schedule(4, NoteKind.HOLD, now, holdId=9)
    assert 0.09 <= rig.Released(4) - now <= 0.15
    assert WaitFor(lambda: any(level == "WARNING" for level, _ in rig.logs))
    assert ("WARNING", "hold on lane 5 hit the 100 ms timeout") in rig.logs
    assert rig.Reasons()[0].endswith("(timeout)")
    rig.Stop()


def test_DisablingLetsGoOfEveryHeldKeyAtOnce():
    rig = _Rig()
    now = time.perf_counter()
    rig.hitter.Schedule(0, NoteKind.HOLD, now, holdId=1)
    rig.hitter.Schedule(5, NoteKind.HOLD, now, holdId=2)
    rig.hitter.ScheduleRelease(1, now + 3.0)
    assert WaitFor(lambda: rig.keys.Held() == {0, 5})
    rig.hitter.SetEnabled(False)
    assert rig.keys.Held() == set()
    assert WaitFor(lambda: len(rig.Reasons()) == 2)
    assert all(text.endswith("(cancelled)") for text in rig.Reasons())
    rig.Stop()


def test_LosingFocusEndsAHold():
    rig = _Rig()
    rig.hitter.Schedule(2, NoteKind.HOLD, time.perf_counter(), holdId=4)
    assert WaitFor(lambda: rig.keys.Held() == {2})
    rig.keys.focused = False
    assert WaitFor(lambda: rig.Reasons() != [])
    assert rig.Reasons()[0].endswith("(focus lost)")
    assert rig.keys.Held() == set()
    rig.Stop()
