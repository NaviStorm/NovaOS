"""Named paths prove reachability of key outcomes; cross-history checks are relational."""
from cases import CASES
from explore import replay, require


def certificates():
    results = {}
    def path(label, case, words, check, observation):
        events = words.split()
        s = replay(*CASES[case](), events)
        require(check(s), "unreachable-claim", label)
        results[label] = dict(case=case, events=events, observed=observation(s))
        return s

    def lease(label, case, events, test):
        return path(label, case, events, test, lambda s: dict(queue=s.queue,
                    phases=[a.stage for a in s.slots], held=[a.held for a in s.slots],
                    credits=[a.credit for a in s.slots]))

    lease("shared-holders", "two-upgrades", "grant:0 grant:1",
          lambda s: all(a.stage == "Owned" for a in s.slots))
    lease("two-conversions-release-old-ranks", "two-upgrades",
          "grant:0 grant:1 replan:0 replan:1 grant:0 finish:0 grant:1 finish:1",
          lambda s: all(a.stage == "Done" and a.retry == 1 for a in s.slots))
    lease("late-extension-new-rank", "extend", "grant:0 replan:0 grant:1",
          lambda s: s.slots[0].stage == "Queue" and not any(s.slots[0].held))
    lease("disjoint-bypass", "disjoint-credit", "grant:2", lambda s: s.queue == (0, 1))
    lease("waiting-writer", "readers-writer",
          "arrive:0 grant:0 arrive:1 arrive:2 arrive:3 finish:0 grant:1",
          lambda s: s.queue == (2, 3))
    lease("dead-client-full-inbox", "holder-lifecycle",
          "arrive:0 grant:0 submit:0 fill:reply die:0 arrive:1 complete:0 grant:1 submit:1 complete:1",
          lambda s: all(a.stage == "Done" and not a.credit for a in s.slots))
    lease("expired-client", "holder-lifecycle", "arrive:0 grant:0 arrive:1 expire:0 grant:1",
          lambda s: s.slots[1].stage == "Owned")

    def transaction(label, case, events, test):
        return path(label, case, events, test, lambda s: dict(generation=s.generation,
                    files=[(r.oid, r.parent, r.name, r.data) for r in s.image],
                    results=[(a.phase, a.reason, a.results) for a in s.actors]))

    transaction("read-own-write", "private",
                "begin:0 grant:0 apply:0 apply:0 apply:0 prepare:0 submit:0 publish:0",
                lambda s: s.actors[0].results == (None, 2, None) and s.generation == 1)
    transaction("aborted-private-pair", "private", "begin:0 grant:0 apply:0 abort:0",
                lambda s: s.actors[0].phase == "Aborted" and s.generation == 0)
    transaction("ready-revoked", "revoke", "begin:0 apply:0 prepare:0 validate:0 revoke:0",
                lambda s: not s.actors[0].live and s.actors[0].phase == "Aborted")
    transaction("policy-ABA-at-ready", "policy-incarnation",
                "begin:0 apply:0 prepare:0 validate:0 rotate:0 expired-authority:0",
                lambda s: s.actors[0].reason == "policy-incarnation" and s.generation == 0)
    transaction("publisher-survives-client", "death",
                "begin:0 grant:0 apply:0 apply:0 prepare:0 submit:0 die:0 publish:0",
                lambda s: not s.actors[0].live and s.actors[0].phase == "Committed")
    transaction("replan-invalidates-private-prefix", "late-footprint", "begin:0 grant:0 apply:0 reject:0",
                lambda s: s.generation == 0 and s.actors[0].reason == "ReplanRequired")
    transaction("last-op-aborts-all", "last-op-refusal", "begin:0 grant:0 apply:0 reject:0",
                lambda s: s.generation == 0 and s.actors[0].reason == "Exists")
    transaction("skew-refused", "skew",
                "begin:0 apply:0 apply:0 begin:1 apply:1 apply:1 prepare:0 prepare:1 "
                "validate:0 submit:0 publish:0 conflict:1",
                lambda s: s.actors[0].phase == "Committed" and s.actors[1].phase == "Conflict")
    transaction("old-handle-after-move", "move-old-handle",
                "begin:0 apply:0 prepare:0 validate:0 submit:0 publish:0 "
                "begin:1 apply:1 apply:1 prepare:1 validate:1 submit:1 publish:1",
                lambda s: s.actors[1].results == (1, None) and s.image[3].parent == 3)
    transaction("disjoint-conservative-conflict", "two-independent",
                "begin:0 begin:1 apply:0 apply:1 prepare:0 prepare:1 validate:0 validate:1 "
                "submit:0 publish:0 conflict:1", lambda s: s.actors[1].reason == "version")

    def recovery(label, events, expected):
        return path(label, "recovery-absent", events, lambda s: s.answer == expected,
                    lambda s: dict(head=s.head, result=s.answer, local=s.receipt, F2=s.f2,
                                   delivered=s.delivery, quarantine=s.quarantine, restored=s.restored))
    recovery("lost-IPC-reconciled", "prepare F1 anchor-submit F2 lose-reply query", "Committed")
    recovery("receipt-lost", "prepare F1 anchor-submit F2 lose-reply lose-local-receipt query",
             "Indeterminate")
    recovery("torn-reopen", "prepare F1 anchor-submit uncertain-torn restart-torn query",
             "RecoveryRequired")
    for head in ("old", "new", "torn"):
        recovery("anchor-uncertain-" + head, "prepare F1 anchor-submit uncertain-" + head + " query",
                 "Indeterminate")
    historical = recovery("old-image-after-confirmed-publication",
              "prepare F1 anchor-submit F2 deliver restart-new restore-old-image query", "Indeterminate")
    never = recovery("old-image-without-publication", "restart-old restore-old-image query", "Indeterminate")
    def visible(s):
        # An old client may remember its answer. The reopened local service cannot see it.
        return (s.head, s.receipt, s.answer, s.witness, s.attested_rw)
    require(visible(historical) == visible(never) and historical.f2 != never.f2,
            "restoration-indistinguishability")
    results["indistinguishability"] = dict(paths=["old-image-after-confirmed-publication",
        "old-image-without-publication"], local_observation=visible(historical),
        historical_F2=[historical.f2, never.f2])

    prefix = "tx/begin:0 tx/grant:0 tx/apply:0 tx/apply:0 tx/prepare:0 handoff io/F1 io/anchor-submit "
    path("same-run-durable-read-after-lost-ack", "joint-f2", prefix +
         "durable-publish io/lose-reply tx/begin:1 tx/apply:1 tx/apply:1 tx/prepare:1 "
         "tx/validate:1 tx/submit:1 tx/publish:1 io/query",
         lambda s: s.volume.actors[1].results == (2, 2) and s.io.answer == "Committed",
         lambda s: dict(read=s.volume.actors[1].results, response=s.io.delivery, query=s.io.answer))
    path("same-run-quarantine", "joint-f2", prefix + "io/uncertain-new io/query",
         lambda s: s.io.quarantine and s.volume.generation == 0 and s.io.head == "new",
         lambda s: dict(last_visible_generation=s.volume.generation, device=s.io.head, query=s.io.answer))
    return results
