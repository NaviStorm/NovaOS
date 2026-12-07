"""Matrice explicite des options/combinaisons et des octets sous plusieurs locales."""
from paths import ROOT,BUILD
from exclusive import exclusive
import hashlib,json,os,shutil,subprocess,time
with exclusive('Options et locales complémentaires OD'):
    out=BUILD/('od-options-'+str(time.time_ns()));out.mkdir()
    nova=BUILD/'od-cargo/release/od';gnu=out/'oracle'/'od';gnu.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',gnu)
    data=bytes(range(256))+"é π 漢 🙂\0\n".encode()+b'abc\xffdef\0'
    cases=[]
    aliases='aBbcDdeFfHhIiLlosOXx'
    for opt in aliases:
        cases += [(['-'+opt],data,'C'),(['-'+opt,'-w3','--endian=big','-N17'],data,'C'),(['-'+opt+'?'],b'','C')]
    cases += [(['-'+aliases,'-An','-w16','-N17'],data,'C')]
    values={'address-radix':'x','skip-bytes':'1','read-bytes':'17','format':'x1z','strings':'2','width':'24','endian':'big'}
    for opt,value in values.items():
        cases += [(['--'+opt+'='+value],data,'C'),(['--'+opt+'=?'],data,'C')]
        if opt not in ['width','strings']:cases.append((['--'+opt,value],data,'C'))
    for opt in ['output-duplicates','traditional','help','version']:
        cases.append((['--'+opt+'=1'],data,'C'))
    cases += [(['--output-duplicates','--format=x1','--width=16','--read-bytes=17'],data,'C'),(['--traditional','-An','-tx1','+1','+20'],data,'C')]
    available=subprocess.check_output(['locale','-a'],text=True).splitlines()
    for locale in ['C','en_US.UTF-8','fr_FR.UTF-8','fr_FR.ISO8859-1']:
        if locale not in available and locale!='C':continue
        for opts in [['-ac'],['-An','-tx1z'],['-An','-S2'],['-An','-tc','-w1'],['-An','-tc','-w3'],['-An','-tc','-w7'],['-t','a','-t','c','-t','fD','-t','x1z']]:cases.append((opts,data,locale))
    rows=[]
    for i,(args,payload,locale) in enumerate(cases):
        pair=[]
        for name,binary in [('nova',nova),('gnu',gnu)]:
            p=subprocess.run(['od',*args],executable=binary,input=payload,capture_output=True,env=dict(os.environ,LC_ALL=locale),timeout=10)
            pair.append((p.returncode,p.stdout,p.stderr))
        ok=pair[0]==pair[1];row=dict(id=i,args=args,locale=locale,input_sha256=hashlib.sha256(payload).hexdigest(),pass_=ok)
        if not ok:
            (out/(str(i)+'.input')).write_bytes(payload)
            for name,p in zip(['nova','gnu'],pair):
                (out/(str(i)+'.'+name+'.stdout')).write_bytes(p[1]);(out/(str(i)+'.'+name+'.stderr')).write_bytes(p[2])
            row['statuses']=[p[0]for p in pair]
        rows.append(row)
    report=dict(binary_sha256=hashlib.sha256(nova.read_bytes()).hexdigest(),oracle_sha256=hashlib.sha256(gnu.read_bytes()).hexdigest(),tests=rows,failures=sum(not t['pass_']for t in rows))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(rows),'options/locales ;',report['failures'],'échecs ;',out,flush=True)
    raise SystemExit(bool(report['failures']))
