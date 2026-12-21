from pathlib import Path

from automaton_commons.tools.StopPointAudit import Findings

SRC = Path(__file__).resolve().parents[1] / "gi_automaton"
NOT_THE_MACRO = {
    "fishing/aim/AimCast.py:_Steer": "aim thread, own stop",
    "myriad_melodies/Hitter.py:_RunLane": "lane thread, own stop",
    "myriad_melodies/Hitter.py:_NextHit": "lane thread, own stop",
    "myriad_melodies/Hitter.py:_WaitRelease": "lane thread, own stop",
    "myriad_melodies/Hitter.py:_PauseWhileCurrent": "lane thread, own stop",
}


def test_EveryPollingLoopReachesAStopPoint():
    assert Findings(SRC, NOT_THE_MACRO) == []
