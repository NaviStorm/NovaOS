#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce the 08C removal, reader and navigation registers from the 08B assembly."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
import sys
from urllib.parse import unquote, urlsplit

BEFORE = "fc3eb91de09812b9c208f09d6d700fc64536802f"
AUTH = "f435bae92ba42df60faebb8021a97232b0546ce2"
DRIVERS_CONTEXT = "9ac2510853d98149863b2eb6079dd919a4e34ca8"
AREA = "components/raccordement/novaauth/"
PREFIX = "novaOS/user/novaauth/"
LICENSE = "novaOS/LICENSE"
OLD_SUM = "6c1e2bc795bf9c3aaa72ea4421f44be4a5c74ea20162f23158eb938bd77aca43"
URL = "https://github.com/"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return sp.check_output(["git", "-c", "protocol.allow=never", "-c", "core.useReplaceRefs=false",
                            "--no-replace-objects", "-C", repo, *args])


def unique(items):
    result = dict(items)
    check(len(items) == len(result), "duplicate key")
    return result


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def read(path):
    return decode(path.read_bytes())


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def rows(repo, rev, *paths):
    pairs = []
    for record in git(repo, "ls-tree", "-rz", rev, "--", *paths).split(b"\0"):
        if record:
            info, path = record.decode().split("\t", 1)
            pairs.append((path, info.split()))
    return unique(pairs)


def link(repo, rev, path):
    return URL + repo + "/blob/" + rev + "/" + path


def old_inputs(os_repo):
    def get(path):
        return git(os_repo, "show", BEFORE + ":" + path)
    raw = get(AREA + "SHA256SUMS")
    check(sha(raw) == OLD_SUM, "08B manifest")
    sums = unique([(n, h) for h, n in (line.split("  ", 1) for line in raw.decode().splitlines())])
    check(len(sums) == 29 and all(sha(get(n)) == h for n, h in sums.items()), "08B checksums")
    lock = decode(get("components/novaauth.lock.json"))
    check(lock["commit"] == AUTH, "provider")
    return lock, decode(get(AREA + "evidence/inventory.json"))


# Each entry has a release or campaign context even where no checksum text was found.
REASONS = {
    "lancement-generique-flux-redirections.md": "ELF and shell redirection contract at its cited commits",
    "limine-passage-relais-qemu-v0.24.0.md": "versioned Limine reproduction and cause",
    "novaauth-autorite-production-v0.24.0.md": "persistent authority integration baseline and bounds",
    "novaauth-enveloppes-recuperation-v0.24.0.md": "dated recovery envelope specification",
    "novaauth-horloge-signataire-v0.24.0.md": "signer clock decision and scope",
    "novaauth-metadonnees-transport-v0.24.0.md": "per-link transport budget and metadata contract",
    "novaauth-politiques-v0.24.0-phase3.md": "phase 3 policy and revocation evidence",
    "novaauth-recuperation-2-sur-2-v0.24.0.md": "dated two-share recovery proposal",
    "novaauth-revocation-distante-v0.24.0.md": "conditional admission and withdrawal ordering decision",
    "novaauth-v0.24.0-phase2.md": "phase 2 registry and enrolment record",
    "novaauth-v0.24.0-phase3.md": "phase 3 possession qualification record",
}


def navigation(repo, root, drivers, inv, files):
    result = []
    observed = set()
    for key, evidence in sorted(inv["documents"].items()):
        context, name = key.split(":", 1)
        owner, rev = context.split("@")
        check(owner in ("NovaDrivers", "NovaOS"), name)
        mixed = owner == "NovaDrivers"
        host = "NovaOS-Foundation/NovaDrivers" if mixed else "NaviStorm/NovaOS"
        path = root / name
        raw = path.read_bytes()
        historical = DRIVERS_CONTEXT if mixed else BEFORE
        check(sha(raw) == evidence["sha256"] and raw == git(drivers if mixed else repo, "show", rev+":"+name)
              == git(repo, "show", historical+":"+name), name)
        lines = raw.decode().splitlines()
        reason = "digest reference, keep bytes and original context"
        if not evidence["digest_mentions"]:
            reason = REASONS[path.name]
            observed.add(path.name)
        links = []
        for item in inv["links"]:
            if item["document"] != key:
                continue
            line = lines[item["line"]-1]
            target = item["target"]
            check(not item["anchor"], "review new fragment")
            hrefs = re.findall(r"\]\(<?([^\s)>]+)", line)
            if item["scope"] == "relative":
                valid = [h for h in hrefs if not urlsplit(h).scheme and not urlsplit(h).fragment and
                         posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(urlsplit(h).path))) == target]
                where = historical
            else:
                check(item["scope"] == "NaviStorm/NovaOS@" + DRIVERS_CONTEXT, name)
                where = DRIVERS_CONTEXT
                valid = [h for h in hrefs if h == link("NaviStorm/NovaOS", where, target)]
            check(valid and sha(git(repo, "show", where+":"+target)) == files[target]["sha256"], name)
            links.append(dict(line=item["line"], href=valid[0], target=target,
                              context=link("NaviStorm/NovaOS", where, target),
                              provider=link("NovaOS-Foundation/NovaAuth", AUTH, target)))
        hints = inv["prose_path_hints"][key]
        check(all("novaauth" in lines[i-1].lower() for i in hints), name)
        result.append(dict(name=name, owner=owner, sha256=sha(raw), preserve=reason,
                           digest_mentions=evidence["digest_mentions"], text_lines=hints, links=links,
                           original=link(host, rev, name), consult=link("NaviStorm/NovaOS", historical, name)))
    check(observed == set(REASONS) and len(result) == 21 and
          sum(len(r["links"]) for r in result) == 29, "navigation coverage")
    return result


