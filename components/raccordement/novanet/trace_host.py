#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check host command selection and run the real corpus check, without repeating Rust tests."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def trace(root, net):
    source = root / "components/raccordement/novanet" / "recipes.py"
    require(sha(source) == sha(Path(__file__).with_name("recipes.py")), "recipe identity")
    sys.path.insert(0, str(source.parent))
    import recipes
    require(recipes.nc.HERE == root / "components", "wrong gate")
    prior = json.loads(recipes.nc.git(net, "show", NET + ":migration/evidence/comparison.json"))
    folder = root / "novaOS/tests/ethernet_v1"
    result = {}
    for arch in ("aarch64", "x86_64"):
        profile = prior["fresh_byte_pairs"][arch]
        out = root / "novaOS/build/net-host" / arch
        compiler = subprocess.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                                           text=True).strip()
        names = ("lib", "ipv4", "socle", "udp_tests", "tcp_tests", "config_tests", "auto_tests")
        require(set(names) == set(profile["tests"]), "07A suite inventory")
        expected = [[sys.executable, "-B", "vecteurs.py"]]
        for name in names:
            flags = ["--cfg", "ethernet_config", "--cfg", "ethernet_auto"] if name == "auto_tests" else []
            expected.append([compiler, "--edition=2024", "-Copt-level=2", "--target", arch + "-apple-darwin",
                             "--test", *flags, str(folder / (name + ".rs")), "-o", str(out / name)])
            expected.append([str(out / name), "--test-threads=1"])
        calls = []

        def observe(cmd, *, cwd, env, check):
            command = list(map(str, cmd))
            require(cwd == folder and check and env["CARGO_NET_OFFLINE"] == "true", "dispatch")
            require(command == expected[len(calls)], "command mismatch")
            if not calls:
                subprocess.run(command, cwd=cwd, env=env, check=True)
            calls.append(command)

        # Only the recipe's subprocess boundary is instrumented. Validation,
        # compiler lookup and the assertion against vecteurs.bin are real.
        recipes.sp = types.SimpleNamespace(run=observe, check_output=subprocess.check_output)
        recipes.host(arch)
        require(calls == expected and sha(folder / "vecteurs.bin") == profile["corpus"], "host coverage")
        out.rmdir()
        result[arch] = dict(corpus_checked=profile["corpus"], commands_observed_only=len(calls) - 1,
                            suites=list(names), compiled=0, executed_suites=0)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for n in ("root", "net"):
        cli.add_argument(n, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(trace(args.root, args.net), sort_keys=True, indent=2))
