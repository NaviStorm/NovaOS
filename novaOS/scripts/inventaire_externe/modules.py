"""Collectors for independent declarations, operators and public member indexes."""
import re
from html import unescape

from versions import fingerprint
from formats import Inventory, plain


def libc_functions(header):
    """Read musl's public C prototypes, retaining preprocessor constraints."""
    facts, conditions, pending = {}, [], []
    source = re.sub(r"/\*.*?\*/", " ", header, flags=re.S).replace("\\\n", " ")
    for raw in source.splitlines():
        line = raw.strip()
        directive = re.match(r"#\s*(if|ifdef|ifndef|elif|else|endif)\b\s*(.*)", line)
        if directive:
            cmd, expr = directive.groups()
            if cmd in ("if","ifdef","ifndef"):
                conditions.append([cmd+" "+expr])
            elif cmd in ("elif","else") and conditions:
                conditions[-1].append(cmd+" "+expr)
            elif conditions:
                conditions.pop()
            pending.clear()
            continue
        if not line or line.startswith(("#", "extern \"C\"", "}", "typedef", "struct {")):
            pending.clear()
            continue
        pending.append(line)
        if ";" not in line and "{" not in line:
            continue
        sig = " ".join(" ".join(pending).split())
        pending.clear()
        m = re.match(r"^(?:[A-Za-z_]\w*[\s*]+)+(\w+)\s*\(", sig)
        if not m:
            m = re.match(r"^\w+\s*\(\s*\*\s*(\w+)\s*\(", sig)
        if m and sig.endswith(";") and "{" not in sig:
            guard = " && ".join(" / ".join(frame) for frame in conditions[1:])
            facts[m[1]] = (sig, guard)
    return facts


def onnx(text):
    out = Inventory()
    # Only the main ai.onnx operator domain. Other domains have separate indexes.
    table = text.split("### ai.onnx (default)",1)[1].split("\n### ",1)[0]
    for name in re.findall(r'^\|<a href="#[^"]+">(\w+)</a>', table, re.M):
        out.expected.add(name)
    pattern = re.compile(r'^### <a name="([^"]+)"></a>.*?$', re.M)
    heads = list(pattern.finditer(text))
    for index, head in enumerate(heads):
        name = head[1]
        if name not in out.expected:
            continue
        end = heads[index+1].start() if index+1 < len(heads) else len(text)
        section = text[head.end():end]
        version = re.search(r"(?:available|deprecated) since version (\d+) of the default ONNX operator set", section)
        if not version:
            continue
        fields = []
        for label in ["Inputs","Outputs","Type Constraints","Attributes"]:
            group = re.search(r"(?ms)^#### "+label+r"\b(.*?)(?=^#### |\Z)", section)
            if group:
                # Only formal fields and types. Never include examples or descriptions.
                terms = [plain(v) for v in re.findall(r"<dt>(.*?)</dt>", group[1], re.S)]
                fields.append(label+"("+", ".join(terms)+")")
        versions = [int(s) for s in re.findall(r'Changelog\.md#'+re.escape(name)+r'-(\d+)',section.split("#### Inputs")[0])]
        deprecated = "(deprecated)" in head[0]
        replacement = re.search(r"Please use (\w+)",section[:300]) if deprecated else None
        out.add(name, " ".join(fields) or "deprecated operator; no current signature supplied", "operator",
                lifecycle="deprecated" if deprecated else "", deprecated=version[1] if deprecated else "",
                replacement="onnx."+replacement[1] if replacement else "",
                availability="ai.onnx opset schema "+version[1],
                limits="previous schema versions: "+",".join(map(str, sorted(set(versions)))),
                behavior_digest=fingerprint(section.split("#### Version",1)[0]), locator=name)
    return out


def qt(text):
    out = Inventory()
    # Summary links and detailed QDoc declarations are independent page sections.
    summary = text.split('<h3 class="fn"',1)[0]
    out.expected = set(re.findall(r'<(?:li|td) class="(?:fn|memItemRight)[^"]*"[^>]*>.*?'
                                  r'<a href="(?:qwidget\.html)?#([^"]+)"',summary,re.S))
    for m in re.finditer(r'<h3 class="fn" id="([^"]+)"[^>]*>(.*?)</h3>',text,re.S):
        anchor, value = m.groups()
        name = re.search(r'<span class="name">([^<]+)</span>',value)
        if not name:
            continue
        kind = "property" if anchor.endswith("-prop") else "type" if anchor.endswith(("-enum","-typedef")) else "method"
        sig = unescape(re.sub(r"<[^>]*>","",value))
        out.add(anchor, " ".join(sig.split()), kind, locator=anchor, availability="Qt Widgets / QWidget")
    return out
