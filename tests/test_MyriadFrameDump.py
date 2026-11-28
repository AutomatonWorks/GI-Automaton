import json
import time

import numpy as np
from MyriadFakes import GEOMETRY, FakeCapture, FakeKeys, FakeNote, MakeOptions, WaitFor

from gi_automaton.myriad_melodies.Bot import RhythmBot


def _RunOneTap(dumpDir) -> FakeKeys:
    keys = FakeKeys()
    capture = FakeCapture()
    errors: list[BaseException] = []
    bot = RhythmBot(MakeOptions(frameDumpDir=str(dumpDir)), GEOMETRY, keys, capture,
                    lambda level, text: None, errors.append)
    bot.Start()
    try:
        capture.notes = [FakeNote(2, time.perf_counter() + 0.75, 1000.0)]
        bot.SetGate(True)
        assert WaitFor(lambda: ("up", 2) in keys.events, timeout=3.0)
        bot.SetGate(False)
    finally:
        bot.Stop()
    assert errors == []
    return keys


def test_ClosingTheGateWritesWhatTheBotSawAndDid(tmp_path):
    _RunOneTap(tmp_path)
    dumps = list(tmp_path.glob("myriad_dump_*.npz"))
    assert len(dumps) == 1
    with np.load(dumps[0]) as dump:
        frames = dump["frames"]
        times = dump["times"]
        events = [json.loads(text) for text in dump["events"]]
    assert frames.shape[0] == times.shape[0] >= 20
    assert np.all(np.diff(times) > 0)
    assert frames.shape[1] == (round(GEOMETRY.bandBottomY) - round(GEOMETRY.bandTopY)) + 1
    kinds = [event["event"] for event in events]
    plan = next(event for event in events if event["event"] == "plan")
    assert (plan["lane"], plan["kind"], plan["edge"]) == (2, "tap", "leading")
    assert kinds.index("plan") < kinds.index("down") < kinds.index("up")


def test_NoDumpWithoutTheOption(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    keys = FakeKeys()
    capture = FakeCapture()
    bot = RhythmBot(MakeOptions(), GEOMETRY, keys, capture, lambda level, text: None, lambda exc: None)
    bot.Start()
    bot.SetGate(True)
    time.sleep(0.2)
    bot.SetGate(False)
    bot.Stop()
    assert list(tmp_path.rglob("*.npz")) == []
