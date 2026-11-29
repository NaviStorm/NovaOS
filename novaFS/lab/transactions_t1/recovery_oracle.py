"""Independent safety assertions; a mounted head and a receipt have different scopes."""
from explore import require


class ResultOracle:
    def initial(self, s):
        require(s.phase == "Active" and s.head == "old" and not s.receipt, "initial-receipt")

    def edge(self, old, event, s):
        require(not s.attested_rw, "unjustified-freshness", s.witness)
        require(not old.f2 or s.f2, "lost-decision-history")
        if s.receipt == "Committed" or s.delivery == "Committed" or s.answer == "Committed":
            require(s.f1 and s.sent and s.f2, "success-before-durable-fence")
        if s.f2 and not s.restored:
            require(s.head == "new", "fenced-head")
        if event == "query":
            if old.phase == "RecoveryRequired":
                allowed = {"RecoveryRequired"}
            elif old.receipt:
                allowed = {old.receipt}
            elif old.phase in ("Active", "Ready", "Publishing"):
                allowed = {old.phase}
            else:
                allowed = {"Indeterminate"}
            require(s.answer in allowed, "invented-outcome", str((old.head, s.answer)))
            require(old.head == s.head and old.receipt == s.receipt, "query-mutated-store")
        if s.receipt == "Aborted" or s.answer == "Aborted":
            require(not s.sent and not s.f2, "abort-after-anchor")
        if s.restarted:
            require(not s.receipt, "receipt-crossed-incarnation")
        if s.phase == "RecoveryRequired" or s.quarantine:
            require(s.frozen, "unfrozen-uncertainty")
        if old.quarantine:
            require(s.quarantine, "reuse-without-proof")
        if old.delivery not in ("pending", "lost"):
            require(s.delivery == old.delivery, "changed-delivered-result")
        if event == "owner-lost" and old.sent:
            require(old.phase == s.phase and old.head == s.head, "revocation-changed-decision")

    def terminal(self, s):
        require(bool(s.answer), "missing-query-outcome")
        if s.head == "torn" and s.restarted:
            require(s.answer == "RecoveryRequired", "accepted-torn-pair")
        return s.answer


class VolumesOracle:
    def initial(self, s):
        require(s == ("Submitting", "Ready"), "initial-lineages")

    def edge(self, old, event, s):
        if event.startswith("block-"):
            require(s[1] == old[1], "cross-lineage-effect")
        else:
            require(s[0] == old[0], "cross-lineage-effect")

    def terminal(self, s):
        require(s[1] == "Committed", "independent-lineage-stranded")
        return "/".join(s)
