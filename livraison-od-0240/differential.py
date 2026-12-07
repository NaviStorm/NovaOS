"""Tests originaux MIT ; oracle GNU exécuté, aucun test GNU recopié."""
from paths import BUILD, ARCHIVES, HISTORICAL
import itertools,json,os,pathlib,random,subprocess,sys,shutil,time,hashlib,struct
root=pathlib.Path(sys.argv[1]);nova=BUILD/'od-cargo/release/od'
proof=BUILD/('od-tests-'+str(time.time_ns()));proof.mkdir(parents=True,exist_ok=True)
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
for args in [['--endian','big','-tx2'],['-Axjunk'],['-S0'],['--strings'],['--format','x1z'],['-v','-w8'],['-S3','-N5'],['-N0'],['-j1','-N0'],['--traditional','+2','+40']]:
 for data in [b'',b'abc\0def\0',bytes(257),bytes(range(255))]:cases.append((args,data))
(proof/'first.bin').write_bytes(bytes(range(7)))
(proof/'second.bin').write_bytes(bytes(range(7,35)))
for args in [[str(proof/'first.bin'),str(proof/'second.bin')],[str(proof/'absent')],[str(proof/'absent'),str(proof/'first.bin')],['-N0',str(proof/'absent')],['-j9','-N5',str(proof/'first.bin'),str(proof/'second.bin')]]:cases.append((args,b''))
for bad in ['fC','fS','fI','dF','uH','oB','xD','x2147483648']:cases.append((['-t',bad],b''))
cases.append((['--format='],bytes(range(20))))
half=b''.join(struct.pack('<H',i) for i in range(65536))
for fmt in ['fH','fB']:
 for endian in ['little','big']:cases.append((['-An','-t',fmt,'--endian='+endian],half))
for fmt,size,exp,mantissa in [('fF',4,8,23),('fD',8,11,52),('fL',8,11,52)]:
 sign=1<<(size*8-1);infinity=((1<<exp)-1)<<mantissa
 patterns=[0,sign,1,sign|1,(1<<mantissa)-1,1<<mantissa,infinity-1,sign|(infinity-1),infinity,sign|infinity,infinity|1,infinity|(1<<(mantissa-1)),sign|infinity|1]
 for endian in ['little','big']:cases.append((['-t',fmt,'--endian='+endian],b''.join(n.to_bytes(size,endian) for n in patterns)))
for fmt in ['fF','fD']:cases.append((['-An','-t',fmt],rng.randbytes(262144)))
for fmt in formats:
 for count in [16,32,33,257]:cases.append((['-t',fmt],bytes(count)))
cases.append((['-j1','/dev/null'],b''))
for args in [['--skip-bytes=bad'],['--read-bytes=-1'],['--strings='],['--width='],['--traditional=1'],['--endian=wrong'],['--s'],['--format'],['--read-bytes'],['--width=3'],['--read-bytes=1KbadB'],['-j9223372036854775808']]:cases.append((args,b'abc\0'))
for args in [['--endian='],['-N-0'],['-NK'],['-w3K'],['--skip-bytes'],['-S9223372036854775807'],['-N184467440737095516160Kbad'],['-tf1','-tx3']]:cases.append((args,b''))
for arg in ['2\t','z\n',"a'b",'3\\x','é']:cases.append((['-j',arg],b''))
for opt in ['-j','-N','-S','--skip-bytes=','--read-bytes=','--strings=']:
 for value in ['0','+0','-0',' 0','09','0x','0X2','b','K','1kB','1KiB','1m','1MB','1e','0Q','1Q','9223372036854775807','9223372036854775808']:
  cases.append(([opt+value],b'abcd\0'))
for operands in [['++0'],['+-0'],['+ 0'],['--','-0'],['+2.'],['+0x2'],['--traditional','+0','+20'],['--traditional','+0','+20','+30'],['-','7'*31],['-','9'*31+'.']]:cases.append((operands,b'abcdef'))
for fmt in ['a','c','x1','cz']:
 cases.append((['-An','-w65539','-t'+fmt],b'Z'))
for args in [['-j9223372036854775807','-N1'],['--traditional','foo','bar']]:cases.append((args,b''))
for args in [['-w3','/absent-od-fixture'],['-w3','-j99'],['-S2','-tx1'],['-tx1','-S2'],['-tf1','--unknown'],['-tf1','-Aq'],['-N0','-w3'],['--','a=b'],['--','a:b'],['--','a\tb']]:cases.append((args,b'abc'))
for radix in ['n','o','x','d']:
 for label in ['20','9223372036854775807.']:
  cases.append((['-A'+radix,'--traditional','+0','+'+label],b'a'))
  cases.append((['-A'+radix,'--traditional','-tx1','-tc','+0','+'+label],b'a'))
for args in [['-w9223372036854775806','/absent-od-fixture'],['-w9223372036854775806'],['-S9223372036854775806']]:cases.append((args,b'abc'))
with (proof/'sparse.bin').open('wb') as f:
 f.seek(0x1000000);f.write(b'abc')
for radix in 'doxn':cases.append((['-A'+radix,'-j0x1000000','-tx1','-tc',str(proof/'sparse.bin')],b''))
# Mélanges négatifs reproductibles : aucune correction des sorties attendues.
negative_rng=random.Random(seed+1)
option_pool=['-v','-ab','-j','-N','-S','-w','-t','-A','--endian','--traditional','--','-','-q','--format=','--strings=0','--width=3','--skip-bytes=1','-tf1','+0','+20','x1','big','0','2','-0']
for _ in range(300):
 cases.append(([negative_rng.choice(option_pool) for _ in range(negative_rng.randrange(1,7))],b'abc\0def\0'))
fail=[];observed=[]
for i,(args,data) in enumerate(cases):
 env=dict(os.environ,LC_ALL='C')
 def run(exe):
  p=subprocess.run(['od']+args,executable=str(exe),input=data,capture_output=True,env=env)
  return (p.returncode,p.stdout,p.stderr)
 a=run(nova);b=run(oracle)
 observed.append({'id':f'case-{i}','args':args,'input_sha256':hashlib.sha256(data).hexdigest(),'input_bytes':len(data),'pass':a==b,'nova':{'status':a[0],'stdout_sha256':hashlib.sha256(a[1]).hexdigest(),'stderr_sha256':hashlib.sha256(a[2]).hexdigest()},'gnu':{'status':b[0],'stdout_sha256':hashlib.sha256(b[1]).hexdigest(),'stderr_sha256':hashlib.sha256(b[2]).hexdigest()}})
 if a!=b:
  ident=f'case-{i}';(proof/(ident+'.input')).write_bytes(data)
  for side,result in [('nova',a),('gnu',b)]:
   (proof/(ident+'.'+side+'.stdout')).write_bytes(result[1]);(proof/(ident+'.'+side+'.stderr')).write_bytes(result[2])
  fail.append({'id':ident,'args':args,'nova_status':a[0],'gnu_status':b[0]})
report={'test_script_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'oracle_sha256':hashlib.sha256(oracle.read_bytes()).hexdigest(),'binary_sha256':hashlib.sha256(nova.read_bytes()).hexdigest(),'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'working_tree':subprocess.check_output(['git','status','--short'],cwd=root,text=True),'seed':seed,'cases':len(cases),'negative_seed':seed+1,'observations':observed,'failures':fail}
(proof/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(f"{len(cases)} comparaisons ; {len(fail)} divergences ; {proof}")
sys.exit(bool(fail))
