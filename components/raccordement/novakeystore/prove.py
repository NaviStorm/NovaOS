#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline 09B controls. Every mutation is confined to a new disposable directory."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import zlib
import stat

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

if not __debug__:
    raise SystemExit("Assertions required")
PY = sys.executable
NAMES = ("CoreUtils", "FS", "SDK", "Kernel", "Drivers", "Shell", "Net", "Auth", "KeyStore")
PIN = nc.keystore.pin()
FR, EN = [nc.keystore.ROOT + "contrat." + lang + ".md" for lang in ("fr", "en")]
RECEIPT = "components/.novacoreutils.json"
nc.ENV["LC_ALL"] = "C"
GIT = nc.git
REV = GIT(ROOT, "rev-parse", "HEAD").decode().strip()
RESULTS = []


def event(name, code, reason):
    RESULTS.append(dict(case=name, exit=code, reason=reason))


def init(path):
    path.mkdir()
    GIT(path, "init", "--template=", "-q")
    assert not GIT(path, "remote").strip()
    assert not (path / ".git/objects/info/alternates").exists()


def missing(repo):
    for entry in PIN["files"].values():
        oid = entry["blob"]
        result = sp.check_output(["git", "-C", repo, "cat-file", "--batch-check"],
                                 input=(oid + "\n").encode(), env=nc.ENV)
        assert result == (oid + " missing\n").encode()
    assert not (repo / ".git/objects/info/alternates").exists()
    assert not (repo / "novaOS").exists()


def fixture(repo):
    init(repo)
    keep = {REV, GIT(ROOT, "rev-parse", REV + "^{tree}").decode().strip()}
    for line in GIT(ROOT, "ls-tree", "-rtz", REV).split(b"\0")[:-1]:
        fields, path = line.decode().split("\t", 1)
        if path not in PIN["files"]:
            keep.add(fields.split()[2])
    assert not keep.intersection(row["blob"] for row in PIN["files"].values())
    with tempfile.TemporaryFile(dir=repo) as pack:
        sp.run(["git", "-C", ROOT, "pack-objects", "--stdout", "--window=0", "--no-reuse-delta"],
               input=("\n".join(sorted(keep)) + "\n").encode(), env=nc.ENV, stdout=pack, check=True)
        pack.seek(0)
        sp.run(["git", "-C", repo, "index-pack", "--stdin"], env=nc.ENV, stdin=pack,
               stdout=sp.DEVNULL, check=True)
    (repo / "components").mkdir()
    for path in (ROOT / "components").iterdir():
        if path.name.endswith((".py", ".lock.json")):
            (repo / "components" / path.name).write_bytes(GIT(repo, "show", REV + ":components/" + path.name))
    missing(repo)


def loose_provider(source, repo):
    init(repo)
    objects = GIT(source, "rev-list", "--objects", "--no-object-names", PIN["commit"]).splitlines()
    for key in objects:
        kind = GIT(source, "cat-file", "-t", key).strip()
        raw = GIT(source, "cat-file", kind, key)
        actual = sp.check_output(["git", "-C", repo, "hash-object", "-w", "-t", kind, "--stdin"],
                                 input=raw, env=nc.ENV)
        assert actual.strip() == key
    # Deliberately wrong checkout bytes. No local branch or remote is needed.
    for path in (FR, EN):
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("untrusted checkout")


def assemble(source, provider, dest, case, reason=None):
    command = [PY, "-B", source / "components/novacoreutils.py", "assemble",
               args.repos / "NovaCoreUtils", dest, "--revision", REV]
    for name in NAMES[1:]:
        command.extend(["--nova" + name.lower() + "-repo",
                        provider if name == "KeyStore" else args.repos / ("Nova" + name)])
    p = sp.run(command, env=nc.ENV, stdout=sp.PIPE, stderr=sp.STDOUT)
    receipt = dest / RECEIPT
    if reason is None:
        assert p.returncode == 0 and receipt.is_file(), p.stdout[-1200:]
        event(case, 0, "complete receipt")
    else:
        assert p.returncode and reason.encode() in p.stdout, (case, p.stdout[-1200:])
        assert not receipt.exists() and not receipt.with_suffix(".sha256").exists()
        event(case, p.returncode, reason)


