"""Empreintes de construction et archive de développement, sans données privées."""
from paths import BUILD, ARCHIVES, HISTORICAL
import hashlib,json,pathlib,sys,tarfile,time,struct,subprocess,os,shutil,shlex
ROOT=pathlib.Path(__file__).resolve().parent.parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sources():
 files=sorted((ROOT/'components/od/src').glob('*.rs'))+[ROOT/'components/od/Cargo.toml',ROOT/'components/od/Cargo.lock']
 files+=list((ROOT/'novaOS/libs/nova-system/src').rglob('*.rs'))+[ROOT/'novaOS/libs/nova-system/Cargo.toml']
 files+=list((ROOT/'components/libraries').rglob('*.rs'))+list((ROOT/'components/exec-client/src').rglob('*.rs'))+[ROOT/'novaOS/abi'/name for name in ['native.rs','bulk_call.rs','files.rs','terminal.rs','file_tx.rs','net_auto.rs','net_config.rs','tcp.rs','udp.rs','generated/terminal.rs']]+[ROOT/'novaOS/user/storage'/name for name in ['runtime.rs','fileapi.rs','client_io.rs','file_transactions.rs']]
 files+=[ROOT/p for p in ['components/Cargo.toml','components/exec-client/Cargo.toml','novaOS/user/heap.rs','novaOS/user/gate.rs','novaOS/user/novafs/service.ld']]
 files += [ROOT/'livraison-od-0240'/name for name in ['man-od.md','man-od.en.md','build-od.sh','build-native-od.sh','paths.sh']]
 return {str(p.relative_to(ROOT)):sha(p) for p in sorted(set(files))}
