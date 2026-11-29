# SPDX-License-Identifier: MPL-2.0
"""Read-only local triage of an exclusively held offline copy of a P9 logical volume."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess


def identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def fingerprint(file):
    file.seek(0)
    h = hashlib.sha256()
    for chunk in iter(lambda: file.read(1024*1024), b""):
        h.update(chunk)
    return h.hexdigest()


def accounting(report, count):
    fields = ("alloues_blocs", "vivants_blocs", "recuperables_blocs", "reserves_maintenance_blocs",
              "disponibles_blocs", "reserves_transaction_blocs", "cible_maintenance_blocs")
    values = [report.get(key) for key in fields]
    if any(type(value) is not int or value < 0 for value in values):
        return False
    allocated, live, deferred, maintenance, available, pending, target = values
    return (report.get("schema") == "novafs-space-1" and report.get("domaine") == "fs"
            and report.get("capacite_blocs") == count and report.get("unite_bloc_octets") == 4096
            and pending == 0 and allocated == live + deferred
            and count == allocated + maintenance + available and maintenance <= target)


def examine(reader, image, sector, fs, lv):
    if sector not in (512,4096) or any(not re.fullmatch("[a-f0-9]{32}", v) or int(v,16)==0 for v in (fs,lv)):
        raise ValueError("expected sector geometry and nonzero external filesystem/volume identifiers")
    st = image.lstat()
    if not stat.S_ISREG(st.st_mode) or not st.st_size or st.st_size % 4096:
        raise ValueError("expected a whole regular offline volume copy")
    fd = os.open(image, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        previous = identity(st)
        if previous != identity(os.fstat(fd)):
            raise ValueError("copy changed before inspection")
        initial = fingerprint(f)

        def read(action):
            f.seek(0)
            cmd = [reader, action, str(st.st_size // 4096), str(sector), fs, lv]
            result = subprocess.run(cmd, stdin=f, capture_output=True, check=False)
            report = json.loads(result.stdout)
            statuses = {0:"coherent",1:"incoherent",2:"usage",3:"incomplet"}
            if (not isinstance(report, dict) or result.returncode not in statuses or
                statuses[result.returncode] != report.get("statut")):
                raise ValueError("reader failed or returned inconsistent status")
            if result.returncode == 2:
                raise ValueError("reader rejected invocation")
            return result.returncode, report

        code, check = read("check")
        if check.get("schema") != "novafs-check-1":
            raise ValueError("unknown reader report")
        volume = "RecoveryRequired"
        space = None
        if code == 0:
            slots = check.get("slots",[])
            pair = check.get("paire",{})
            if (check.get("domaine") != "lv" or pair.get("etat") != "verifiee" or
                len(slots) != 2 or [v["slot"] for v in slots] != [0,1] or
                any(v.get("vue_verifiee") is not True or v["ancre"]["fs"] != fs or
                    v["ancre"]["lv"] != lv for v in slots) or pair.get("slot") not in (0,1) or
                pair.get("generation") != slots[pair["slot"]]["ancre"]["generation"]):
                raise ValueError("incomplete lineage or pair proof")
            code, space = read("space")
            if code == 0:
                if not accounting(space, st.st_size//4096):
                    raise ValueError("inconsistent accounting")
                volume = "VerifiedPair"
        if (initial != fingerprint(f) or previous != identity(os.fstat(fd)) or
            previous != identity(image.lstat())):
            raise ValueError("copy changed during inspection")
        return dict(schema="novafs-t4-local-1", volume=volume, transaction="Indeterminate",
                    freshness="Unknown", sha256=initial, sector=sector, bytes=st.st_size,
                    check=check, space=space)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--sector", type=int, choices=(512,4096), required=True)
    parser.add_argument("--fs", required=True)
    parser.add_argument("--lv", required=True)
    parser.add_argument("copy", type=Path)
    args = parser.parse_args()
    try:
        report = examine(args.reader.resolve(strict=True), args.copy, args.sector, args.fs, args.lv)
        status = 0 if report["volume"] == "VerifiedPair" else 1
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
        report = dict(schema="novafs-t4-local-1", volume="NotEvaluated",
                      transaction="Indeterminate", freshness="Unknown", error=str(exc))
        status = 2
    print(json.dumps(report,sort_keys=True))
    return status


if __name__=="__main__":
    raise SystemExit(main())
