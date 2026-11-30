"""Croiser les contrats DHCP/DNS, les déclarations SDK et les opcodes du service."""
import argparse
import re
import tomllib
from collecte import BASE, ROOT, FIELDS, csv_bytes, read_csv
from udp_natif import row

def observations():
    reg={r["id"]:r for r in read_csv(BASE.parent/"registre.csv")}
    protocol=tomllib.loads((ROOT/"novaOS/abi/services.toml").read_text())["reseau_automatique"]
    root="novaOS/libs/nova-system/"
    sources=[
        (root+"src/network.rs","method","nova.sdk.rust.network::Session::","network-rust",
         r"^    pub fn (automatic|resolve)\([^{}]*?\) -> [^{}]+?(?= \{)"),
        (root+"include/nova_net_v1.h","function","nova.sdk.c.nova_dns_v1_","network-c",
         r"^uint64_t nova_dns_v1_(resolve)\([^;]+\);"),
        (root+"include/nova_net_v1.hpp","method","nova.sdk.cpp.nova::network::session::","network-cpp",
         r"^  uint64_t (resolve)\([^{}]*?\)(?= \{)"),
        ("novaOS/"+protocol["source"],"message","nova.ipc.reseau_automatique.","reseau_automatique",
         r"^pub const (\w+): u8 = \d+;"),
    ]
    rows=[]
    for path,kind,prefix,module,pattern in sources:
        for m in re.finditer(pattern,(ROOT/path).read_text(),re.M):
            symbol=m[1]
            if kind=="message" and symbol not in protocol["api"]:continue
            semantic=("resolve" if symbol in ("LOOKUP","NAME_START","NAME_MORE","NAME_END") else symbol.lower())
            rows.append(row(path,prefix+symbol,module,kind,m[0],semantic,reg,"auto"))
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or len(rows)!=4+len(protocol["api"]):raise ValueError("couverture SDK/IPC")
    if {r["native_ids"] for r in rows}!={k for k in reg if k.startswith("network.auto-")}:raise ValueError("registre incomplet")
    return sorted(rows,key=lambda r:r["id"])

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("mode",choices=("build","verify"))
    args=cli.parse_args()
    rows=observations();data=csv_bytes(FIELDS,rows);dest=BASE/"dhcp-dns-v1.csv"
    if args.mode=="build":dest.write_bytes(data)
    elif data!=dest.read_bytes():raise ValueError("catalogue DHCP/DNS périmé")
    print(f"{len(rows)} déclarations et messages DHCP/DNS vérifiés")
