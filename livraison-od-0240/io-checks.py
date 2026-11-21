"""Recettes originales : fichiers, locales, limites de sortie, documentation."""
import hashlib,json,os,pathlib,resource,shutil,subprocess,sys,time
root=pathlib.Path(sys.argv[1]);proof=root/'build'/('od-io-'+str(time.time_ns()));proof.mkdir()
nova=root/'build/od-cargo/release/od';oracle=proof/'od';shutil.copy2('/opt/homebrew/bin/god',oracle)
assert nova.exists() and oracle.read_bytes()==pathlib.Path('/opt/homebrew/bin/god').read_bytes()
plain=proof/'input';plain.write_bytes(bytes(range(256))*128)
space=proof/'with space';space.write_bytes(b'abc\0')
denied=proof/'denied';denied.write_bytes(b'test');denied.chmod(0)
rows=[]
def compare(args,data=b'',env=None):
 environment=dict(os.environ,LC_ALL='C');environment.update(env or {})
 pair=[]
 for name,exe in [('nova',nova),('gnu',oracle)]:
  p=subprocess.run(['od',*args],executable=exe,input=data,capture_output=True,env=environment,timeout=15)
  pair.append((p.returncode,p.stdout,p.stderr))
 index=len(rows);ok=pair[0]==pair[1]
 rows.append({'args':args,'env':env,'pass':ok,'status':[p[0]for p in pair]})
 if not ok:
  for name,result in zip(['nova','gnu'],pair):
   (proof/f'{index}.{name}.stdout').write_bytes(result[1]);(proof/f'{index}.{name}.stderr').write_bytes(result[2])
try:
 for args in [[str(proof/'missing space')],[str(space)],['-N0',str(denied)],[str(denied)],[str(proof)],['--',str(space)],['-',str(space),'-'],[str(plain),'--address-radix=x']]:compare(args,b'xyz',{'POSIXLY_CORRECT':'1'} if args[-1]=='--address-radix=x' else None)
 locales=subprocess.check_output(['locale','-a'],text=True).splitlines()
 for locale in ['C','en_US.UTF-8','fr_FR.UTF-8']:
  if locale not in locales and locale!='C':rows.append({'locale':locale,'status':'non disponible'});continue
  for args in [['-ac'],['-t','x1z'],['-t','fF'],['-t','fD'],['-Aq']]:compare(args,plain.read_bytes()[:128],{'LC_ALL':locale})
 for tag,fr in [('fr-CA',True),('fr-Zzzz',True),('fr-zzzzz',False),('en',False),('',False)]:
  p=subprocess.run([nova,'--help'],capture_output=True,env=dict(os.environ,LANG=tag,LC_ALL='C'))
  rows.append({'doc_locale':tag,'pass':p.returncode==0 and p.stdout.startswith('Usage :'.encode() if fr else b'Usage:') and not p.stderr})
 for kind in ['file','pipe']:
  observed=[]
  for exe in [nova,oracle]:
   if kind=='file':source=plain.open('rb')
   else:
    read,write=os.pipe();os.write(write,bytes(range(90)));os.close(write);source=os.fdopen(read,'rb',buffering=0)
   with source:
    runs=[subprocess.run(['od','-An','-tx1','-N7'],executable=exe,stdin=source,capture_output=True,env=dict(os.environ,LC_ALL='C'),timeout=15) for _ in range(3)]
    remaining=source.read(12)
   observed.append(([(p.returncode,p.stdout.hex(),p.stderr.hex()) for p in runs],remaining.hex()))
  rows.append({'io':'shared-stdin-'+kind,'pass':observed[0]==observed[1],'observed':observed})
 for mode in ['closed-consumer','file-size-limit']:
  observed=[]
  for name,exe in [('nova',nova),('gnu',oracle)]:
   if mode=='closed-consumer':
    with plain.open('rb') as source:
     p=subprocess.Popen([exe,'-v','-tx1'],stdin=source,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
     p.stdout.close();stderr=p.stderr.read();rc=p.wait(timeout=15);observed.append((rc,stderr))
   else:
    with (proof/(name+'.limited')).open('wb') as output:
     p=subprocess.run([exe,'-v','-tx1',plain],stdout=output,stderr=subprocess.PIPE,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_FSIZE,(1024,1024)),timeout=15)
     observed.append((p.returncode,p.stderr))
  rows.append({'io':mode,'pass':observed[0]==observed[1],'statuses':[x[0]for x in observed]})
finally:denied.chmod(0o600)
report={'binary_sha256':hashlib.sha256(nova.read_bytes()).hexdigest(),'tests':rows,'failures':sum(r.get('pass') is False for r in rows)}
(proof/'results.json').write_text(json.dumps(report,indent=2)+'\n');print('E/S et locales :',len(rows),'observations ;',report['failures'],'échecs ;',proof)
sys.exit(bool(report['failures']))
