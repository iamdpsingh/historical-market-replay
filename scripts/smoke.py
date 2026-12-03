import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="replay-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "historical-market-replay"),
                    "run",
                    "--file",
                    str(path),
                ],
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI, synthetic temporary input, no shell
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout)["result"] if expected == 0 else result.stderr

        result = call(request)
        assert result["result"]["events"] == 3
        first = {"id": "first", "action": "next", "count": 1}
        call(first)
        assert call(first)["duplicate"]
        last = call({"id": "next", "action": "next", "count": 10})["result"]
        assert last["finished"] and float(last["logical_delay_seconds"]) == 1
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 61 actual CLI, independent expected values, deterministic restart/retry or stateless reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
