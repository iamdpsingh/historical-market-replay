"""Immutable event tapes and deterministic logical-time checkpoint replay."""

import os
from datetime import datetime
from decimal import Decimal

from .common import digest, integer, num, obj, precision, rows, stamp, text
from .store import Store

INITIAL = {
    "tape": None,
    "digest": None,
    "cursor": 0,
    "speed": None,
    "last_time": None,
    "logical_delay_seconds": "0",
}


def transition(state, c):
    if c["action"] == "load":
        tape = c["events"]
        seen = set()
        previous = None
        for event in rows(tape, maximum=10000):
            obj(event, ["id", "timestamp", "source", "sequence", "payload"])
            identity = text(event["id"])
            time = stamp(event["timestamp"])
            source = text(event["source"])
            sequence = integer(event["sequence"], 1, 10**9)
            obj(event["payload"], [], event["payload"])
            key = (time, source, sequence, identity)
            if identity in seen or previous is not None and key < previous:
                raise ValueError("Unique tape IDs in explicit time/source/sequence order required")
            seen.add(identity)
            previous = key
        source_sequences = {}
        for event in tape:
            expected = source_sequences.get(event["source"], 0) + 1
            if event["sequence"] != expected:
                raise ValueError("Missing/duplicated source sequence in tape")
            source_sequences[event["source"]] = expected
        speed = num(c["speed"], minimum=0, maximum=10000)
        if speed <= 0:
            raise ValueError("Positive logical replay speed required")
        hashed = digest(tape)
        if state["tape"] is not None and (
            hashed != state["digest"] or str(speed) != state["speed"]
        ):
            raise ValueError("Replay tape/speed immutable; use a new state root")
        state.update(tape=tape, digest=hashed, speed=str(speed))
        return {"tape_sha256": hashed, "events": len(tape)}
    if c["action"] != "next" or state["tape"] is None:
        raise ValueError("Load replay first")
    count = integer(c["count"], 1, 1000)
    stop = stamp(c["until"]) if c.get("until") is not None else None
    start = state["cursor"]
    batch = []
    delay = Decimal(state["logical_delay_seconds"])
    while state["cursor"] < len(state["tape"]) and len(batch) < count:
        event = state["tape"][state["cursor"]]
        time = stamp(event["timestamp"])
        if stop is not None and time > stop:
            break
        if state["last_time"] is not None:
            seconds = num(
                str(
                    (
                        datetime.fromisoformat(time.replace("Z", "+00:00"))
                        - datetime.fromisoformat(state["last_time"].replace("Z", "+00:00"))
                    ).total_seconds()
                )
            )
            delay += seconds / num(state["speed"])
        state["last_time"] = time
        batch.append(event)
        state["cursor"] += 1
    state["logical_delay_seconds"] = str(delay)
    return {
        "events": batch,
        "from_cursor": start,
        "next_cursor": state["cursor"],
        "finished": state["cursor"] == len(state["tape"]),
        "logical_delay_seconds": str(delay),
        "tape_sha256": state["digest"],
    }


@precision
def analyze(request):
    obj(request, ["action"], ["id", "expected_revision", "events", "speed", "count", "until"])
    store = Store(os.environ.get("REPLAY_ROOT", ".local/replay"), 61, INITIAL)
    if request["action"] == "snapshot":
        return store.snapshot()
    return store.apply(request, transition)
