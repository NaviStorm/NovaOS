"""Read public interface facts. Keep vendor prose and implementations outside Git."""
from versions import fingerprint
import json
from dataclasses import dataclass, field
from html import unescape
import re
import shlex
from xml.etree import ElementTree as ET


def plain(text):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", text)).split())


@dataclass
class Inventory:
    # expected names and extracted facts are populated from separate surfaces.
    expected: set = field(default_factory=set)
    facts: dict = field(default_factory=dict)

    def add(self, name, declaration, kind="function", **extra):
        if not name or not declaration:
            raise ValueError("empty declaration")
        fact = dict(symbol=name, declaration=declaration, kind=kind, **extra)
        if name in self.facts and fact != self.facts[name]:
            raise ValueError(f"conflicting declarations for {name}")
        self.facts[name] = fact


def normative(html):
    """Exclude rationale, examples and change history from XBD declarations."""
    body = re.split(r"DESCRIPTION</h4>", html, flags=re.I)[-1]
    return re.split(r"(?:APPLICATION USAGE|RATIONALE|FUTURE DIRECTIONS|CHANGE HISTORY)</h4>", body,
                    maxsplit=1, flags=re.I)[0]


def posix(html, index):
    names = set(re.findall(r'<i>(\w+)</i>\(\)</a>', index, re.I))
    out = Inventory()
    # The cross-reference label can differ from the basename of a grouped page.
    out.expected = names & set(re.findall(r'functions/[^"]+"[^>]*>\s*<i>(\w+)</i>\(\)</a>', html, re.I))
    body = normative(html)
    # Preserve option boundaries even where markup encloses a complete <pre>.
    marker = re.compile(r'<sup>\s*\[(.*?)\]</sup>\s*<img[^>]+opt-start\.gif[^>]*>|'
                        r'<img[^>]+opt-end\.gif[^>]*>|<pre[^>]*>|</pre>', re.I | re.S)
    option, stack, pre = "", [], False
    start = 0

    def declarations(block):
        text = unescape(re.sub(r"<[^>]+>", "", block))
        for proto in text.split(";")[:-1]:
            proto = " ".join(proto.split())
            match = re.match(r"^(?:[A-Za-z_]\w*[\s*]+)+([A-Za-z_]\w*)\s*\(", proto)
            if match and match[1] in names:
                out.add(match[1], proto + ";", availability=option or "header")
            else:
                # Functions returning pointers to functions (signal, bsd_signal).
                match = re.match(r"^\w+\s*\(\s*\*\s*(\w+)\s*\(", proto)
                if match and match[1] in names:
                    out.add(match[1], proto + ";", availability=option or "header")

    for m in marker.finditer(body):
        if pre:
            declarations(body[start:m.start()])
        tag = m[0].lower()
        if "opt-start" in tag:
            stack.append(option)
            option = " & ".join(filter(None, [option, plain(m[1])]))
        elif "opt-end" in tag:
            option = stack.pop() if stack else ""
        else:
            pre = tag.startswith("<pre")
        start = m.end()
    return out


def win32(projection, tree, header):
    out = Inventory()
    if tree["truncated"]:
        raise ValueError("truncated Learn directory")
    prefix = "nf-" + header + "-"
    slugs = {e["path"][len(prefix):-3] for e in tree["tree"]
             if e["type"] == "blob" and e["path"].startswith(prefix) and e["path"].endswith(".md")}
    attrs = []
    for line in projection.splitlines():
        if line.startswith("#["):
            attrs.append(line)
            continue
        m = re.fullmatch(r'windows_targets::link!\("([^"]+)" "([^"]+)" fn (\w+)(.*)\);', line)
        if m and m[3].lower() in slugs:
            name = m[3]
            out.add(name, f'extern "{m[2]}" fn {name}{m[4]}', availability="; ".join(attrs+[m[1]]),
                    locator=prefix+name.lower(), lifecycle="deprecated" if any("deprecated" in a for a in attrs) else "")
        attrs = []
    matched = {name.lower(): name for name in out.facts}
    out.expected = {matched.get(slug, slug) for slug in slugs}
    return out


