"""Query the same read-only catalogue for local references and the future portal."""
import argparse
import json
import re
import sys
import tomllib
from datetime import date

from collecte import BASE, FIELDS, read_csv

# Edition is always matched on its own axis. A documentation snapshot can record
# events on a different axis (e.g. man-pages 6.12 describes kernel Linux 2.6).
AXES = {
    "linux": ("Linux", "Linux man-pages", "Linux kernel"),
    "glibc": ("GNU/Linux", "glibc", "glibc"),
    "posix": ("POSIX", "POSIX.1", "POSIX.1"),
    "apple": ("macOS", "Apple DocC capture", "macOS"),
    "apple-sdk": ("macOS", "macOS SDK", "macOS"),
    "node": ("cross-platform", "Node.js release", "Node.js"),
    "winmd": ("Windows", "Microsoft.Windows.SDK.Win32Metadata", "Windows"),
    "windows": ("Windows", "windows-sys", "Windows"),
    "vulkan": ("cross-platform", "Vulkan-Headers", "Vulkan core"),
    "opencl": ("cross-platform", "OpenCL-Docs", "OpenCL core"),
    "onnx-opset": ("cross-platform", "ai.onnx opset changes", "ai.onnx opset"),
    "onnx": ("cross-platform", "ONNX", "ai.onnx opset"),
    "qt": ("cross-platform", "Qt Widgets documentation", "Qt Widgets"),
    "nova-sdk": ("NovaOS", "nova-system Rust SDK", "nova-system Rust SDK"),
    "novaos": ("NovaOS", "NovaOS revision", "NovaOS"),
}
STATUS_FIELDS = ("introduced","first_available","stabilized","deprecated","deprecated_date",
                 "removal_planned","removed","replacement")
# Ordre d’intégration des profils du réseau ; leurs éditions restent distinctes des livraisons.
NETWORK_EDITIONS = {
    "v0.25.0-udp-lab": "udp-v1.csv",
    "v0.25.0-tcp-lab": "tcp-v1.csv",
    "v0.25.0-config-lab": "configuration-ip-v1.csv",
    "v0.25.0-auto-lab": "dhcp-dns-v1.csv",
}
INPUTS = ("observations.csv","sdk-apple.csv","historique-natif.csv","sdk-nova.csv","winmd.csv", *NETWORK_EDITIONS.values())


def availability_class(row):
    if row["removed"] or row["lifecycle"] == "removed":
        return "removed"
    if row["kind"] == "index-entry":
        return "documented-name-only"
    if row["provider"] == "novaos":
        return {"delivered":"delivered", "dispatched":"dispatched", "proposed":"planned",
                "excluded":"excluded", "partial":"partial", "lab":"lab"}[row["implementation"]]
    if row["provider"] == "nova-sdk":
        return "delivered"
    if row["provider"] == "apple-sdk":
        return "linked"
    if row["provider"] == "glibc":
        return "abi-listed"
    return "documented"


def records():
    archived_sdks = sorted(p.name for p in BASE.glob("sdk-apple-[0-9]*.csv")
                           if re.fullmatch(r"sdk-apple-[0-9.]+\.csv",p.name))
    for name in (*INPUTS,*archived_sdks):
        for row in read_csv(BASE/name):
            platform, edition_axis, lifecycle_axis = AXES[row["provider"]]
            yield dict(row, platform=platform, edition_axis=edition_axis, lifecycle_axis=lifecycle_axis,
                       status=availability_class(row))
    sources = {r["id"]:r for r in read_csv(BASE/"sources.csv")}
    for seed in read_csv(BASE/"entrees.csv"):
        spec = sources[seed["source_id"]]
        row = dict.fromkeys(FIELDS,"")
        for field in ("id","kind","domain","declaration","native_ids","assessment","reference",
                      "implementation","qualification","lifecycle"):
            row[field] = seed[field]
        row.update(provider="seed", edition=spec["baseline"], module=spec["id"], platform=spec["ecosystem"],
                   edition_axis="manual source baseline",lifecycle_axis="unresolved",
                   evidence="entrees.csv#"+seed["id"], semantic_profile="seed:"+seed["id"],
                   limits=seed["contract_fr"]+" / "+seed["contract_en"], status="manual-reference")
        yield row