def recipe_route(name, text):
    if name.startswith("components/raccordement/"):
        return "prior migration evidence at recorded revision"
    if name.endswith(".patch"):
        return "historical patch, exact preimage and profile required"
    if name == "novaOS/kernel/build.rs":
        return "checked Make, watch identity and conditional storage profile"
    if name == "novaOS/boot/diagnostic-5e/regression.sh":
        return "checked assembly, filtered distribution test requires identity manifest"
    if name.endswith("/service/profile.py"):
        return "historical Git archive and patch preimages, use original full revision"
    if name in (PREFIX+"service/paquet_lab.py", "novaOS/tests/killer_e2400/construire.py",
                "novaOS/tests/ethernet_pci/construire.py"):
        return "pkg01 builder or dynamic Python client, checked assembly for current inputs"
    if re.search(r'["\']git["\']|\bgit (?:diff|show|archive|apply|rev-parse)', text):
        return "original Git revision for archive, patch, comparison or provenance"
    if name.startswith(PREFIX):
        return "private or synthetic lab module, checked assembly only for compatible standalone inputs"
    return "mixed system or model reference, original campaign unless separately exercised in assembly"


def readers(root, inv):
    entries = []
    for r in inv["recipes"]:
        name = r["path"]
        data = (root/name).read_bytes()
        check(sha(data) == r["sha256"], name)
        text = data.decode()
        def lines(pattern):
            return [i for i, s in enumerate(text.splitlines(), 1) if re.search(pattern, s)]
        entries.append(dict(path=name, sha256=r["sha256"], source=r["context"], git_hint=r["git_hint"],
                            route=recipe_route(name, text),
                            git_operations=lines(r'["\']git["\']|\bgit (?:archive|show|diff|apply|rev-parse)'),
                            dynamic_candidates=lines(r'sys\.path|importlib|runpy|__import__|os\.environ|\.glob\(|\.rglob\('),
                            original_hits=r["lines"], literal_candidates=r["names"]))
    check(len(entries) == 107 and sum(x["git_hint"] for x in entries) == 21, "recipes")
    # Keep duplicate evidence (e.g. sibling and search path) distinguishable.
    edges, seen = [], set()
    for source, target, kind, line in inv["edges"]:
        check((root/source).is_file() and (root/target).is_file(), source)
        if line:
            check(1 <= line <= len((root/source).read_bytes().splitlines()), source)
        if (source, target) in seen:
            status = "additional observation of same path pair"
        elif kind.endswith("candidate") or kind.startswith("conditional"):
            status = "conditional or search path candidate"
        else:
            status = "declared path, convention or explicit recipe"
        seen.add((source, target))
        edges.append([source, target, kind, line, status])
    check(len(edges) == 373, "edges")
    return dict(recipes=entries, edges=edges, distinct_pairs=len(seen),
                counts=dict(Counter(r["route"] for r in entries)), owners=inv["readers"],
                scope="Read-only route review in the 08B export. Line hits and declared edges do not prove execution.")


