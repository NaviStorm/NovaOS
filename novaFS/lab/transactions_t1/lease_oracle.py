"""Independent admission oracle: compare per-object owners and a wait-for graph."""
from explore import require


def incompatible(a, b):
    writers = {i for i, value in enumerate(a) if value == 2}
    readers = {i for i, value in enumerate(b) if value != 0}
    return bool(writers & readers or
                any(value != 0 and b[i] == 2 for i, value in enumerate(a)))


def cycle(edges):
    visiting, done = [], set()
    def visit(node):
        if node in visiting:
            return visiting[visiting.index(node):] + [node]
        if node not in done:
            visiting.append(node)
            for child in sorted(edges.get(node, ())):
                found = visit(child)
                if found:
                    return found
            visiting.pop()
            done.add(node)
        return []
    for node in sorted(edges):
        found = visit(node)
        if found:
            return found
    return []


class LeaseOracle:
    def __init__(self, requests, credits, conversion=None, graph_only=False):
        self.requests = requests
        self.credits = credits
        self.conversion = dict(conversion or ())
        self.graph_only = graph_only

    def footprint(self, i, state):
        if i in self.conversion and state.slots[i].retry:
            return self.conversion[i]
        return self.requests[i]

    def initial(self, s):
        self.inspect(s)

    def inspect(self, s):
        waiting = {i for i, a in enumerate(s.slots) if a.stage == "Queue"}
        require(len(s.queue) == len(waiting) and set(s.queue) == waiting, "queue-ownership")
        owners = {i for i, a in enumerate(s.slots) if a.credit}
        require(len(owners) <= self.credits, "completion-budget")
        edges = {}
        for i, a in enumerate(s.slots):
            node = "T" + str(i)
            if a.stage == "Queue":
                holders = {j for j, b in enumerate(s.slots) if j != i
                           and incompatible(self.footprint(i, s), b.held)}
                if len(owners) == self.credits:
                    holders.update(owners)
                edges[node] = {"T" + str(j) for j in holders}
                # Partial-grant counterexample isolates actual resource dependencies.
                if not self.graph_only:
                    for j in s.queue[:s.queue.index(i)]:
                        if (incompatible(self.footprint(i, s), self.footprint(j, s)) or
                                (self.credits < len(s.slots) and len(owners) + 1 == self.credits)):
                            edges[node].add("T" + str(j))
            elif a.stage == "Closing":
                edges[node] = {"completion:" + str(i)}
            elif a.stage == "AwaitClient":
                # An unavailable receiver cannot advance to make room.
                require(a.live and not s.inbox_full, "client-dependent-completion", node)
            if not self.graph_only:
                if a.stage in ("Owned", "Closing"):
                    require(a.held == self.footprint(i, s) and a.credit,
                            "incomplete-grant-or-credit", node)
                elif a.stage != "AwaitClient":
                    require(not any(a.held) and not a.credit, "wait-or-exit-with-grant", node)
            for j, other in enumerate(s.slots[:i]):
                require(not incompatible(a.held, other.held), "incompatible-holders", str((j, i)))
        path = cycle(edges)
        require(not path, "wait-cycle", " -> ".join(path))

    def edge(self, old, event, new):
        self.inspect(new)
        action, arg = event.split(":")
        if action != "fill":
            i = int(arg)
            if action == "arrive" or action == "replan":
                expected = old.queue + (i,)
            elif action in ("cancel", "die", "grant") and i in old.queue:
                expected = tuple(j for j in old.queue if j != i)
            else:
                expected = old.queue
            require(expected == new.queue, "rank-order-changed")
        if event.startswith("grant:") and not self.graph_only:
            i = int(event.split(":")[1])
            for j in old.queue[:old.queue.index(i)]:
                require(not incompatible(self.footprint(i, old), self.footprint(j, old)),
                        "barged-ahead-of-waiter", str((j, i)))
                if self.credits < len(old.slots) and sum(a.credit for a in old.slots) + 1 == self.credits:
                    require(False, "last-credit-barging", str((j, i)))

    def terminal(self, state):
        require(all(a.stage in ("Done", "Cancelled") for a in state.slots), "stranded-waiter")
        return "/".join(a.stage for a in state.slots)