if sys.argv[1]=='record':
 binary=pathlib.Path(sys.argv[2]);raw=binary.read_bytes()
 # Vérifier les dépendances effectivement déclarées par rustc, pas seulement la liste manuelle.
 declared={str(pathlib.Path(p).resolve().relative_to(ROOT)) for p in shlex.split(binary.with_suffix('.d').read_text().splitlines()[0].partition(': ')[2])}
 assert declared <= sources().keys(),f'Sources de construction non recensées : {sorted(declared-sources().keys())}'
 if raw[:4]==b'\x7fELF':
  phoff=struct.unpack_from('<Q',raw,32)[0];size,count=struct.unpack_from('<HH',raw,54)
  headers=[struct.unpack_from('<IIQQQQQQ',raw,phoff+i*size) for i in range(count)]
  assert not any(h[0] in (2,3) for h in headers),'ELF dynamique inattendu'
  assert not any(h[0]==1 and h[1]&3==3 for h in headers),'segment WX interdit'
 binary.with_suffix('.build.json').write_text(json.dumps({'sources':sources(),'binary_sha256':sha(binary),'rustc':subprocess.check_output([os.environ.get('RUSTC','rustc'),'--version','--verbose'],text=True),'cargo':subprocess.check_output((['rustup','run','stable','cargo'] if os.environ.get('RUSTC') else ['cargo'])+['--version'],text=True).strip(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()},indent=2)+'\n')
else:
 assert sys.argv[1] in ('archive','archive-incomplete')
 from exclusive import exclusive
 with exclusive('archive OD et relecture'):
  binaries=[BUILD/'od-cargo/release/od']+[BUILD/'od-native'/target/'release/od' for target in ['aarch64-unknown-none-softfloat','x86_64-unknown-none']]
  for b in binaries:
   stamp=json.loads(b.with_suffix('.build.json').read_text());assert stamp['sources']==sources() and stamp['binary_sha256']==sha(b),f'Construction périmée : {b}'
  revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
  for name,digest in sources().items():
   committed=subprocess.check_output(['git','show',revision+':'+name],cwd=ROOT)
   assert hashlib.sha256(committed).hexdigest()==digest,f'Source non commitée : {name}'
  reports=sorted((BUILD).glob('od-tests-*/results.json'))
  report=json.loads(reports[-1].read_text());assert report['binary_sha256']==sha(binaries[0])
  if sys.argv[1]=='archive':assert not report['failures']
  io_reports=sorted((BUILD).glob('od-io-*/results.json'));io_report=json.loads(io_reports[-1].read_text());assert io_report['binary_sha256']==sha(binaries[0])
  if sys.argv[1]=='archive':assert not io_report['failures']
  out=ARCHIVES/('od-archive-'+str(time.time_ns()));out.mkdir(parents=True)
  selected=[ROOT/name for name in sources()]+[ROOT/'livraison-od-0240/corpus-native.bin',ROOT/'livraison-od-0240/.gitattributes']
  selected+=list((ROOT/'livraison-od-0240/lab/src').glob('*.rs'))+list((ROOT/'livraison-od-0240/lab').glob('Cargo.*'))
  selected+=list((ROOT/'livraison-od-0240/notices').glob('*'))+[ROOT/'components/LICENSE',ROOT/'novaOS/LICENSE',ROOT/'novaFS/LICENSE']+list((ROOT/'livraison-od-0240').glob('*.json'))+list((ROOT/'livraison-od-0240').glob('*.sha256'))
  selected+=[b.with_suffix('.build.json') for b in binaries]
  selected+=list((ROOT/'livraison-od-0240').glob('*.md'))+list((ROOT/'livraison-od-0240').glob('*.py'))+list((ROOT/'livraison-od-0240').glob('*.sh'))+list((ROOT/'livraison-od-0240').glob('*.c'))+list((ROOT/'livraison-od-0240').glob('*.1'))+list((ROOT/'livraison-od-0240').glob('*.patch'))+binaries+[reports[-1]]
  # Preuves fictives uniquement : jamais oracle GPL, clé privée, ISO ou image P9.
  for pattern in ['od-tests*','od-io-*','od-gnu-read-error-*','od-gnu-strings-*','od-regressions-*','od-read-faults-*','od-options-*','od-close-faults-*','od-signals-*','od-close-last-*','od-man-*']:
   for folder in (BUILD).glob(pattern):selected += [p for p in folder.iterdir() if p.is_file() and p.name != "od"]
  for folder in (BUILD).glob('od-benchmark*'):
   selected += list(folder.glob('*.json')) + list(folder.glob('*.time')) + list(folder.glob('activity-*.txt'))
  for folder in (BUILD).glob('od-qemu-*'):
   if 'fixtures' in folder.name:continue
   selected += list(folder.glob('harness-source.py')) + list(folder.glob('oracles.json')) + list(folder.glob('verification*.json')) + list(folder.glob('interruption-closure.json')) + list(folder.glob('*/results.json')) + list(folder.glob('*/invite.serial')) + list(folder.glob('media-*/*.json'))
  # Les images documentaires finales sont différentes du premier lot partagé.
  for folder in BUILD.glob('docs-*'):
   selected += list(folder.glob('*/*.json')) + list(folder.glob('*/*/result.json')) + list(folder.glob('*/*/serial.log'))
  for folder in BUILD.glob('od-doc-build-*'):
   selected += [p for p in folder.iterdir() if p.is_file() and p.suffix in ('.json','.patch','.log')]
  for folder in BUILD.glob('od-main-*'):
   selected += [p for p in folder.iterdir() if p.is_file() and p.suffix in ('.json','.py')]
   selected += list(folder.glob('*/*.json')) + list(folder.glob('*/serial.log')) + list(folder.glob('*/build.log'))
  for folder in (BUILD).glob('od-qemu-fixtures-*'):
   selected += [p for p in folder.iterdir() if p.is_file() and p.suffix in ('.json','.spki','.pub','.manifest','.signature','.nxp','.rs','.py')]
   selected += list(folder.glob('genesis-*/provenance.json'))
  oracle_sha=sha(pathlib.Path("/opt/homebrew/bin/god"))
  selected=sorted(p for p in set(selected) if sha(p)!=oracle_sha)
  for p in selected:
   assert not any((b"-----BEGIN " + kind + b"PRIVATE KEY-----") in p.read_bytes() for kind in (b"", b"RSA ", b"EC ", b"OPENSSH ", b"ENCRYPTED ")),f"Secret interdit : {p}"
  def archive_name(p):
   return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else 'build/'+str(p.relative_to(BUILD))
  manifest={archive_name(p):sha(p) for p in selected}
  (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
  archive=out/'od-qualification-integration-bloquee.tar.gz'
  with tarfile.open(archive,'w:gz') as tar:
   for p in selected:tar.add(p,arcname=archive_name(p),recursive=False)
   tar.add(out/'manifest.json',arcname='manifest.json')
  extracted=BUILD/('verification-'+out.name);extracted.mkdir()
  with tarfile.open(archive,'r:gz') as tar:tar.extractall(extracted,filter='data')
  reread=json.loads((extracted/'manifest.json').read_text());assert reread==manifest
  for name,digest in reread.items():assert sha(extracted/name)==digest,name
  (out/'archive.sha256').write_text(sha(archive)+'  '+archive.name+'\n')
  assert (out/'archive.sha256').read_text().split()[0]==sha(archive)
  (out/'verification.json').write_text(json.dumps({'state':'incomplet','source_commit':revision,'committed_build_sources':True,'functional_failures':len(report['failures']),'io_failures':io_report['failures'],'files_verified':len(reread),'manifest_sha256':sha(extracted/'manifest.json'),'archive_sha256':sha(archive),'verified_ns':time.time_ns()},indent=2)+'\n')
  shutil.rmtree(extracted)
  assert not extracted.exists()
  print(archive)
