"""Empreintes de construction et archive de développement, sans données privées."""
import hashlib,json,pathlib,sys,tarfile,time,struct,subprocess,os
ROOT=pathlib.Path(__file__).resolve().parent.parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sources():
 files=sorted((ROOT/'components/od/src').glob('*.rs'))+[ROOT/'components/od/Cargo.toml',ROOT/'components/od/Cargo.lock']
 return {str(p.relative_to(ROOT)):sha(p) for p in files}
if sys.argv[1]=='record':
 binary=pathlib.Path(sys.argv[2]);raw=binary.read_bytes()
 if raw[:4]==b'\x7fELF':
  phoff=struct.unpack_from('<Q',raw,32)[0];size,count=struct.unpack_from('<HH',raw,54)
  headers=[struct.unpack_from('<IIQQQQQQ',raw,phoff+i*size) for i in range(count)]
  assert not any(h[0] in (2,3) for h in headers),'ELF dynamique inattendu'
  assert not any(h[0]==1 and h[1]&3==3 for h in headers),'segment WX interdit'
 binary.with_suffix('.build.json').write_text(json.dumps({'sources':sources(),'binary_sha256':sha(binary),'rustc':subprocess.check_output([os.environ.get('RUSTC','rustc'),'--version','--verbose'],text=True),'cargo':subprocess.check_output(['cargo','--version'],text=True).strip(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()},indent=2)+'\n')
else:
 binaries=[ROOT/'build/od-cargo/release/od']+[ROOT/'build/od-native'/target/'release/od' for target in ['aarch64-unknown-none-softfloat','x86_64-unknown-none']]
 for b in binaries:
  stamp=json.loads(b.with_suffix('.build.json').read_text());assert stamp['sources']==sources() and stamp['binary_sha256']==sha(b),f'Construction périmée : {b}'
 reports=sorted((ROOT/'build').glob('od-tests-*/results.json'))
 report=json.loads(reports[-1].read_text());assert not report['failures'] and report['binary_sha256']==sha(binaries[0])
 out=ROOT/'build'/('od-archive-'+str(time.time_ns()));out.mkdir()
 selected=list((ROOT/'components/od/src').glob('*.rs'))+[ROOT/'components/od/Cargo.toml',ROOT/'components/od/Cargo.lock']
 selected+=list((ROOT/'livraison-od-0240/lab/src').glob('*.rs'))+list((ROOT/'livraison-od-0240/lab').glob('Cargo.*'))
 selected+=list((ROOT/'livraison-od-0240/notices').glob('*'))+[ROOT/'components/LICENSE']+list((ROOT/'livraison-od-0240').glob('*.json'))+list((ROOT/'livraison-od-0240').glob('*.sha256'))
 selected+=[b.with_suffix('.build.json') for b in binaries]
 selected+=list((ROOT/'livraison-od-0240').glob('*.md'))+list((ROOT/'livraison-od-0240').glob('*.py'))+list((ROOT/'livraison-od-0240').glob('*.sh'))+binaries+[reports[-1]]
 manifest={str(p.relative_to(ROOT)):sha(p) for p in selected}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 archive=out/'od-developpement-incomplet.tar.gz'
 with tarfile.open(archive,'w:gz') as tar:
  for p in selected:tar.add(p,arcname=str(p.relative_to(ROOT)),recursive=False)
  tar.add(out/'manifest.json',arcname='manifest.json')
 extracted=out/'extrait';extracted.mkdir()
 with tarfile.open(archive,'r:gz') as tar:tar.extractall(extracted,filter='data')
 for name,digest in manifest.items():assert sha(extracted/name)==digest,name
 (out/'archive.sha256').write_text(sha(archive)+'  '+archive.name+'\n')
 print(archive)
