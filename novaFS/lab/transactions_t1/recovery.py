"""Single-request durable publication model; F1/F2 are abstract persistence events."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Journal:
    phase: str = "Active"
    step: str = "private"
    # Actual head is a fault-injection observation, never a transaction receipt.
    head: str = "old"
    sent: bool = False
    f1: bool = False
    f2: bool = False
    receipt: str = ""
    delivery: str = "pending"
    holder: bool = True
    restarted: bool = False
    restored: bool = False
    frozen: bool = False
    quarantine: bool = False
    attested_rw: bool = False
    answer: str = ""
    witness: str = ""


class Recovery:
    def __init__(self, witness="absent", mutant=""):
        self.witness = witness
        self.mutant = mutant

    def initial(self):
        return Journal(witness=self.witness)

    def result(self, s):
        if s.phase == "RecoveryRequired":
            return "RecoveryRequired"
        if s.receipt:
            return s.receipt
        if s.phase in ("Active", "Ready", "Publishing"):
            return s.phase
        if self.mutant == "missing-means-abort":
            return "Aborted"
        return "Indeterminate"

    def moves(self, s):
        if s.answer:
            return
        yield "query", replace(s, answer=self.result(s))
        if s.holder and not s.restarted:
            if s.phase in ("Active", "Ready"):
                yield "owner-lost", replace(s, holder=False, phase="Aborted", receipt="Aborted")
            else:
                yield "owner-lost", replace(s, holder=False)
        if s.phase == "Active":
            yield "prepare", replace(s, phase="Ready")
            yield "cancel", replace(s, phase="Aborted", receipt="Aborted")
            yield "invalid-version", replace(s, phase="Conflict", receipt="Conflict")
        elif s.phase == "Ready":
            yield "F1", replace(s, phase="Publishing", step="dependencies", f1=True)
            yield "F1-failed", replace(s, phase="Aborted", receipt="Aborted", frozen=True,
                                       quarantine=True)
        elif s.phase == "Publishing" and s.step == "dependencies":
            yield "anchor-submit", replace(s, step="issued", sent=True)
        elif s.phase == "Publishing" and s.step == "issued":
            if self.mutant == "early-ack":
                yield "premature-success", replace(s, phase="Committed", receipt="Committed")
            for head in ("old", "new", "torn"):
                yield "uncertain-" + head, replace(s, phase="Indeterminate", head=head,
                                                  frozen=True, quarantine=True)
            yield "F2", replace(s, phase="Committed", f2=True, head="new", receipt="Committed")
        if s.receipt and s.delivery == "pending":
            if s.holder:
                yield "deliver", replace(s, delivery=s.receipt)
            yield "lose-reply", replace(s, delivery="lost")
        if s.receipt and s.delivery != "pending":
            # Only the query view loses its evidence. A previously delivered answer stands.
            yield "lose-local-receipt", replace(s, receipt="", phase="Indeterminate")
        if not s.restarted:
            # Uncertain device completions are explicit when an issued anchor is cut.
            heads = ("old", "new", "torn") if s.step == "issued" and s.phase == "Publishing" else (s.head,)
            for head in heads:
                phase = "RecoveryRequired" if head == "torn" else "Indeterminate"
                yield "restart-" + head, replace(s, phase=phase, step="reopened", head=head,
                        holder=False, restarted=True, receipt="", frozen=True, quarantine=True)
        if s.restarted and not s.restored:
            yield "restore-old-image", replace(s, restored=True, phase="Indeterminate", head="old",
                    attested_rw=self.mutant == "trust-restore", frozen=True, quarantine=True)


class IndependentVolumes:
    """Projection of two lineages with independent termination resources."""
    def __init__(self, mutant=""):
        self.mutant = mutant

    def initial(self):
        return ("Submitting", "Ready")

    def moves(self, state):
        local, other = state
        if local == "Submitting":
            yield "block-fault", ("Frozen", other)
            yield "block-complete", ("Committed", other)
        if other == "Ready" and not (self.mutant == "global-freeze" and local == "Frozen"):
            yield "other-commit", (local, "Committed")
