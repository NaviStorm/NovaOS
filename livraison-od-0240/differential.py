"""Tests originaux MIT ; oracle GNU exécuté, aucun test GNU recopié."""
import itertools,json,os,pathlib,random,subprocess,sys,shutil
root=pathlib.Path(sys.argv[1]);nova=root/'build/od-cargo/release/od'
proof=root/'build/od-tests';proof.mkdir(parents=True,exist_ok=True)
oracle=proof/'oracle'/'od';oracle.parent.mkdir(exist_ok=True);shutil.copy2('/opt/homebrew/bin/god',oracle) if not oracle.exists() else None
assert oracle.read_bytes()==pathlib.Path('/opt/homebrew/bin/god').read_bytes()
seed=2700240;rng=random.Random(seed)
formats=['a','c']+[k+n for k in 'doux' for n in ['1','2','4','8','C','S','I','L']]+['f','f2','f4','f8','fH','fB','fF','fD','fL']
cases=[]
for f in formats:
 for size in [0,1,7,16,17,65]:cases.append((['-t',f],rng.randbytes(size)))
for _ in range(600):
 fs=rng.sample(formats,rng.randrange(1,4));args=['-A'+rng.choice('doxn'),'-w'+str(rng.choice([8,16,24,32,64])),'--endian='+rng.choice(['big','little'])]
 for f in fs:args+=['-t',f+ rng.choice(['','z'])]
 if rng.randrange(2):args+=['-v']
 cases.append((args,rng.randbytes(rng.randrange(150))))
for opt in 'abcdiefilosxDFHILOXBh':cases.append((['-'+opt],bytes(range(256))))
for opt in ['--address-radix=x','--skip-bytes=4','--read-bytes=5','--format=x1','--output-duplicates','--width=32']:
 cases.append(([opt],bytes(range(64))))
for args in [['-S'],['-S4'],['--strings=4'],['--traditional','+2','+40'],['+2'],['-j0x10','-N2K'],['-Aq'],['-w0'],['-t','f16'],['-t','f1'],['-t','x3'],['-t',''],['--unknown'],['-t'],['-S0']]:
 cases.append((args,b'abcdefgh\0abc\0abcde\0'+bytes(range(256))))
fail=[]
for i,(args,data) in enumerate(cases):
 env=dict(os.environ,LC_ALL='C')
 def run(exe):
  p=subprocess.run(['od']+args,executable=str(exe),input=data,capture_output=True,env=env)
  return (p.returncode,p.stdout,p.stderr)
 a=run(nova);b=run(oracle)
 if a!=b:
  ident=f'case-{i}';(proof/(ident+'.input')).write_bytes(data)
  for side,result in [('nova',a),('gnu',b)]:
   (proof/(ident+'.'+side+'.stdout')).write_bytes(result[1]);(proof/(ident+'.'+side+'.stderr')).write_bytes(result[2])
  fail.append({'id':ident,'args':args,'nova_status':a[0],'gnu_status':b[0]})
report={'seed':seed,'cases':len(cases),'failures':fail}
(proof/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(f"{len(cases)} comparaisons ; {len(fail)} divergences ; {proof}")
sys.exit(bool(fail))
