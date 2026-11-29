"""Run or replay NovaFS T1 on the host. Python >= 3.9, standard library only."""
import argparse
import ctypes
import gc
import hashlib
import json
import platform
import resource
import sys
import time
import tracemalloc
from dataclasses import asdict
from pathlib import Path

from cases import CASES, MUTANTS
from certificates import certificates
from explore import Violation, exhaustive, replay, require, scheduled
from growth import grow
from namespace_matrix import matrix
from serial_oracle import HistoryOracle, abstract_claims


SEEDS = (0, 1, 2, 17, 42, 127, 255, 512, 4096, 5796, 20261129, 4294967295)


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def description(state):
    """Small readable observation of the last (possibly failing) transition."""
    if hasattr(state, "actors"):
        return dict(head=state.generation, rows=state.image, actors=[
            dict(phase=a.phase, before=a.before, reads=a.results, authority_live=a.live)
            for a in state.actors])
    if hasattr(state, "slots"):
        return asdict(state)
    if hasattr(state, "__dataclass_fields__"):
        return asdict(state)
    return list(state)


def validate_witness(name, variant, witness):
    m, oracle = CASES[name](variant)
    trace = witness["trace"]
    expected = next(rule for case, mut, rule in MUTANTS if (case, mut) == (name, variant))
    require(witness["rule"] == expected, "unexpected-mutant-rule", name)
    # Check every proper prefix with the independent edge/terminal oracle.
    for stop in range(len(trace)):
        replay(m, oracle, trace[:stop])
    if "loop_start" in witness:
        end = replay(m, oracle, trace)
        beginning = replay(m, oracle, trace[:witness["loop_start"]])
        require(witness["loop_start"] < len(trace) and beginning == end, "invalid-lasso")
    else:
        try:
            replay(m, oracle, trace)
        except Violation as failure:
            require((failure.rule, failure.detail) == (expected, witness["detail"]), "non-reproducible-violation")
        else:
            raise ValueError("witness did not fail: " + name)
    end = m.initial()
    for event in trace:
        end = dict(m.moves(end))[event]
    return description(end)


def run_case(name):
    m, oracle = CASES[name]()
    result = exhaustive(m, oracle)
    require(result.witness is None, "reference-model-failed", str(result.witness))
    require(result.states and result.terminals and result.edges, "vacuous-search", name)
    schedules = []
    for seed in SEEDS:
        events, terminal = scheduled(m, oracle, seed, result.longest)
        last = replay(m, oracle, events)
        require(terminal == oracle.terminal(last), "random-replay", name)
        schedules.append(dict(seed=seed, trace=events, terminal=terminal))
    return result, schedules


def measured(fn):
    gc.collect()
    HistoryOracle.serializable.cache_clear()
    abstract_claims.cache_clear()
    tracemalloc.start()
    try:
        start = time.perf_counter_ns()
        value = fn()
        elapsed = time.perf_counter_ns() - start
        _, peak = tracemalloc.get_traced_memory()
        return value, dict(elapsed_ns_instrumented=elapsed, python_peak_bytes=peak)
    finally:
        tracemalloc.stop()


def rosetta():
    if sys.platform != "darwin":
        return None
    v = ctypes.c_int()
    n = ctypes.c_size_t(ctypes.sizeof(v))
    ret = ctypes.CDLL(None).sysctlbyname(b"sysctl.proc_translated", ctypes.byref(v), ctypes.byref(n), None, 0)
    return v.value if ret == 0 else None


def produce(dest):
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError("output directory must be empty or new")
    dest.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter_ns()
    metrics = dict(architecture=platform.machine(), system=platform.system(),
                   sysctl_proc_translated=rosetta(), python=platform.python_version(), growth={}, scenarios={})
    growth = []
    for n in range(1, 5):
        row, metric = measured(lambda: grow(n))
        growth.append(row)
        metrics["growth"][str(n)] = metric
    cases, schedules = {}, {}
    for name in sorted(CASES):
        (result, paths), metric = measured(lambda: run_case(name))
        cases[name] = {k: v for k, v in asdict(result).items() if k != "witness"}
        metrics["scenarios"][name] = metric
        schedules[name] = dict(count=len(paths), sha256=sha(encoded(paths)), first=paths[0])

    controls = []
    for name, variant, rule in MUTANTS:
        m, oracle = CASES[name](variant)
        result = exhaustive(m, oracle)
        require(result.witness is not None, "mutant-survived", name + "/" + variant)
        end = validate_witness(name, variant, result.witness)
        controls.append(dict(case=name, mutant=variant, expected=rule, **result.witness,
                             last_state=end))
    certified = certificates()
    namespaces = matrix()
    summary = dict(scenarios=len(cases), states=sum(v["states"] for v in cases.values()),
                   edges=sum(v["edges"] for v in cases.values()),
                   terminal_states=sum(sum(v["terminals"].values()) for v in cases.values()),
                   seeds=list(SEEDS), seeded_traces=len(SEEDS)*len(cases),
                   controlled_failures=len(controls), certificates=len(certified),
                   namespace_pair_checks=sum(v["pairs"] for v in namespaces.values()))
    code = Path(__file__).resolve().parent
    hashes = {p.name: sha(p.read_bytes()) for p in sorted(code.glob("*.py"))}
    results = dict(schema="novafs.t1/1", base="12385ec5d730ac3edb6fe2096d95f8b12d693df9",
                   sources_sha256=hashes, summary=summary, growth=growth, namespace_matrix=namespaces, cases=cases)
    for name, data in (("results", results), ("counterexamples", controls), ("schedules", schedules),
                       ("certificates", certified)):
        (dest / (name + ".json")).write_bytes(encoded(data))
    metrics["total_wall_ns"] = time.perf_counter_ns() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        metrics["process_peak_rss_bytes"] = rss
    elif sys.platform.startswith("linux"):
        metrics["process_peak_rss_bytes"] = rss * 1024
    (dest / "metrics.json").write_bytes(encoded(metrics))
    print(json.dumps(summary, sort_keys=True))


def main():
    asked = argparse.ArgumentParser(description=__doc__)
    commands = asked.add_subparsers(dest="action", required=True)
    run = commands.add_parser("qualify")
    run.add_argument("--out", required=True, type=Path)
    check = commands.add_parser("replay")
    check.add_argument("witnesses", type=Path)
    play = commands.add_parser("schedule")
    play.add_argument("case", choices=sorted(CASES))
    play.add_argument("--seed", type=int, required=True)
    args = asked.parse_args()
    if args.action == "qualify":
        produce(args.out)
    elif args.action == "replay":
        rows = json.loads(args.witnesses.read_bytes())
        require([(r["case"], r["mutant"], r["expected"]) for r in rows] == list(MUTANTS),
                "incomplete-mutant-corpus")
        for row in rows:
            end = validate_witness(row["case"], row["mutant"], row)
            require(encoded(end) == encoded(row["last_state"]), "different-final-observation")
        print("OK", len(rows))
    else:
        m, oracle = CASES[args.case]()
        result = exhaustive(m, oracle)
        require(result.witness is None, "unsafe-model")
        events, terminal = scheduled(m, oracle, args.seed, result.longest)
        print(json.dumps(dict(case=args.case, seed=args.seed, trace=events, terminal=terminal)))


if __name__ == "__main__":
    main()
