"""Signatures NCFG v1 et opérations IPC reliées aux capacités du registre natif."""
import argparse
import re
from collecte import BASE, ROOT, FIELDS, csv_bytes, read_csv
from udp_natif import row, preserve_edition


def observations():
    reg = {r["id"]: r for r in read_csv(BASE.parent / "registre.csv")}
    sdk = "novaOS/libs/nova-system/"
    groups = (
        (sdk+"src/network.rs", "rust", "method", "nova.sdk.rust.network::Session::",
         r"^    pub fn (from_launch|discover|channels|request)\([^{}]*?\) -> [^{}]+?(?= \{)"),
        (sdk+"include/nova_net_v1.h", "c", "function", "nova.sdk.c.nova_net_v1_",
         r"^uint64_t nova_net_v1_(\w+)\([^;]+\);"),
        (sdk+"include/nova_net_v1.h", "c", "function", "nova.sdk.c.nova_net_v1_",
         r"^static inline \w+ nova_net_v1_(\w+)\([^{}]*?\)(?= \{)"),
        (sdk+"include/nova_net_v1.hpp", "cpp", "method", "nova.sdk.cpp.nova::network::session::",
         r"^  (?:uint64_t |nova_net_v1_session \*)(discover|native_handle|channels|request)\([^{}]*?\)(?: const)?(?= \{)"),
        ("novaOS/abi/net_config.rs", "rust", "method", "nova.sdk.rust.network::Frame::",
         r"^    pub fn (\w+)\([^{}]*?\) -> [^{}]+?(?= \{)"),
        ("novaOS/abi/net_config.rs", "ipc", "message", "nova.ipc.configuration_ip.",
         r"^pub const ([A-Z0-9_]+): u8 = \d+;"),
    )
    aliases={"from_launch":"discover", "interface4":"interface", "interface6":"interface",
             "native_handle":"native-handle",
             **dict.fromkeys(("message","generation","value","new","encode","decode","valid_request"),"frame")}
    result=[]
    for path, lang, kind, prefix, pattern in groups:
        for m in re.finditer(pattern, (ROOT/path).read_text(), re.M):
            key=m[1].lower().replace("_","-")
            meaning=aliases.get(m[1].lower(),key)
            result.append(row(path,prefix+m[1],"configuration_ip" if lang=="ipc" else "nova-system/network-"+lang,
                              kind,m[0],meaning,reg,protocol="config"))
    expected={k for k in reg if k.startswith("network.config-")}
    if {r["native_ids"] for r in result}!=expected or len({r["id"] for r in result})!=len(result):
        raise ValueError("couverture ou unicité du catalogue NCFG")
    return sorted(result,key=lambda r:r["id"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("build","verify"))
    args=cli.parse_args()
    result=preserve_edition(observations(),"configuration-ip-v1.csv","2fa57e6163e54c33b7d4ce8cd44f68442841ae60")
    data=csv_bytes(FIELDS,result)
    path=BASE/"configuration-ip-v1.csv"
    if args.mode=="build":path.write_bytes(data)
    elif path.read_bytes()!=data:raise SystemExit("catalogue NCFG périmé")
    print(f"{len(result)} observations natives NCFG v1 vérifiées")
