"""Rebuild or verify public facts from content-addressed, explicitly supplied inputs."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile
from contextlib import ExitStack
from urllib.parse import urljoin
from urllib.request import urlopen

from node_api import extract as node_api
from versions import fingerprint, linux_history, published_abi, win_minimum
from formats import Inventory, docc, linux_page, posix, registry, win32
from modules import libc_functions, onnx, onnx_changelog, qt

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "novaOS/docs/api-publiques/catalogue"
LOCK = BASE / "collecte.lock.json"
SEED = BASE / "entrees.csv"
FIELDS = ("id provider edition module kind domain declaration availability architecture lifecycle "
          "introduced first_available stabilized deprecated deprecated_date removal_planned removed "
          "replacement limits planned_target native_ids assessment implementation qualification "
          "semantic_profile behavior_digest reference evidence").split()
COVER = "provider edition module basis expected extracted matched missing additional percent".split()
GAPS = "provider edition module symbol status".split()
PREFIX = {"windows":"win", "apple":"mac", "onnx-opset":"onnx"}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_bytes(fields, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def obtain(cache, inputs, fetch):
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    supplied=[]
    for name, spec in inputs.items():
        if Path(name).name != name or not spec["url"].startswith("https://"):
            raise ValueError("invalid input name or URL")
        path = cache / name
        if not path.exists() and fetch and spec.get("acquisition")=="authorized-local-copy":
            supplied.append(name)
            continue
        if not path.exists() and fetch:
            # A failed transfer never replaces an existing file.
            with urlopen(spec["url"], timeout=40) as response:
                if not response.url.startswith("https://"):
                    raise ValueError("insecure redirect")
                data = response.read(spec["bytes"]+1)
            if len(data) != spec["bytes"] or digest(data) != spec["sha256"]:
                raise ValueError(f"{name}: changed upstream bytes; review a new edition")
            with path.open("xb") as stream:
                stream.write(data)
        if path.stat().st_size != spec["bytes"] or digest(path.read_bytes()) != spec["sha256"]:
            raise ValueError(f"{name}: digest mismatch")
    if supplied:
        raise ValueError(f"{len(supplied)} entrées sous conditions à fournir localement selon le verrou (dont {supplied[0]})")


class Inputs:
    def __init__(self, cache, stack):
        self.cache = cache
        self.stack = stack
        self.archives = {}
        self.texts = {}
        self.opsets = {}

    def text(self, name):
        if name not in self.texts:
            self.texts[name] = (self.cache/name).read_text(encoding="utf-8")
        return self.texts[name]

    def member(self, archive, member):
        if archive not in self.archives:
            self.archives[archive] = self.stack.enter_context(tarfile.open(self.cache/archive))
        try:
            entry = self.archives[archive].getmember(member)
        except KeyError:
            return ""
        if not entry.isfile() or entry.size > 2**22:
            raise ValueError(f"unexpected archive member {member}")
        return self.archives[archive].extractfile(entry).read().decode()


def parse(job, src):
    files = job["inputs"]
    style, module = job["format"], job["module"]
    if style == "posix":
        norm = posix(src.text(files[1]), src.text(files[0]))
        sdk = libc_functions(src.member(files[2], f"musl-{job['libc']}/include/{module}"))
        # Two independent publishers. Export factual prototypes from licensed musl.
        out = Inventory(expected=set(norm.facts))
        for name in sorted(out.expected & sdk.keys()):
            signature, guard = sdk[name]
            extra = norm.facts[name]["availability"]
            out.add(name, signature, availability=f"POSIX {extra}; musl {job['libc']}: {guard or 'public header'}")
        return out, "XBD prototypes recognized in XSH index / musl header"
    if style == "linux":
        out = Inventory()
        table = {}
        for line in src.text(files[1]).splitlines():
            cols = line.split()
            if len(cols)>=3 and cols[1] in ("common","64") and cols[0].isdigit():
                table[cols[2]] = cols[0]
        for page in job["pages"]:
            path = f"man-pages-{job['edition']}/man/man2/{page}.2"
            raw = src.member(files[0],path)
            # .so entries point to another manual; honor only a simple in-archive alias.
            alias = re.fullmatch(r"\.so man2/(\w+)\.2\s*",raw)
            if alias:
                path = path.rsplit("/",1)[0]+"/"+alias[1]+".2"
                raw = src.member(files[0],path)
            part = linux_page(raw)
            if not part.expected:
                out.expected.add(page)
            out.expected.update(part.expected)
            for name, fact in part.facts.items():
                if name in out.facts:
                    continue
                fact["locator"] = path
                fact["first_available"] = linux_history(raw, name, part.expected)
                description = raw.partition(".SH DESCRIPTION\n")[2].split("\n.SH ",1)[0]
                fact["behavior_digest"] = fingerprint(description)
                if name in table:
                    fact["limits"] = "; ".join(filter(None, [fact.get("limits"), "Linux v6.12 x86_64 raw syscall number "+table[name]]))
                if name=="create_module" and "Removed in Linux 2.6." in raw:
                    fact.update(lifecycle="removed",removed="2.6")
                out.facts[name] = fact
        return out, "selected man2 NAME / SYNOPSIS"
    if style == "win":
        result = win32(src.text(files[0]),json.loads(src.text(files[1])),job["header"])
        for filename in files[2:]:
            slug = filename.removesuffix(".json").rsplit("-",1)[1]
            name = next(name for name in result.facts if name.lower() == slug)
            result.facts[name]["limits"] = win_minimum(json.loads(src.text(filename)),name)
        return result, "Learn nf pages / windows-sys link declarations"
    if style == "xml":
        return registry(src.text(files[0]),module,job["provider"]), "core feature requirements / registry definitions"
    if style == "node":
        return node_api(src.text(files[0]),json.loads(src.text(files[1])),module),"callable Markdown headings / published API JSON; FS promise module included"
    if style == "node-withdrawal":
        # Link the dated release heading to the exact event PR; parent function remains available.
        edition=job["edition"]
        source=src.text(files[0])
        match=next((b for b in re.split(r"(?m)^## (?=\d{4}-)",source)
                    if re.match(r"\d{4}-\d{2}-\d{2}, Version "+re.escape(edition)+r"\b",b)),None)
        if not match or not any("rmdir" in line.lower() and ("pull/"+job["pr"]+")") in line for line in match.splitlines()):
            raise ValueError("Node.js release notice missing")
        name="rmdir.option.recursive"
        result=Inventory(expected={name})
        result.add(name,"fs.rmdir(path, {recursive: true}, callback)", "option",
                   deprecated="14.14.0",deprecated_date="2020-10-15",removed=edition if edition=="25.0.0" else "",
                   lifecycle="removed" if edition=="25.0.0" else "deprecated",replacement="node.fs.rm",
                   limits=job["event"]+" "+match[:10],availability="node:fs; recursive option only")
        return result,"dated release heading / recorded pull request"
    if style == "opset":
        if files[0] not in src.opsets:
            src.opsets[files[0]]=onnx_changelog(src.text(files[0]))
        return src.opsets[files[0]][job["edition"]], "opset chapter anchors / attributed versioned schemas"
    if style == "onnx":
        return onnx(src.text(files[0])), "operator index / versioned schema details"
    if style == "qt":
        return qt(src.text(files[0])), "QWidget summary anchors / detailed members"
    if style == "apple":
        return docc(json.loads(src.text(files[0])),job["symbol"]), "selected DocC page; module denominator unknown"
    raise ValueError(style)


def summarize(job, result, basis):
    expected, found = result.expected, set(result.facts)
    fixed = {k:job[k] for k in ("provider","edition","module")}
    scoped = job["format"] != "apple"
    matched = len(expected & found)
    top = dict(**fixed, basis=basis, expected=len(expected) if scoped else "",
               extracted=len(found), matched=matched if scoped else "",
               missing=len(expected-found) if scoped else "", additional=len(found-expected) if scoped else "",
               percent=f"{100*matched/len(expected):.2f}" if scoped and expected else "")
    gaps = []
    if scoped:
        for status, symbols in [("expected-only",expected-found),("detail-only",found-expected)]:
            gaps.extend(dict(**fixed,symbol=s,status=status) for s in sorted(symbols))
    return top,gaps


def make_row(job, fact, inputs, seed, mappings):
    row = dict.fromkeys(FIELDS,"")
    provider, module = job["provider"],job["module"]
    name = fact["symbol"]
    prefix = PREFIX.get(provider,provider)
    key = prefix+"."+("QWidget::" if provider=="qt" else "")+name
    if provider=="node":
        key="node."+module+"."+name.removeprefix(module+".")
    review = mappings.get(key) or seed.get(key, {})
    source = inputs[job["inputs"][0]]["url"]
    if provider=="posix":
        source = inputs[job["inputs"][1]]["url"]
    elif provider=="glibc":
        source += "#"+job["member"]
    elif provider=="windows":
        source = "https://learn.microsoft.com/en-us/windows/win32/api/"+job["header"]+"/"+fact["locator"]
    elif provider=="qt":
        source += "#"+fact["locator"]
    elif provider=="apple":
        source = source.replace("/tutorials/data/","/").removesuffix(".json")
    elif provider=="onnx-opset":
        source += "#"+fact["locator"]
    elif provider=="linux":
        source += "#"+fact["locator"]
    row.update({k:v for k,v in fact.items() if k in row})
    row.update(id=key,provider=provider,edition=job["edition"],module=module,domain=job["domain"],
               native_ids=review.get("native_ids","-"),assessment=review.get("assessment","unassessed"),
               implementation="unimplemented",qualification="not-run",
               semantic_profile=review.get("profile", "seed:"+key if key in seed else "unreviewed"),
               reference=source,evidence=" ".join(job["inputs"]))
    return row


def build(cache, config):
    seeds = {r["id"]:r for r in read_csv(SEED)}
    mappings = {}
    for r in read_csv(BASE/"rapprochements.csv"):
        for key in r["symbols"].split():
            if key in mappings:
                raise ValueError("duplicate mapping: "+key)
            mappings[key]=r
    rows,coverage,gaps=[],[],[]
    with ExitStack() as stack:
        src = Inputs(cache,stack)
        for job in config["jobs"]:
            if job["format"] == "glibc":
                documented = {r["id"].split(".",1)[1] for r in rows if
                              (r["provider"],r["edition"]) in {("posix","2024"),("linux","6.12")} and
                              r["lifecycle"] != "removed"}
                if not documented:
                    raise ValueError("glibc requires the reviewed POSIX and Linux name corpus first")
                parsed = Inventory(expected=documented)
                abi = published_abi(src.member(job["inputs"][0], job["member"]),documented)
                for name, versions in sorted(abi.items()):
                    parsed.add(name, json.dumps(sorted(versions),separators=(",",":")), "abi-export",
                               architecture=job["module"], availability="GNU/Linux ELF libc.so.6 ABI list",
                               limits="GLIBC_* are symbol version namespaces")
                basis = "documented names in POSIX XSH join and selected Linux man2 / libc.abilist"
            else:
                parsed,basis = parse(job,src)
            summary,unmatched=summarize(job,parsed,basis)
            coverage.append(summary)
            gaps.extend(unmatched)
            rows.extend(make_row(job, fact, config["inputs"], seeds, mappings) for fact in parsed.facts.values())
        # Edition-wide independent XSH function index. Header-level denominators above
        # cover only recognized prototypes and have a different meaning.
        all_names = set(re.findall(r"<i>(\w+)</i>\(\)</a>",src.text("posix-index.html"),re.I))
        found = {r["id"].removeprefix("posix.") for r in rows if r["provider"]=="posix" and r["edition"]=="2024"}
        scope={"provider":"posix","edition":"2024","module":"@XSH","format":"index"}
        top,missing=summarize(scope,Inventory(all_names,dict.fromkeys(found)),"official XSH function index / joined public headers")
        coverage.append(top)
        gaps.extend(missing)
        # Preserve every documented identity, including macro-like interfaces. The coverage
        # numerator above counts only recovered declarations, independently of name coverage.
        links=dict((name,urljoin(config["inputs"]["posix-index.html"]["url"],href))
                   for href,name in re.findall(r'<a href="([^"]+)"[^>]*><i>(\w+)</i>\(\)</a>',
                                               src.text("posix-index.html"),re.I))
        if set(links)!=all_names:
            raise ValueError("unattributed XSH index entry")
        for name in sorted(all_names-found):
            row=dict.fromkeys(FIELDS,"")
            row.update(id="posix."+name,provider="posix",edition="2024",module="@XSH-index",
                       kind="index-entry",domain="system",availability="XSH index; declaration pending",
                       native_ids="-",assessment="unassessed",implementation="unimplemented",
                       qualification="not-run",semantic_profile="unreviewed",reference=links[name],
                       evidence="posix-index.html")
            rows.append(row)
    sort=lambda r:(r["provider"],r["edition"],r["module"],r.get("id",r.get("symbol","")))
    return {"observations.csv":csv_bytes(FIELDS,sorted(rows,key=sort)),
            "couverture.csv":csv_bytes(COVER,sorted(coverage,key=sort)),
            "ecarts.csv":csv_bytes(GAPS,sorted(gaps,key=sort))}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("fetch","build","verify"))
    cli.add_argument("cache",type=Path)
    args=cli.parse_args()
    config=json.loads(LOCK.read_text())
    obtain(args.cache,config["inputs"],args.mode=="fetch")
    if args.mode=="fetch":
        return
    outputs=build(args.cache,config)
    if args.mode=="verify":
        for name,data in outputs.items():
            if (BASE/name).read_bytes()!=data:
                raise ValueError(f"{name}: rebuild differs")
    else:
        # Finish the whole extraction before publishing any generated result.
        for name,data in outputs.items():
            with tempfile.NamedTemporaryFile(dir=BASE,prefix=".catalogue-",delete=False) as out:
                temp=Path(out.name)
                try:
                    out.write(data)
                    out.flush()
                except BaseException:
                    temp.unlink(missing_ok=True)
                    raise
            try:
                temp.replace(BASE/name)
            finally:
                temp.unlink(missing_ok=True)
    print(" ".join(name+"="+digest(data) for name,data in outputs.items()))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError) as exc:
        sys.exit(str(exc))
