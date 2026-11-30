"""Compile and run the three bounded source-port workloads on Darwin; no network listener."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from collecte import BASE, read_csv

SOURCES = BASE / "temoins"
PROGRAMS = {
    "serveur.c": ("socketpair send recv shutdown close pthread_create pthread_join clock_gettime", []),
    "objet.cpp": ("openat close fstat pread mmap munmap", ["std::string_view"]),
    "atelier.rs": ("fsync getuid", ["File::options", "Read::read_exact", "Seek::rewind", "Write::write_all", "std::thread::spawn"]),
}


def run(args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"{Path(args[0]).name}: {result.stderr.strip()[:1200]}")
    return result.stdout.strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exercise(tmpdir):
    rustc = os.environ.get("RUSTC", "rustc")
    sdk = run(["xcrun","--sdk","macosx","--show-sdk-path"])
    known = {r["id"] for r in read_csv(BASE/"observations.csv")}
    proof = {"sdk":run(["xcrun","--sdk","macosx","--show-sdk-version"]),
             "clang":run(["/usr/bin/clang","--version"]).splitlines()[0],
             "rust":run([rustc,"--version"]), "results":[]}
    with tempfile.TemporaryDirectory(dir=tmpdir,prefix="temoins-api-") as tmp:
        root = Path(tmp)
        fixture = root / "object"
        fixture.write_bytes(b"NOVA")
        for arch,triple in [("arm64","aarch64-apple-darwin"),("x86_64","x86_64-apple-darwin")]:
            for name,(dependencies,standard) in PROGRAMS.items():
                src = SOURCES/name
                obj = root/(name+arch+".o")
                exe = root/(name+arch)
                if src.suffix==".rs":
                    run([rustc,"--edition=2024","--target",triple,"-C","opt-level=0","-C","panic=abort",
                         "--emit",f"obj={obj},link={exe}",src])
                else:
                    cpp = src.suffix==".cpp"
                    compiler = "/usr/bin/clang++" if cpp else "/usr/bin/clang"
                    flags = ["-arch",arch,"-isysroot",sdk]
                    run([compiler,*flags,"-std=c++17" if cpp else "-std=c11","-O0","-Wall","-Werror","-c",src,"-o",obj])
                    run([compiler,*flags,obj,"-o",exe])
                if run(["lipo","-archs",exe])!=arch:
                    raise ValueError("unexpected Mach-O architecture")
                imports = set(run(["/usr/bin/nm","-uj",obj]).splitlines())
                direct = []
                for symbol in dependencies.split():
                    matches = [v for v in imports if re.fullmatch("_"+symbol+r"(?:\$[A-Za-z0-9_]+)*",v)]
                    if len(matches)!=1 or "posix."+symbol not in known:
                        raise ValueError(f"{arch} {name}: missing direct import or public mapping for {symbol}")
                    direct.append({"id":"posix."+symbol,"import":matches[0]})
                launch=["arch","-"+arch,exe]
                args=[] if name=="serveur.c" else [fixture if src.suffix==".cpp" else root/(arch+".new")]
                run(launch+args)
                # The C++ probe must reject a missing object; the Rust create_new must refuse reuse.
                refusal=None
                if args:
                    bad = root/"absent" if src.suffix==".cpp" else args[0]
                    refusal=subprocess.run(launch+[bad], timeout=10, capture_output=True).returncode
                    if refusal != (2 if src.suffix==".cpp" else 1):
                        raise ValueError(f"{name}: unexpected refusal")
                proof["results"].append(dict(source=name,sha256=digest(src),arch=arch,
                                             direct=direct,language_apis=standard,exit=0,refusal=refusal))
    return proof



if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    data=exercise(os.environ["NOVAOS_TMPDIR"])
    output=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
    if args.record:
        (BASE/"temoins.json").write_text(output)
    else:
        print(output,end="")
