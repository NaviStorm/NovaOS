"""Cross-check each concrete fixed-order workload against its lock-graph quotient."""
from collections import Counter
from itertools import combinations, product
from admission import Leases
from lease_oracle import LeaseOracle, incompatible
from explore import exhaustive, require


def direct(scopes):
    """Independent flat stage projection as in the historical 512-case experiment."""
    n = len(scopes)
    forbidden = [set(j for j in range(n) if j != i and any(
        (a == 2 and b > 0) or (b == 2 and a > 0) for a, b in zip(scopes[i], scopes[j])))
        for i in range(n)]
    root = (0,) * n
    seen, todo = {root}, [root]
    edges, terminals = 0, 0
    while todo:
        state = todo.pop()
        count = 0
        for i, stage in enumerate(state):
            if stage == 2:
                continue
            if stage == 0 and any(state[j] == 1 or (j < i and state[j] == 0) for j in forbidden[i]):
                continue
            nxt = state[:i] + (stage + 1,) + state[i + 1:]
            require(all(not (nxt[j] == nxt[i] == 1) for j in forbidden[i]), "flat-double-grant")
            count += 1
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
        if not count:
            require(state == (2,) * n, "flat-stranded")
            terminals += 1
        edges += count
    return len(seen), edges, terminals


def grow(n):
    scopes = tuple(s for s in product(range(3), repeat=2) if any(s))
    representatives, counts = {}, Counter()
    total_states = total_edges = concrete = 0
    for request in product(scopes, repeat=n):
        # Actor order matters. The projection only collapses equal symmetric
        # compatibility matrices, never different arrival orders within a matrix.
        key = tuple(incompatible(request[i], request[j]) for i, j in combinations(range(n), 2))
        if key not in representatives:
            result = exhaustive(Leases(request), LeaseOracle(request, n))
            require(result.witness is None, "quotient-failed", str(result.witness))
            representatives[key] = result
        reference = direct(request)
        actual = representatives[key]
        require(reference == (actual.states, actual.edges, sum(actual.terminals.values())),
                "flat-quotient-disagreement", str(request))
        counts[key] += 1
        concrete += 1
        total_states += reference[0]
        total_edges += reference[1]
    require(concrete == 8 ** n, "growth-denominator")
    if n == 3:
        require((concrete, total_states) == (512, 5508), "historical-baseline")
    return dict(actors=n, resources=2, configurations=concrete, states=total_states,
                edges=total_edges, conflict_matrices=len(counts),
                full_model_states=sum(s.states for s in representatives.values()),
                full_model_edges=sum(s.edges for s in representatives.values()),
                max_single_graph_states=max(s.states for s in representatives.values()),
                max_single_graph_steps=max(s.longest for s in representatives.values()),
                terminal_states=concrete)