def object_tests(tmp, provider):
    for path in (FR, EN):
        row = PIN["files"][path]
        # Compare with the last public copy at its exact revision, even after removal.
        historical = "86942c20123ca37da584fd06e4e4466c6173f367"
        expected = f"{row['mode']} blob {row['blob']}\t{path}\0".encode()
        assert GIT(ROOT, "ls-tree", "-z", historical, "--", path) == expected
        nc.projection.match(path, row, GIT(ROOT, "show", historical + ":" + path))
        nc.projection.match(path, row, (args.witness / path).read_bytes())
    assemble(ROOT, tmp / "absent", tmp / "missing", "no-provider", "No such file or directory")
    occupied = tmp / "occupied"
    occupied.mkdir()
    (occupied / "keep").write_text("unchanged")
    assemble(ROOT, provider, occupied, "occupied", "Destination already exists")
    assert (occupied / "keep").read_text() == "unchanged"
    for lang, path in (("fr", FR), ("en", EN)):
        oid = PIN["files"][path]["blob"]
        item = provider / ".git/objects" / oid[:2] / oid[2:]
        saved = item.read_bytes()
        item.unlink()
        try:
            assemble(ROOT, provider, tmp / ("missing-" + lang), "missing-object-" + lang,
                     "cat-file " + oid + ": bad file")
            item.write_bytes(zlib.compress(b"blob 3\0bad"))
            assemble(ROOT, provider, tmp / ("corrupt-" + lang), "corrupt-object-" + lang,
                     "Projection: content " + path)
        finally:
            item.write_bytes(saved)
    for key, wrong, reason in (("commit", PIN["projection"], "wrong commit or tree"),
                               ("tree", PIN["projection_tree"], "wrong commit or tree"),
                               ("projection", PIN["commit"], "wrong commit or tree"),
                               ("projection_tree", PIN["tree"], "wrong commit or tree"),
                               ("inventory_sha256", "0" * 64, "inventory"),
                               ("manifest_sha256", "0" * 64, "manifest")):
        try:
            nc.keystore.export(provider, tmp, dict(PIN, **{key: wrong}), GIT)
        except ValueError as exc:
            assert reason in str(exc)
            event("pin-" + key, None, str(exc))
        else:
            raise AssertionError(key)
    changed = copy.deepcopy(PIN)
    changed["files"][EN]["mode"] = "100755"
    try:
        nc.keystore.export(provider, tmp, changed, GIT)
    except ValueError as exc:
        assert "inventory" in str(exc)
        event("provider-mode", None, str(exc))
    else:
        raise AssertionError("mode")
    fake = {"files": {FR.upper(): PIN["files"][FR]}}
    try:
        nc.keystore.distinct(PIN, nc.sdk.pin(), fake)
    except ValueError as exc:
        assert "overlap" in str(exc)
        event("cross-owner-case", None, str(exc))
    else:
        raise AssertionError("overlap")


# Intercept only the first actual registry child reader. All Git checks still run.
INTERCEPT = """
import os, runpy, sys
from pathlib import Path
def audit(event, args):
    if event == 'subprocess.Popen' and any(str(a).endswith(('abi_registre.py',
            'controle_api_publiques.py','registre_api_publiques.py','cycles_catalogue.py',
            'catalogue_api_externes.py','inventaire_externe/controle.py')) for a in args[1]):
        Path(os.environ['MARK']).write_text('reader')
        raise SystemExit(91)
sys.addaudithook(audit)
sys.path.insert(0,'components')
sys.argv=['components/check_sdk_registry.py',sys.argv[1],'--catalogue']
runpy.run_path(sys.argv[0],run_name='__main__')
"""


