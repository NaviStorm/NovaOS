"""Extrait et rapproche les signatures du SDK TCP v1 et le contrat IPC versionné."""
import argparse
import re
import tomllib
from collecte import BASE, ROOT, FIELDS, csv_bytes, read_csv
from udp_natif import preserve_edition, row as network_row

SOURCES={
    "rust":"novaOS/libs/nova-system/src/tcp.rs",
    "c":"novaOS/libs/nova-system/include/nova_tcp_v1.h",
    "cpp":"novaOS/libs/nova-system/include/nova_tcp_v1.hpp",
    "ipc":"novaOS/abi/tcp.rs",
}
PATTERNS={
    "rust":r"^    pub fn (\w+)\([^{}]*?\) -> [^{}]+?(?= \{)",
    "c":r"^uint64_t nova_tcp_v1_(\w+)\([^;]+\);",
    "cpp":r"^    uint64_t (\w+)\([^{}]*?\)(?=\s*\{)",
    "ipc":r"^pub const ([A-Z]+): u8 = \d+;",
}
def observations():
    registry={r["id"]:r for r in read_csv(BASE.parent/"registre.csv")}
    expected={k for k in registry if k.startswith("network.tcp-")}
    ipc=tomllib.loads((ROOT/"novaOS/abi/services.toml").read_text())["flux_tcp"]["api"]
    rows=[]
    for lang,path in SOURCES.items():
        found=[]
        for m in re.finditer(PATTERNS[lang],(ROOT/path).read_text(),re.M):
            name=m[1]
            op=ipc[name].split("::")[1] if lang=="ipc" else ("new" if name=="init" else name)
            stem={"rust":"nova.sdk.rust.tcp::Session::","c":"nova.sdk.c.nova_tcp_v1_","cpp":"nova.sdk.cpp.nova::tcp::session::","ipc":"nova.ipc.flux_tcp."}[lang]
            row=network_row(path,stem+name,"flux_tcp" if lang=="ipc" else "nova-system/tcp-"+lang,
                            {"rust":"method","c":"function","cpp":"method","ipc":"message"}[lang],
                            m[0],op,registry,protocol="tcp")
            found.append(row["native_ids"]);rows.append(row)
        module=expected-({"network.tcp-new"} if lang=="ipc" else set())
        if set(found)!=module or len(found)!=len(module):raise ValueError(f"{lang}: {sorted(module^set(found))}")
    return sorted(rows,key=lambda r:r["id"])
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("mode",choices=("build","verify"));args=cli.parse_args()
    entries=preserve_edition(observations(),"tcp-v1.csv","396b6ae51be8f6557d9b080a284404fd081cbac6")
    data=csv_bytes(FIELDS,entries);path=BASE/"tcp-v1.csv"
    if args.mode=="build":path.write_bytes(data)
    elif path.read_bytes()!=data:raise SystemExit("Observations TCP périmées")
    print(f"{len(observations())} signatures et messages TCP v1")
