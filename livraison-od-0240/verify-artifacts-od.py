"""Contrôles publics des trois exécutables et des paquets, sans accès au signataire."""
from paths import ROOT,BUILD
import hashlib,json,pathlib,struct,subprocess
D=ROOT/'livraison-od-0240';identities=json.loads((D/'identite-paquets.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for item in identities['packages']:
 arch=item['architecture'];elf=pathlib.Path(item['elf_path']);packet=pathlib.Path(item['packet_path']);folder=packet.parent
 raw=elf.read_bytes();assert raw[:6]==b'\x7fELF\x02\x01'
 assert struct.unpack_from('<H',raw,18)[0]==({'aarch64':183,'x86_64':62}[arch])
 offset=struct.unpack_from('<Q',raw,32)[0];size,count=struct.unpack_from('<HH',raw,54)
 headers=[struct.unpack_from('<IIQQQQQQ',raw,offset+i*size)for i in range(count)]
 assert not any(h[0]in(2,3)for h in headers) and not any(h[0]==1 and h[1]&3==3 for h in headers)
 assert sha(elf)==item['elf_sha256'] and sha(packet)==item['packet_sha256']
 manifest=folder/(arch+'.manifest');signature=folder/(arch+'.signature');public=folder/'distribution.spki'
 assert sha(public)==identities['authority_spki_sha256']
 assert sha(manifest)==item['manifest_sha256'] and sha(signature)==item['signature_sha256']
 assert packet.read_bytes()==struct.pack('<I',manifest.stat().st_size)+manifest.read_bytes()+signature.read_bytes()+raw
 p=subprocess.run(['/opt/homebrew/bin/openssl','pkeyutl','-verify','-rawin','-pubin','-inkey',str(public),'-keyform','DER','-in',str(manifest),'-sigfile',str(signature)],capture_output=True,check=True)
 stamp=json.loads(elf.with_suffix('.build.json').read_text());assert stamp['binary_sha256']==sha(elf)
 assert all(sha(ROOT/name)==h for name,h in stamp['sources'].items())
 rows.append(dict(architecture=arch,elf_sha256=sha(elf),packet_sha256=sha(packet),signature_verified=True,payload_is_exact_elf=True,static_elf=True,no_wx=True,rebuild_source_commit=stamp['source_commit'],rebuild_record_sha256=sha(elf.with_suffix('.build.json')),original_signing_source_commit=item['source_commit']))
host=BUILD/'od-cargo/release/od';kind=subprocess.check_output(['file',host],text=True).strip();assert 'Mach-O 64-bit executable arm64'in kind
stamp=json.loads(host.with_suffix('.build.json').read_text());assert stamp['binary_sha256']==sha(host) and all(sha(ROOT/n)==h for n,h in stamp['sources'].items())
result=dict(macho_sha256=sha(host),macho_kind=kind,host_build_sha256=sha(host.with_suffix('.build.json')),native=rows,authority_spki_sha256=identities['authority_spki_sha256'])
(D/'verification-binaires.json').write_text(json.dumps(result,indent=2)+'\n')
print('Mach-O ARM64, deux ELF statiques et deux signatures publiques vérifiés')
