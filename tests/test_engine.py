import copy
from decimal import Decimal

import pytest

from platform_replay.engine import analyze


def test_logical_clock_restart_and_idempotent_checkpoint(example):
    loaded = analyze(example)
    assert len(loaded["result"]["tape_sha256"]) == 64
    first = {"id": "first", "action": "next", "count": 1}
    assert len(analyze(first)["result"]["events"]) == 1
    r = analyze({"id": "second", "action": "next", "count": 2, "until": "2026-01-01T00:00:02Z"})[
        "result"
    ]
    assert len(r["events"]) == 1 and Decimal(r["logical_delay_seconds"]) == Decimal(".5")
    assert analyze(first)["duplicate"]
    r = analyze({"id": "last", "action": "next", "count": 10})["result"]
    assert r["finished"] and r["next_cursor"] == 3 and Decimal(r["logical_delay_seconds"]) == 1
    assert not analyze({"id": "end", "action": "next", "count": 10})["result"]["events"]
    assert analyze({"action": "snapshot"})["state"]["cursor"] == 3
    changed = copy.deepcopy(example)
    changed["id"] = "other_load"
    changed["events"][0]["payload"]["price"] = 999
    with pytest.raises(ValueError):
        analyze(changed)


@pytest.mark.parametrize("mutation", ["order", "duplicate", "gap", "speed"])
def test_bad_tape(example, mutation):
    if mutation == "order":
        example["events"].reverse()
    elif mutation == "duplicate":
        example["events"].append(example["events"][-1])
    elif mutation == "gap":
        example["events"][1]["sequence"] = 4
    else:
        example["speed"] = "0"
    with pytest.raises(ValueError):
        analyze(example)


def test_load_required():
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as root:
        from unittest.mock import patch

        with patch.dict(os.environ, {"REPLAY_ROOT": root}):
            with pytest.raises(ValueError):
                analyze({"id": "next", "action": "next", "count": 1})
