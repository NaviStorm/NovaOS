"""Index an operator-supplied authorised POSIX Issue 8 HTML tree without redistributing it."""
import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit
from corpus import Module,file_hash,key,manifest

URL="https://pubs.opengroup.org/onlinepubs/9799919799/"


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a" and dict(attrs).get("href"):
            self.hrefs.append(dict(attrs)["href"])


def run(root):
    root=root.resolve(strict=True)
    groups=[]
    missing={}
    for section,sub,page,kind in (("functions","functions","functions.html","interface-page"),
                                     ("headers","basedefs","head.html","header-page"),
                                     ("utilities","utilities","utilities.html","utility-page")):
        index=root/"idx"/page
        if not index.is_file():
            missing[section]="missing-official-index"
            continue
        parser=Anchors()
        parser.feed(index.read_text())
        expected=set()
        for href in parser.hrefs:
            u=urlsplit(href)
            if u.scheme or u.netloc or u.path.startswith("/"):
                continue
            target=(index.parent/unquote(u.path)).resolve()
            if target.parent==root/sub and target.suffix==".html":
                expected.add(target)
        if not expected:
            missing[section]="unrecognized-index-layout"
            continue
        mod=Module("POSIX Issue 8","2024",section,"standard",URL+"idx/"+page,file_hash(index))
        gaps=Counter()
        for path in sorted(expected):
            if not path.is_file():
                gaps["missing-linked-page"]+=1
                continue
            label=path.stem
            mod.add(key("posix.page",section,label),label,kind,
                    documentation=URL+sub+"/"+path.name,source_sha256=file_hash(path))
        groups.append(mod.finish(len(expected),gaps))
    if not groups:
        raise ValueError("No authorised and recognisable Issue 8 index")
    manifest("posix-issue8-local",groups,failures=missing,scope="linked normative page names only; XBD macros and options require additional evidence")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    run(p.parse_args().root)
