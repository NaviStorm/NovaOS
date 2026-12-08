"""Compare two checked-out reference sites without running JavaScript or using the network."""
import base64
import csv
import gzip
import hashlib
import itertools
import json
import sys
from collections import Counter
from pathlib import Path


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def data(path):
    return json.loads(path.read_bytes().split(b"=", 1)[1].removesuffix(b";\n"))


def cards(site):
    result = {}
    for path in sorted((site / "data").glob("??.js")):
        part = data(path)
        require(not result.keys() & part.keys(), path)
        result.update(part)
    return result


def entries(site):
    index = data(site / "data/index.js")
    for ident, name, bucket, refs in index["entries"]:
        yield ident, name, bucket, [index["profiles"][i] for i in refs]


def search(site, meta):
    for name, count, *_ in meta["search"]:
        raw = (site / "integral" / (name + ".js")).read_text()
        prefix = f'NovaPacked("{name}","'
        suffix = '");\n'
        require(raw.startswith(prefix) and raw.endswith(suffix), name)
        packed = base64.b64decode(raw[len(prefix):-len(suffix)], validate=True)
        rows = json.loads(gzip.decompress(packed))
        require(len(rows) == count, name)
        for label, ident, refs, kind in rows:
            yield ident, label, kind, [meta["profiles"][i] for i in refs]


def compare_rows(before, after, added):
    seen = Counter()

    def retained():
        for row in after:
            if row[0] in added:
                seen[row[0]] += 1
            else:
                yield row

    count = 0
    for old, new in itertools.zip_longest(before, retained()):
        require(old == new, f"changed existing entry at {count}")
        count += 1
    require(seen == Counter(added), "unexpected new entries")
    return count


def compare(before, after):
    expected = Counter()
    for name in ("udp-v1", "tcp-v1", "configuration-ip-v1", "dhcp-dns-v1"):
        source = before.parent / "catalogue" / (name + ".csv")
        require(digest(source) == digest(after.parent / "catalogue" / source.name), source)
        with source.open(newline="") as stream:
            expected.update((row["id"], row["edition"]) for row in csv.DictReader(stream))
    a, b = cards(before), cards(after)
    require(all(b.get(i) == value for i, value in a.items()), "changed historical card")
    added = b.keys() - a.keys()
    actual = Counter((i, r["edition"]) for i in added for r in b[i]["rows"])
    require(actual == expected, "new observations differ from network editions")
    # Both directories must come from the stated revisions. Verify the public
    # registry anchor separately from the site's local consistency checks.
    old_lines, new_lines = [(site.parent / "registre.csv").read_bytes().splitlines(keepends=True)
                            for site in (before, after)]
    require(len(old_lines) == len(new_lines) == 258, "registry length")
    changed = [i for i, pair in enumerate(zip(old_lines, new_lines), 1) if pair[0] != pair[1]]
    require(changed == [123] and all(lines[122].startswith(b"gpu.devices,")
                                   for lines in (old_lines, new_lines)), "registry delta")
    prefix = ("https://github.com/NaviStorm/NovaOS/blob/"
              "accf28479ba381577ac6ab9e572b28e95fdbc26c/novaOS/docs/api-publiques/registre.csv#L")
    targets = set()
    for ident in added:
        for row in b[ident]["rows"]:
            for key, href in row["registry_links"].items():
                require(href.startswith(prefix), href)
                line = int(href.removeprefix(prefix))
                require(line > 0 and old_lines[line-1] == new_lines[line-1], href)
                require(old_lines[line-1].split(b",", 1)[0].decode() == key.removeprefix("nova."), key)
                targets.add(key)
    require(len(targets) == 44, "registry destinations")
    require("nova.gpu.devices" in a, "missing historical GPU record")
    old, new = (data(site / "integral/meta.js") for site in (before, after))
    variable = {"total", "totalObservations", "legacy", "reviewed", "profiles", "search", "searchLetters"}
    fixed = lambda meta: {k: v for k, v in meta.items() if k not in variable}
    require(fixed(old) == fixed(new), "changed external metadata")
    require(set(new["reviewed"]) == set(old["reviewed"]) | added, "reviewed IDs")
    for key, delta in (("total", len(added)), ("legacy", len(added)),
                       ("totalObservations", sum(actual.values()))):
        require(new[key] - old[key] == delta, key)
    details = lambda site: {p.name: digest(p) for p in (site / "integral").glob("d??.js")}
    original = details(before)
    require(original and original == details(after), "changed external details")
    indexed = compare_rows(entries(before), entries(after), added)
    searched = compare_rows(search(before, old), search(after, new), added)
    require(indexed == len(a) and searched == old["total"], "index size")
    return dict(preserved_cards=len(a), preserved_search_entries=searched,
                identical_external_files=len(original), registry_targets=len(targets), new_ids=len(added),
                new_observations=sum(actual.values()), totals=[
                    {k: m[k] for k in ("total", "totalObservations", "legacy")} for m in (old, new)])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("compare_reference.py BASE_REFERENCE FINAL_REFERENCE")
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