def registry(xml, feature, api):
    root = ET.fromstring(xml)
    out = Inventory()
    feat = next(f for f in root.findall("feature") if f.get("name") == feature)
    for group in feat.findall("require"):
        if group.get("api", api) == api:
            for e in group:
                if e.tag in ("command", "enum", "type") and e.get("api", api) == api:
                    out.expected.add(e.attrib["name"])
    for node in root.findall("commands/command"):
        name = node.findtext("proto/name") or node.get("name")
        if name not in out.expected or node.get("api", api) != api:
            continue
        if node.get("alias"):
            out.add(name, "alias " + node.attrib["alias"], availability=feature)
        else:
            params = [" ".join("".join(p.itertext()).split()) for p in node.findall("param")
                      if p.get("api", api) == api]
            signature = " ".join("".join(node.find("proto").itertext()).split())
            out.add(name, signature+"("+", ".join(params)+")", availability=feature,
                    limits=";".join(v for v in (node.get("successcodes"), node.get("errorcodes")) if v))
    for group in feat.findall("require"):
        if group.get("api",api) != api:
            continue
        for e in group.findall("enum"):
            name=e.get("name")
            if name not in out.expected or e.get("api",api)!=api:
                continue
            value=e.get("value") or e.get("alias")
            if value is None and "bitpos" in e.attrib:
                value="1 << "+e.attrib["bitpos"]
            if value is None and "offset" in e.attrib and "extnumber" in e.attrib:
                number=1_000_000_000 + 1000*(int(e.attrib["extnumber"])-1) + int(e.attrib["offset"])
                value=str(-number if e.get("dir")=="-" else number)
            if value is not None:
                out.add(name,value,"constant",availability=feature)
    for e in root.findall("enums/enum"):
        name = e.get("name")
        if name in out.expected and e.get("api", api)==api:
            value = e.get("value") or e.get("alias")
            if value is None and "bitpos" in e.attrib:
                value = "1 << " + e.attrib["bitpos"]
            if value:
                out.add(name, value, "constant", availability=feature)
    for e in root.findall("types/type"):
        name = e.get("name") or e.findtext("name")
        if name not in out.expected or e.get("api", api) != api:
            continue
        # Store member declarations as data, never comments or definition bodies.
        members = []
        for m in e.findall("member"):
            if m.get("api", api) != api:
                continue
            pieces = [m.text or ""]
            for child in m:
                if child.tag != "comment":
                    pieces.extend([child.text or "", child.tail or ""])
            members.append(" ".join("".join(pieces).split()))
        category = e.get("category")
        if members:
            signature = f"{category} {name} {{ " + "; ".join(members) + "; }"
        elif category in ("basetype", "funcpointer", "handle", "bitmask"):
            signature = " ".join("".join(e.itertext()).split())
        else:
            signature = (category or "referenced type")+" "+name
        out.add(name, signature, "type", availability=feature)
    return out


def linux_page(text):
    out = Inventory()
    name = re.search(r"(?ms)^\.SH NAME\n(.*?)(?:\\-|\\\(em| — )", text)
    if not name:
        return out
    out.expected = set(re.findall(r"\b[a-z_][a-z_0-9]*\b", name[1]))
    match = re.search(r"(?ms)^\.SH SYNOPSIS\n(.*?)(?=^\.SH |\Z)", text)
    if not match:
        return out
    buf = ""
    for line in match[1].replace("\\\n","").splitlines():
        m = re.match(r"^\.(B|BI)\s+(.+)", line)
        if not m:
            if line.startswith((".P", ".fi")):
                buf = ""
            continue
        payload = m[2]
        if m[1] == "BI":
            try:
                payload = "".join(shlex.split(payload, posix=True))
            except ValueError:
                buf = ""
                continue
        if "#" in payload:
            continue
        buf += " "+payload
        if ";" not in payload:
            continue
        for sig in buf.split(";")[:-1]:
            sig = " ".join(sig.split()).replace(r"\[aq]", "'")
            func = re.search(r"\b(\w+)\s*\(", sig)
            if func and func[1] in out.expected:
                if func[1] == "pipe" and sig.startswith("struct fd_pair"):
                    # The manual explicitly restricts this raw variant to other ISAs.
                    if func[1] in out.facts:
                        out.facts[func[1]]["limits"] = "fd_pair pipe(void): Alpha, IA-64, MIPS, SuperH, SPARC/SPARC64 only"
                else:
                    out.add(func[1], sig+";", availability="Linux man-pages; see feature-test macros in page")
        buf = ""
    return out


def docc(data, key):
    out = Inventory()
    meta = data["metadata"]
    decls = [d for group in data.get("primaryContentSections", []) if group["kind"] == "declarations"
             for d in group["declarations"] if "macOS" in d.get("platforms", [])]
    platform = next((p for p in meta.get("platforms", []) if p["name"]=="macOS"), None)
    if not decls or platform is None:
        return out
    sig = " | ".join("".join(t["text"] for t in d["tokens"]) for d in decls)
    kind = {"func":"function","method":"method","class":"type","protocol":"protocol"}.get(meta.get("symbolKind"),"binding")
    out.add(key, sig, kind, introduced=platform.get("introducedAt",""), deprecated=platform.get("deprecatedAt",""),
            removed=platform.get("obsoletedAt",""), lifecycle="deprecated" if platform.get("deprecated") else "",
            availability="macOS; "+",".join(sorted({lang for d in decls for lang in d["languages"]})),
            behavior_digest=fingerprint(json.dumps(data.get("abstract", []),sort_keys=True)) if data.get("abstract") else "",
            locator=data["identifier"]["url"])
    return out
