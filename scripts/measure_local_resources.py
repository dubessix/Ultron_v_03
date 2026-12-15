"""Opt-in local process sampling; no network, logs, command lines or file writes.

Example: .venv/bin/python scripts/measure_local_resources.py --pid 1234 --pid 5678
Use real backend/frontend/browser PIDs. RSS is per process and shared pages may
be counted more than once. This is not a whole-machine or energy benchmark.
"""
from __future__ import annotations

import argparse
import json
import time

import psutil


def main() -> None:
    parser = argparse.ArgumentParser(description="Sample selected local processes without uploading data.")
    parser.add_argument("--pid", action="append", type=int, required=True, help="Process ID; repeat as needed")
    parser.add_argument("--seconds", type=int, default=10, help="Sampling duration, from 1 to 60 seconds")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 60 or len(args.pid) > 20 or any(pid <= 0 for pid in args.pid):
        parser.error("Use 1–20 positive PIDs and a duration between 1 and 60 seconds.")
    processes = {}
    for pid in sorted(set(args.pid)):
        try:
            process = psutil.Process(pid)
            process.cpu_percent(interval=None)  # prime the rolling CPU measurement
            processes[pid] = process
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            print(json.dumps({"pid": pid, "status": "unavailable"}))
    deadline = time.monotonic() + args.seconds
    while processes and time.monotonic() < deadline:
        time.sleep(min(1.0, max(0.0, deadline - time.monotonic())))
        for pid, process in list(processes.items()):
            try:
                with process.oneshot():
                    result = {"pid": pid, "status": "sampled", "rss_bytes": process.memory_info().rss,
                              "cpu_percent_one_core": process.cpu_percent(interval=None)}
                print(json.dumps(result), flush=True)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                print(json.dumps({"pid": pid, "status": "unavailable"}), flush=True)
                del processes[pid]


if __name__ == "__main__":
    main()
