"""Inventaire reproductible des dépendances verrouillées et de leurs notices."""
import hashlib,json,pathlib,subprocess,tomllib
root=pathlib.Path(__file__).resolve().parent.parent
out=root/'livraison-od-0240/notices';out.mkdir(exist_ok=True)
registry=pathlib.Path.home()/'.cargo/registry/src'
records=[]
def notice_bytes(p):return ('\n'.join(line.rstrip() for line in p.read_text().splitlines()).rstrip()+'\n').encode()
for relative in ['components/od/Cargo.lock','livraison-od-0240/lab/Cargo.lock']:
 lock=tomllib.loads((root/relative).read_text())
 for package in lock['package']:
  if 'source' not in package:continue
  name,version=package['name'],package['version']
  candidates=list(registry.glob(f'*/{name}-{version}'))
  assert len(candidates)==1,(name,candidates)
  folder=candidates[0];manifest=tomllib.loads((folder/'Cargo.toml').read_text())['package']
  files=[f for f in folder.iterdir() if f.is_file() and f.name.upper().startswith(('LICENSE','COPYING','NOTICE','COPYRIGHT'))]
  if manifest.get('license-file'):files.append(folder/manifest['license-file'])
  if name=='r-efi':files.append(folder/'AUTHORS')
  assert files,(name,'notices absentes')
  notices={}
  for f in set(files):
   dest=out/(name+'-'+version+'-'+f.name);dest.write_bytes(notice_bytes(f));notices[str(dest.relative_to(root))]=hashlib.sha256(dest.read_bytes()).hexdigest()
  records.append(dict(scope=relative,name=name,version=version,license=manifest.get('license'),checksum=package['checksum'],dependencies=package.get('dependencies',[]),notices=notices))
for name in ['components','novaOS','novaFS']:(out/(name+'-LICENSE')).write_bytes(notice_bytes(root/name/'LICENSE'))
for label,command in [('host',['rustc']),('native',['rustup','run','stable','rustc'])]:
 sysroot=pathlib.Path(subprocess.check_output(command+['--print','sysroot'],text=True).strip())
 notices=[sysroot/'share/doc'/folder/'COPYRIGHT-library.html' for folder in ['rust','rustc']]
 notice=next((p for p in notices if p.exists()),None)
 assert notice is not None; (out/('Rust-'+label+'-COPYRIGHT-library.html')).write_bytes(notice_bytes(notice))
(root/'livraison-od-0240/licences-dependances.json').write_text(json.dumps(records,indent=2)+'\n')
print(len(records),'entrées de dépendances et notices conservées')