def timeline_events():
    source=json.loads((BASE/"evenements.json").read_text())
    if source["schema"]!=1:
        raise ValueError("unknown event format")
    for event in source["events"]:
        if event["date"]:
            date.fromisoformat(event["date"])
        if not all(event.get(k) for k in ("id","axis","edition","reference","evidence","fr","en")):
            raise ValueError("unattributed event")
        yield dict(event,record_type="event")
    ledger=json.loads((BASE/"cycles-natifs.json").read_text())
    for entry in ledger["notices"]:
        path=(BASE.parent/entry["notice"]).resolve()
        if not path.is_relative_to(BASE.parent):
            raise ValueError("invalid notice")
        notice=tomllib.loads(path.read_text())
        yield dict(record_type="event",id="nova."+entry["id"],event="deprecation",axis="NovaOS",
                   deprecated=notice["version"],deprecated_date=notice["announced"],
                   removal_planned=entry.get("removal_planned"),removed=entry.get("removed"),
                   removed_date=entry.get("removed_date"),replacement=notice["replacement"],
                   reference=notice["notice"],evidence=entry["notice"])


def edition_rows(rows, provider, edition, module=None):
    found = [r for r in rows if (r["provider"],r["edition"]) == (provider,edition)]
    if not found:
        raise ValueError(f"unknown provider/edition: {provider} {edition}")
    if module and not any(r["module"] == module for r in found):
        raise ValueError(f"unknown module in this edition: {module}")
    return [r for r in found if not module or r["module"] == module]


def changes(before, after):
    def keyed(items):
        result = {}
        for row in items:
            key = (row["module"],row["id"],row["architecture"])
            if key in result:
                raise ValueError("duplicate identity in a snapshot: "+str(key))
            result[key] = row
        return result
    a,b = keyed(before),keyed(after)
    shared = {r["module"] for r in before} & {r["module"] for r in after}
    result = []
    for key in sorted(a.keys() | b.keys()):
        item = {"id":key[1],"module":key[0],"architecture":key[2]}
        if key[0] not in shared:
            result.append(dict(item,change="scope-added" if key in b else "scope-not-recollected"))
        elif key not in a or key not in b:
            result.append(dict(item,change="new-observation" if key in b else "absent-pending-review"))
        else:
            for field in ("declaration","limits","behavior_digest","availability","architecture","lifecycle",
                          "planned_target","status",*STATUS_FIELDS):
                if a[key][field] != b[key][field]:
                    result.append(dict(item,change=field,previous=a[key][field] or None,
                                       current=b[key][field] or None,reference=b[key]["reference"]))
    return result


def version(text):
    if not re.fullmatch(r"\d+(?:\.\d+)*",text):
        raise ValueError("numeric platform version required: "+text)
    parts = [int(v) for v in text.split(".")]
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def at_platform(row, requested):
    if row["provider"] == "windows":
        if not row["limits"].startswith("{"):
            return "unknown"
        spec = json.loads(row["limits"])
        for field in ("target-min-winverclnt","target-min-winversvr"):
            minimum=spec[field].partition("[")[0].strip()
            if requested.casefold()==minimum.casefold():
                return "documented-minimum"
        return "unknown"
    target = version(requested)
    if row["removed"] and target >= version(row["removed"]):
        return "removed"
    since = row["first_available"] or row["introduced"]
    if since and target < version(since):
        return "before-availability"
    if row["deprecated"] and target >= version(row["deprecated"]):
        return "documented-deprecated"
    if since:
        return "minimum-satisfied-unverified"
    return "unknown"


