# -*- coding: utf-8 -*-
"""Run bot.py and helper.py together on one Railway service."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time


def main() -> int:
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("DATA_DIR", "/data")

    procs = []
    for script in ("bot.py", "helper.py"):
        if not os.path.isfile(script):
            print(f"[start] missing {script}", flush=True)
            return 1
        p = subprocess.Popen(
            [sys.executable, script],
            env=env,
            stdout=sys.stdout,
            stderr=sys.stderr,
        )
        procs.append((script, p))
        print(f"[start] launched {script} pid={p.pid}", flush=True)

    def _stop(signum, frame):
        print(f"[start] signal {signum}, stopping children...", flush=True)
        for name, p in procs:
            if p.poll() is None:
                p.terminate()
        deadline = time.time() + 12
        for name, p in procs:
            remaining = max(0.1, deadline - time.time())
            try:
                p.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                p.kill()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    # If either process dies, stop the other and exit non-zero so Railway restarts
    while True:
        for name, p in procs:
            code = p.poll()
            if code is not None:
                print(f"[start] {name} exited with code {code}", flush=True)
                for other_name, other in procs:
                    if other is not p and other.poll() is None:
                        other.terminate()
                        try:
                            other.wait(timeout=8)
                        except subprocess.TimeoutExpired:
                            other.kill()
                return code if code else 1
        time.sleep(1)


if __name__ == "__main__":
    raise SystemExit(main())
