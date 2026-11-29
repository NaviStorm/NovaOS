"""Run scoped 6E shell witnesses against each current 6F release."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

from volume import NOVA, digest, require
from coexist import qualification_for
import session


def main():
    work = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees = NOVA.parents[1]
    require(work.parent == (trees / "tmp").resolve(), "private workspace required")
    for arch, target in (("aarch64", "aarch64-unknown-none-softfloat"), ("x86_64", "x86_64-unknown-none")):
        with qualification_for(trees, "shell-witness"):
            elf = work / "cargo" / target / "release/novaos"
            args = SimpleNamespace(arch=arch, tmp=work, elf=elf, case="witness", layout="us",
                                   base=trees / "diagnostic-uefi-phase5j/novaOS/build",
                                   window=False, dma_record=None)
            result = session.run(args)
            require(result["kernel_sha256"] == digest(elf), "unexpected release")
            result["execution"] = "functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive"
            (work / f"reg-6e-{arch}.json").write_text(json.dumps(result, indent=2) + "\n")

        import arm_live
        from live import Handoff, exercise, native
        checks = []
        with qualification_for(trees,"hid-regression"):
            for case in ("novalogs","isolation-lost"):
                if arch=="x86_64":
                    row=native(args,case,True)
                else:
                    media=work/"aarch64-input-usb-fr.iso"
                    with arm_live.machine(work,media,token=b"INPUT6D native request") as (q,d,hc,c,wd,before):
                        q.call("stop")
                        row=exercise(args,case,True,q,d,c,wd,before,Handoff(q,d,elf),hc)
                require(row["quarantined"] and row["internal_before"]==row["internal_after"], "legacy keyboard confinement")
                checks.append(row)
            (work / f"hid-refusal-{arch}.json").write_text(json.dumps(dict(kernel_sha256=digest(elf),checks=checks),indent=2)+"\n")


if __name__ == "__main__":
    main()