def gates(tmp, root):
    tools = tmp / "tools"
    tools.mkdir()
    marker = tmp / "called"
    for name in ("cargo", "rustc", "rustup", "python3"):
        path = tools / name
        route = ('case "$*" in *generate_abi.py*) ;; *) exec "$REAL_PY" "$@" ;; esac\n'
                 if name == "python3" else "")
        path.write_text('#!/bin/sh\n' + route + 'echo tool > "$MARK"\nexit 91\n')
        path.chmod(0o700)
    env = dict(nc.ENV, PATH=str(tools) + os.pathsep + os.environ["PATH"], MARK=str(marker),
               REAL_PY=PY, MAKEFLAGS="", MAKEFILES="", PYTHONDONTWRITEBYTECODE="1")
    def probe(case, reason):
        for label, command in (("make", ["make", "-j8", "-C", "novaOS", "kernel", "abi-check"]),
                               ("registry", [PY, "-B", "-c", INTERCEPT, ROOT])):
            marker.unlink(missing_ok=True)
            result = sp.run(command, cwd=root, env=env, stdout=sp.PIPE, stderr=sp.STDOUT)
            assert result.returncode != 0, case
            if reason:
                assert not marker.exists() and reason.encode() in result.stdout, (case, result.stdout[-800:])
            else:
                assert marker.read_text().strip() == ("reader" if label == "registry" else "tool")
            event(label + "-" + case, result.returncode, reason or "sentinel reached, not executed")
    probe("valid", None)
    for lang, name in (("fr", FR), ("en", EN)):
        path = root / name
        saved = tmp / "saved"
        path.rename(saved)
        try:
            probe("missing-" + lang, "path or case")
            path.symlink_to(saved)
            probe("linked-" + lang, "type or mode")
            path.unlink()
            path.write_bytes(saved.read_bytes() + b"x")
            path.chmod(0o644)
            probe("changed-" + lang, "content " + name)
            path.write_bytes(saved.read_bytes())
            path.chmod(0o755)
            probe("mode-" + lang, "type or mode")
            path.unlink()
            alias = path.with_name(path.name.upper())
            saved.rename(alias)
            probe("case-" + lang, "path or case")
            alias.rename(saved)
        finally:
            if saved.exists():
                if os.path.lexists(path):
                    path.unlink()
                saved.rename(path)
    extra = root / nc.keystore.ROOT / "extra.md"
    extra.touch()
    probe("extra", "path or case")
    extra.unlink()
    for name in sorted(nc.keystore.NEIGHBOURS):
        path = root / name
        raw = path.read_bytes()
        try:
            path.write_bytes(raw + b"x")
            probe("neighbour-" + name, "integrator object " + name)
        finally:
            path.write_bytes(raw)
    notice = root / nc.keystore.NOTICE
    original = notice.read_bytes()
    try:
        notice.write_bytes(original + b"x")
        probe("notice", "novaOS/LICENSE")
    finally:
        notice.write_bytes(original)
    receipt = root / RECEIPT
    checksum = receipt.with_suffix(".sha256")
    raw, seal = receipt.read_bytes(), checksum.read_bytes()
    good = json.loads(raw)
    try:
        receipt.unlink()
        probe("absent-receipt", "No prepared sources")
        receipt.write_bytes(raw)
        checksum.write_bytes(b"wrong")
        probe("checksum", "Wrong or missing assembly receipt digest")
        for key in ("commit", "tree", "projection", "projection_tree"):
            bad = copy.deepcopy(good)
            bad["novaKeyStore"][key] = "1" * 40
            receipt.write_text(json.dumps(bad))
            checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
            probe("receipt-" + key, "Wrong NovaKeyStore provenance")
        bad = copy.deepcopy(good)
        bad["novaKeyStore"]["mixed"][nc.keystore.NOTICE]["owner"] = "NovaKeyStore"
        receipt.write_text(json.dumps(bad))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        probe("false-notice-owner", "Wrong NovaKeyStore provenance")
        bad = copy.deepcopy(good)
        bad["novaKeyStore"]["history"]["trees"]["."] = "00"
        receipt.write_text(json.dumps(bad))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        probe("false-tree-proof", "tree proof")
        receipt.write_bytes(b'{"novaKeyStore":{},' + raw[1:])
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        probe("duplicate", "duplicate")
    finally:
        receipt.write_bytes(raw)
        checksum.write_bytes(seal)
    probe("restored", None)


def prove(tmp):
    source, provider, output = tmp / "source", tmp / "provider", tmp / "assembly"
    loose_provider(args.repos / "NovaKeyStore", provider)
    object_tests(tmp, provider)
    fixture(source)
    assemble(source, provider, output, "absent-historical-blobs")
    missing(source)
    raw = (output / RECEIPT).read_bytes()
    assert raw == (args.witness / RECEIPT).read_bytes()
    for path, row in json.loads(raw)["novaKeyStore"]["mixed"].items():
        nc.projection.match(path, row, (output / path).read_bytes())
        assert stat.S_IMODE((output / path).stat().st_mode) == 0o644
    assert not (output / "migration" / "verify.py").exists()
    gates(tmp, output)
    sp.run([PY, "-B", output / "components/novacoreutils.py", "check"], cwd=output, env=nc.ENV, check=True)
    assert (output / RECEIPT).read_bytes() == raw
    print(json.dumps(dict(revision=REV, receipt_sha256=nc.projection.digest(raw),
                          omitted=sorted(row["blob"] for row in PIN["files"].values()),
                          results=RESULTS), indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("repos", "scratch", "witness"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as folder:
        prove(Path(folder))
