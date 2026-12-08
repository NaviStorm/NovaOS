#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Observe the unmodified 08B admission tests. Record actual matching diagnostics and exit codes."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile

from review import AREA, BEFORE, check, decode, git


def observe(args):
    script = args.repo / AREA / "test_assembly.py"
    check(script.read_bytes() == git(args.repo, "show", BEFORE+":"+AREA+"test_assembly.py"), "08B test drift")
    spec = importlib.util.spec_from_file_location("admission08b", script)
    suite = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(suite)
    expected = decode(git(args.repo, "show", BEFORE+":"+AREA+"evidence/gates.json"))
    seen = {}

    def record(label, result):
        check(label not in seen, "duplicate case " + label)
        seen[label] = result

    with tempfile.TemporaryDirectory(dir=args.scratch) as work:
        def clean(line):
            for prefix, token in ((work, "$TEMP"), (str(args.repo), "$OS"), (str(Path.home()), "$HOME")):
                line = line.replace(prefix, token)
            # Publish just the matched diagnostic, never raw logs or full command environments.
            return re.sub(r"\$TEMP/[^ '\"]+", "$TEMP/path", line.strip())[:320]

        def events(frame, event, arg):
            name = frame.f_code.co_name
            local = frame.f_locals
            if name == "invoke" and event == "return" and "calls" in local:
                p = local["p"]
                reasons = local["reason"] or []
                matches = [(s, line) for s in reasons for line in p.stdout.splitlines() if s in line]
                check(not reasons or matches, "missing diagnostic")
                record(local["label"], dict(exit=p.returncode, calls=len(local["calls"]),
                                             matched=matches[0][0] if matches else None,
                                             diagnostic=clean(matches[0][1]) if matches else None))
            if name == "exercise" and event == "exception" and isinstance(arg[1], ValueError):
                if "overlap" in str(arg[1]) and "other" in local:
                    record("ownership " + local["other"], dict(exception="ValueError", diagnostic=clean(str(arg[1]))))
            return events

        def trace(frame, event, arg):
            if frame.f_code.co_filename == str(script) and frame.f_code.co_name in ("invoke", "exercise"):
                frame.f_trace_lines = False
                return events
            return None

        previous = sys.gettrace()
        try:
            sys.settrace(trace)
            results = suite.exercise(args, Path(work))
        finally:
            sys.settrace(previous)
    check(results == expected and len(seen) == len(results) == 85, "08B verdict drift")
    for row in results:
        obs = seen[row["case"]]
        if row["expected"] == "reject":
            check(obs["exit"] != 0 and not obs["calls"] and obs["matched"] in row["reason"], row["case"])
        elif row["expected"] == "sentinel":
            check(obs["calls"] and obs["exit"] != 0, row["case"])
        elif row["expected"] == "accept":
            check(obs["exit"] == 0 and not obs["calls"], row["case"])
        else:
            check(obs["exception"] == "ValueError", row["case"])
        row["observed"] = obs
    return dict(revision=git(args.repo, "rev-parse", "HEAD").decode().strip(), results=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("repo", "utils", "fs", "sdk", "kernel", "drivers", "shell", "net", "auth", "scratch"):
        cli.add_argument("--"+key, required=True, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(observe(cli.parse_args()), indent=2, sort_keys=True))