def route(n, row):
    rel = n[len(PREFIX):]
    if row["embedded_input_lines"]:
        return "Private guest profile only, review embedded inputs and never publish outputs"
    if rel.endswith(("Cargo.toml", "Cargo.lock")):
        return "Preserve the independent Cargo root and its lock in the assembly"
    if rel == "src/paquet_elf.rs":
        return "Identity and Drivers catalogue, including textual UEFI inclusion"
    if rel == "service/paquet_lab.py":
        return "Python pkg01 builder imported by PCI and E2400 via the assembled service path"
    if rel == "service/src/bin/common/recovery_folder.rs":
        return "Historical recovery VFS patch input, retain patch and preimage at their revision"
    if rel == "transport_qemu/port_invite.rs":
        return "Historical incarnation transport patch input, retain original revision"
    if rel == "transport_qemu/adaptateur.rs":
        return "Explicit rustc transport test target of the 08A harness"
    if rel.startswith("autorite_qemu/"):
        return "Python lab module, explicit test selection or standalone helper, synthetic inputs only"
    if rel.startswith("src/"):
        return "Identity crate, conditional storage, catalogue and lab features"
    if rel.startswith(("tests/", "examples/")):
        return "Cargo test or example discovery, respect declared feature gates"
    if rel.startswith("recuperation/"):
        return "Recovery crate and its selected tests"
    if rel.startswith("service/"):
        return "Session crate, binaries and conditional private profiles"
    return "Private transport lab, keep original campaign context"


def decisions(repo, root, provider, lock, inv):
    historical = rows(repo, BEFORE, PREFIX, LICENSE)
    retained = {PREFIX+n for k in ("system", "reserved") for n in lock[k]}
    files = lock["files"]
    check(historical.keys() == files.keys() | retained | {LICENSE}, "scope")
    delivery = rows(provider, AUTH, PREFIX, LICENSE)
    projection = rows(provider, lock["projection"], PREFIX, LICENSE)
    check(delivery == projection and delivery.keys() == files.keys() | {LICENSE}, "delivery scope")
    suspended = decode(git(repo, "show", BEFORE+":"+AREA+"evidence/suspended.json"))["files"]
    result = {}
    for n, (mode, kind, oid) in historical.items():
        data = (root/n).read_bytes()
        check(kind == "blob" and mode == "100644" and data == git(repo, "show", BEFORE+":"+n), n)
        record = dict(mode=mode, blob=oid, sha256=sha(data), bytes=len(data))
        if n in files or n == LICENSE:
            check(delivery[n] == historical[n] and all(files.get(n, lock["notices"].get(n))[k] == v
                  for k,v in record.items()) and data == git(provider, "show", AUTH+":"+n), n)
        if n in files:
            r = inv["files"][n]
            record.update(decision="remove", owner="NovaAuth", commit=AUTH, reason=route(n,r),
                          restoration="independent 08A delivery restored for 08C",
                          direct=r["direct"], indirect=sorted(set(r["upstream"])-set(r["direct"])),
                          measured_08B=r["measured"], historical=r["recovery"], suspended=suspended[n],
                          embedded_lines=r["embedded_input_lines"], required_features=r["required_features"])
        else:
            role = ("shared notice checked in place" if n == LICENSE else
                    "reserved integrator witness" if n[len(PREFIX):] in lock["reserved"] else
                    "system, policy, mixed test or profile input")
            record.update(decision="retain", owner="NovaSDK" if n == LICENSE else "NovaOS", reason=role)
        result[n] = record
    return result


def index(docs):
    lines = ["# Consultation historique · Historical navigation", "",
             "Les documents restent à leur révision de campagne. Ouvrir le contexte pour suivre les chemins relatifs. "
             "La source actuelle est dans NovaAuth privé. Les numéros de ligne désignent le document historique.", "",
             "Use the historical context to follow relative links. Current source links require private NovaAuth access. "
             "Line numbers refer to the historical document.", ""]
    for doc in docs:
        lines.extend(["## " + doc["name"], "",
                      f"[Contexte / context]({doc['consult']}) · [Original]({doc['original']})", "",
                      doc["preserve"] + "."])
        for item in doc["links"]:
            lines.append(f"- L{item['line']} · [{item['target']}]({item['context']}) · [NovaAuth]({item['provider']})")
        lines.append("")
    return "\n".join(lines).encode()


def generate(repo, root, provider, drivers):
    lock, inv = old_inputs(repo)
    docs = navigation(repo, root, drivers, inv, lock["files"])
    return {"navigation.json": encoded(docs), "index.md": index(docs),
            "readers.json": encoded(readers(root, inv)),
            "decisions.json": encoded(decisions(repo, root, provider, lock, inv))}


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("review.py NOVAOS EXPORT_08B RESTORED_AUTH DRIVERS NEW_OUTPUT")
    dest = Path(sys.argv[5])
    dest.mkdir(mode=0o700)
    for name, data in generate(*map(Path, sys.argv[1:5])).items():
        with (dest/name).open("xb") as stream:
            stream.write(data)
