# SPDX-License-Identifier: MPL-2.0
"""Read the historical 6F power-cut witness using the portable T2 binaries."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile

if not __debug__:
    raise RuntimeError("Qualification requires Python assertions")

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = "qualification-6f.tar.gz"
ARCHIVE_HASH = "5e1249aa2ed3560758c1136a3127286e129555d0b3f1bb78dd7544824e94ae27"
MEMBERS_HASH = "c0182ce00cf6b71dc831dc885ffda7762a2dfa9b1785be8776cebe82316302c8"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(source):
    reference = ROOT / "novaOS/docs/validation/nsh-novafs-6f/observations.json.gz"
    with gzip.open(reference, "rt") as f:
        obs = json.load(f)["final"]["native-aarch64-power-cut-4096"]["offline_verify"][1]
    member = "recovery/cut-aarch64-4096-" + obs["image_sha256"] + ".raw"
    index = source / "membres.json"
    archive = source / ARCHIVE
    for p in (index, archive):
        if not stat.S_ISREG(p.lstat().st_mode):
            raise ValueError("ordinary archive files required")
    assert digest(index) == MEMBERS_HASH and digest(archive) == ARCHIVE_HASH
    entry = json.loads(index.read_text())[member]
    assert entry["bytes"] == 16 * 1024**2 and entry["sha256"] == obs["image_sha256"]
    with tarfile.open(archive, "r:gz") as bundle:
        info = bundle.getmember(member)
        assert info.isfile() and info.size == entry["bytes"]
        raw = bundle.extractfile(info).read(info.size)
    assert len(raw) == entry["bytes"] and hashlib.sha256(raw).hexdigest() == entry["sha256"]
    result = {}
    for arch in ("aarch64", "x86_64"):
        cpu = arch + "-apple-darwin"
        subprocess.run([ROOT/"novaFS/lab/run","build","--offline","--bin","novafs",
                        "--features","experimental-transactions"], check=True,
                       env={**os.environ, "NOVAFS_TARGET":cpu})
        binpath = Path(os.environ["CARGO_TARGET_DIR"]) / cpu / "release/novafs"
        args = ["4096","4096",obs["fs"],obs["lv"]]
        checked = subprocess.check_output([binpath,"verify",*args],input=raw).decode().strip()
        assert checked == obs["verification"]
        slot = max(obs["anchors"],key=obs["anchors"].get)
        bytes_read = 0
        for path, expected in obs["content_sha256"].items():
            got = subprocess.run([binpath,"salvage",*args,slot,path],input=raw,
                                 capture_output=True,check=True).stdout
            bytes_read += len(got)
            assert len(got) == 4*1024**2 and hashlib.sha256(got).hexdigest() == expected
        for path in obs["confirmed_absent"]:
            got = subprocess.run([binpath,"salvage",*args,slot,path],input=raw,capture_output=True)
            assert got.returncode == 1 and not got.stdout and got.stderr.splitlines()[-1] == b"NovaFS : NotFound"
        result[arch] = {"cli_sha256":digest(binpath),"verified":True,"bytes_read":bytes_read}
    assert digest(archive) == ARCHIVE_HASH
    print(json.dumps({"archive_sha256":ARCHIVE_HASH,"member_sha256":entry["sha256"],"sector":4096,
                      "anchors":obs["anchors"],"content_sha256":obs["content_sha256"],
                      "absent":obs["confirmed_absent"],"readers":result},indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
