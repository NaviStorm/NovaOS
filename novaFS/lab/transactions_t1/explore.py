"""Finite, deterministic breadth-first exploration. No dependency on NovaFS."""
from collections import Counter, deque
from dataclasses import dataclass
import random


class Violation(Exception):
    def __init__(self, rule, detail=""):
        super().__init__(rule, detail)
        self.rule = rule
        self.detail = detail


def require(condition, rule, detail=""):
    if not condition:
        raise Violation(rule, detail)


def reconstruct(parents, state):
    trace = []
    while parents[state] is not None:
        state, event = parents[state]
        trace.append(event)
    return list(reversed(trace))


@dataclass
class Search:
    states: int
    edges: int
    terminals: dict
    actions: dict
    longest: int
    witness: dict = None
    wait_steps: tuple = ()
    retries: tuple = ()


def exhaustive(machine, oracle):
    """Every edge, including a merge into a visited state, passes the oracle."""
    root = machine.initial()
    parents = {root: None}
    queue = deque([root])
    successors = {}
    terminals, actions = Counter(), Counter()
    edges = 0
    oracle.initial(root)
    while queue:
        old = queue.popleft()
        moves = sorted(machine.moves(old), key=lambda pair: pair[0])
        labels = [event for event, _ in moves]
        if len(labels) != len(set(labels)):
            raise ValueError("ambiguous replay event")
        successors[old] = []
        try:
            if not moves:
                terminals[oracle.terminal(old)] += 1
            for event, new in moves:
                edges += 1
                actions[event.split(":")[0]] += 1
                oracle.edge(old, event, new)
                successors[old].append(new)
                if new not in parents:
                    parents[new] = old, event
                    queue.append(new)
        except Violation as failure:
            trace = reconstruct(parents, old)
            if moves:
                trace.append(event)
            return Search(len(parents), edges, dict(terminals), dict(actions), 0,
                          dict(rule=failure.rule, detail=failure.detail, trace=trace))
    # Kahn's algorithm counts even parallel edges and computes the longest path.
    # A reachable cycle would refute termination under arbitrary non-stuttering steps.
    incoming = Counter(s for targets in successors.values() for s in targets)
    ready = deque(s for s in parents if incoming[s] == 0)
    # Longest continuously queued residence, by actor, across all DAG paths.
    # Counts actions including grant/cancellation; these are logical steps.
    def waiting(s):
        if hasattr(s, "queue"):
            return set(s.queue)
        if hasattr(s, "tickets"):
            return {i for i, t in enumerate(s.tickets) if t.phase == "Queued"}
        return set()
    actor_count = max((len(getattr(root, name, ())) for name in ("actors", "slots", "tickets")), default=0)
    ages = {root: {}}
    worst = [0] * actor_count
    retries = [0] * actor_count
    distance = {root: 0}
    visited = 0
    while ready:
        old = ready.popleft()
        visited += 1
        prior = ages.pop(old, {})
        queued = waiting(old)
        for i, t in enumerate(getattr(old, "tickets", ())):
            retries[i] = max(retries[i], t.retries)
        for new in successors[old]:
            next_ages = ages.setdefault(new, {})
            current = waiting(new)
            for i in queued:
                elapsed = prior.get(i, 0) + 1
                worst[i] = max(worst[i], elapsed)
                if i in current:
                    next_ages[i] = max(next_ages.get(i, 0), elapsed)
            distance[new] = max(distance.get(new, 0), distance[old] + 1)
            incoming[new] -= 1
            if incoming[new] == 0:
                ready.append(new)
    if visited != len(parents):
        # Positive models are DAGs. In a faulty finite model, find a shortest
        # root-prefix plus nonempty loop. Only residual vertices can be on a loop.
        residue = {s for s in parents if incoming[s] > 0}
        best = None
        for start in parents:
            if start not in residue:
                continue
            prefix = reconstruct(parents, start)
            if best is not None and len(prefix) + 1 >= len(best["trace"]):
                continue
            pending, local = deque([start]), {start: None}
            loop = None
            while pending and loop is None:
                here = pending.popleft()
                for label, target in sorted(machine.moves(here), key=lambda p: p[0]):
                    if target == start:
                        loop = reconstruct(local, here) + [label]
                        break
                    if target in residue and target not in local:
                        local[target] = here, label
                        pending.append(target)
            if loop is not None and (best is None or len(prefix + loop) < len(best["trace"])):
                best = dict(rule="progress-cycle", detail="reachable nonempty loop",
                            trace=prefix + loop, loop_start=len(prefix))
        require(best is not None, "cycle-without-witness")
        return Search(len(parents), edges, dict(terminals), dict(actions), 0, best)
    return Search(len(parents), edges, dict(sorted(terminals.items())),
                  dict(sorted(actions.items())), max(distance.values()),
                  wait_steps=tuple(worst), retries=tuple(retries))


def replay(machine, oracle, trace):
    state = machine.initial()
    oracle.initial(state)
    for event in trace:
        choices = dict(machine.moves(state))
        if event not in choices:
            raise ValueError("disabled event: " + event)
        new = choices[event]
        oracle.edge(state, event, new)
        state = new
    if not list(machine.moves(state)):
        oracle.terminal(state)
    return state


def scheduled(machine, oracle, seed, limit):
    rng = random.Random(seed)
    state = machine.initial()
    oracle.initial(state)
    trace = []
    for _ in range(limit + 1):
        moves = sorted(machine.moves(state), key=lambda pair: pair[0])
        if not moves:
            return trace, oracle.terminal(state)
        event, new = moves[rng.randrange(len(moves))]
        oracle.edge(state, event, new)
        state = new
        trace.append(event)
    raise Violation("schedule-exceeded-exhaustive-bound", str(seed))
