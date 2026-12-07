"""Recettes originales : fichiers, locales, limites de sortie, documentation."""
from paths import BUILD, ARCHIVES, HISTORICAL
import hashlib,json,os,pathlib,resource,shutil,subprocess,sys,time
root=pathlib.Path(sys.argv[1]);proof=BUILD/('od-io-'+str(time.time_ns()));proof.mkdir()
nova=BUILD/'od-cargo/release/od';oracle=proof/'od';shutil.copy2('/opt/homebrew/bin/god',oracle)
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
 for args in [[str(proof/'missing space')],[str(space)],['-N0',str(denied)],[str(denied)],[str(proof)],['--',str(space)],['-j1',str(proof)],['-j1',str(proof/'missing')],['-j1',str(proof),str(plain)],['-',str(space),'-'],[str(plain),'--address-radix=x']]:compare(args,b'xyz',{'POSIXLY_CORRECT':'1'} if args[-1]=='--address-radix=x' else None)
 locales=subprocess.check_output(['locale','-a'],text=True).splitlines()
 for locale in ['C','en_US.UTF-8','fr_FR.UTF-8']:
  if locale not in locales and locale!='C':rows.append({'locale':locale,'status':'non disponible'});continue
  for args in [['-ac'],['-t','x1z'],['-t','fF'],['-t','fD'],['-Aq'],['-j','é'],['-j',"a'b"],['-tf1'],['--endian=wrong'],['--','é'],['--',chr(0xdcff)+'-od'],['-é'],['-Aé'],['-té'],['-j','x’'],['-j','x'+chr(0x85)],['-j',chr(0xdcff)],['-t',chr(0xdcff)],['-A',chr(0xdcff)],['--endian='+chr(0xdcff)],['--'+chr(0xdcff)]]:compare(args,plain.read_bytes()[:128],{'LC_ALL':locale})
 for codepoint in [0x7f,0x85,0x301,0x200b,0x2028,0x202e,0x2066,0xfffd,0xfffe,0xffff,0x1f600]:
  for args in [['-j',chr(codepoint)],['--',chr(codepoint)]]:compare(args,b'',{'LC_ALL':'en_US.UTF-8'})
 for tag,fr in [('fr-CA',True),('fr-Zzzz',True),('fr-zzzzz',False),('en',False),('',False)]:
  p=subprocess.run([nova,'--help'],capture_output=True,env=dict(os.environ,LANG=tag,LC_ALL='C'))
  rows.append({'doc_locale':tag,'pass':p.returncode==0 and p.stdout.startswith('Usage :'.encode() if fr else b'Usage:') and not p.stderr})
 for tag in ['fr','en','fr-CA','fr-zzzzz']:
  p=subprocess.run([nova,'--version'],capture_output=True,env=dict(os.environ,LANG=tag,LC_ALL='C'))
  rows.append({'version_locale':tag,'pass':p.returncode==0 and p.stdout.startswith(b'od (NovaOS) 0.24.0\n') and b'MIT' in p.stdout and b'GNU' not in p.stdout and not p.stderr})
 for option in ['--help','--version']:
  p=subprocess.run([nova,'-tf1',option],capture_output=True,env=dict(os.environ,LANG='en',LC_ALL='C'))
  rows.append({'documentation_prior_error':option,'pass':p.returncode==0 and b'invalid type string' in p.stderr and bool(p.stdout)})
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
 for mode in ['short','fail','eintr']:
  observed=[];injected=[]
  for name,exe in [('nova',nova),('gnu',oracle)]:
   trace=proof/(name+'-'+mode+'.trace')
   env=dict(os.environ,LC_ALL='C',DYLD_INSERT_LIBRARIES=str(BUILD/'od-write-fault.dylib'),OD_TEST_WRITE_MODE=mode,OD_TEST_WRITE_TRACE=str(trace))
   p=subprocess.run(['od','-An','-tx1'],executable=exe,input=bytes(range(256))*4,capture_output=True,env=env,timeout=15)
   stats=[int(x) for x in trace.read_text().split()] if trace.exists() else []
   injected.append(stats)
   observed.append((p.returncode,p.stdout,p.stderr))
   (proof/(name+'-'+mode+'.stdout')).write_bytes(p.stdout);(proof/(name+'-'+mode+'.stderr')).write_bytes(p.stderr)
  active=all(len(x)==3 and x[1]>0 and (mode=='short' or x[2]>0) for x in injected)
  rows.append({'io':'injected-'+mode,'pass':active and observed[0]==observed[1],'injection_active':active,'counters':injected,'statuses':[x[0]for x in observed]})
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
report={'test_script_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'fault_library_sha256':hashlib.sha256((BUILD/'od-write-fault.dylib').read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256(nova.read_bytes()).hexdigest(),'tests':rows,'failures':sum(r.get('pass') is False for r in rows)}
(proof/'results.json').write_text(json.dumps(report,indent=2)+'\n');print('E/S et locales :',len(rows),'observations ;',report['failures'],'échecs ;',proof)
sys.exit(bool(report['failures']))