def emit(rows):
    for row in rows:
        print(json.dumps({k:(v if v != "" else None) for k,v in row.items()},ensure_ascii=False,sort_keys=True))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command",required=True)
    sub.add_parser("editions")
    hist = sub.add_parser("history")
    hist.add_argument("id")
    listing = sub.add_parser("list")
    listing.add_argument("provider")
    listing.add_argument("edition")
    listing.add_argument("--module")
    listing.add_argument("--available",action="store_true",help="omit plans, exclusions, withdrawals and manual seeds")
    listing.add_argument("--id")
    listing.add_argument("--arch")
    listing.add_argument("--status",choices=("documented","documented-name-only","dispatched","delivered","planned","excluded",
                                           "partial","lab","linked","removed","abi-listed","manual-reference"))
    diff = sub.add_parser("diff")
    diff.add_argument("provider")
    diff.add_argument("previous")
    diff.add_argument("current")
    diff.add_argument("--module")
    opset=sub.add_parser("opset",help="latest applicable ai.onnx schema at this opset")
    opset.add_argument("version",type=int)
    opset.add_argument("--id")
    platform = sub.add_parser("platform")
    platform.add_argument("provider", choices=("apple","apple-sdk","linux","onnx","windows"))
    platform.add_argument("edition",help="source documenting the bounds")
    platform.add_argument("version",help="version on the lifecycle axis")
    platform.add_argument("--id")
    args = cli.parse_args()
    rows = list(records())
    if args.command == "editions":
        for p,e,a in sorted({(r["provider"],r["edition"],r["edition_axis"]) for r in rows}):
            emit([dict(provider=p,edition=e,axis=a)])
    elif args.command == "history":
        hits = [r for r in rows if r["id"] == args.id]
        if not hits:
            raise ValueError("unknown id: "+args.id)
        def edition_key(r):
            if r["provider"]=="novaos":
                from natif import REVISIONS
                order = (*REVISIONS, *NETWORK_EDITIONS)
                return (r["edition_axis"], order.index(r["edition"]), (), r["module"])
            segments=re.findall(r"\d+|\D+",r["edition"])
            normalized=tuple((0,int(s)) if s.isdigit() else (1,s) for s in segments)
            return (r["edition_axis"],0,normalized,r["module"])
        emit(dict(r,record_type="observation") for r in sorted(hits,key=edition_key))
        emit(e for e in timeline_events() if e["id"] == args.id)
    elif args.command == "opset":
        changesets=[r for r in rows if r["provider"]=="onnx-opset"]
        if not 1<=args.version<=max(int(r["edition"]) for r in changesets):
            raise ValueError("unindexed ai.onnx opset")
        applicable={}
        for r in sorted(changesets,key=lambda r:int(r["edition"])):
            if int(r["edition"])<=args.version and (not args.id or r["id"]==args.id):
                applicable[r["id"]]=r
        for k in sorted(applicable):
            row=applicable[k]
            unversioned=row["lifecycle"]=="experimental-unversioned"
            emit([dict(row,requested_opset=args.version,applicability="experimental-unversioned" if unversioned else "documented-schema")])
    elif args.command == "diff":
        emit(changes(edition_rows(rows,args.provider,args.previous,args.module),
                     edition_rows(rows,args.provider,args.current,args.module)))
    elif args.command == "list":
        hits = edition_rows(rows,args.provider,args.edition,args.module)
        emit(r for r in hits if (not args.id or args.id == r["id"])
             and (not args.arch or args.arch in r["architecture"].split("+"))
             and (not args.status or args.status == r["status"])
             and (not args.available or r["status"] in {"delivered","dispatched","linked","abi-listed","documented"}))
    else:
        if args.provider!="windows":
            version(args.version)
        hits = edition_rows(rows,args.provider,args.edition)
        emit(dict(r,requested_version=args.version,documented_interval=at_platform(r,args.version))
             for r in hits if not args.id or r["id"] == args.id)


if __name__ == "__main__":
    try:
        main()
    except (ValueError,OSError,KeyError) as error:
        sys.exit(str(error))
