"""Lectures courtes, EINTR et EIO réels : vérifier l'interposition avant comparaison."""
from paths import ROOT, BUILD
from exclusive import exclusive
import hashlib,json,os,shutil,subprocess,time
with exclusive('Injections lecture OD'):
    out=BUILD/('od-read-faults-'+str(time.time_ns()));out.mkdir()
    library=out/'read-fault.dylib'
    subprocess.run(['cc','-dynamiclib','-O2',ROOT/'livraison-od-0240/io-read-fault.c','-o',library],check=True)
    oracle=out/'oracle'/'od';oracle.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',oracle)
    data=bytes(range(256))*16;rows=[]
    for mode,counter in [('short',1),('eintr',2),('fail',3)]:
        pair=[]
        for name,binary in [('nova',BUILD/'od-cargo/release/od'),('gnu',oracle)]:
            trace=out/(mode+'-'+name+'.trace')
            env=dict(os.environ,LC_ALL='C',DYLD_INSERT_LIBRARIES=str(library),OD_TEST_READ_MODE=mode,OD_TEST_READ_TRACE=str(trace))
            p=subprocess.run([binary,'-An','-tx1','-v'],input=data,capture_output=True,env=env,timeout=10)
            counts=[int(n) for n in trace.read_text().split()] if trace.exists() else []
            assert len(counts)==4 and counts[counter]>0,('injection inactive',name,mode,counts)
            (out/(mode+'-'+name+'.stdout')).write_bytes(p.stdout);(out/(mode+'-'+name+'.stderr')).write_bytes(p.stderr)
            pair.append(dict(status=p.returncode,stdout=p.stdout.hex(),stderr=p.stderr.hex(),counters=counts))
        keys=['status','stdout','stderr'];ok=all(pair[0][k]==pair[1][k] for k in keys)
        rows.append(dict(mode=mode,pass_=ok,nova=pair[0],gnu=pair[1]))
    report=dict(binary_sha256=hashlib.sha256((BUILD/'od-cargo/release/od').read_bytes()).hexdigest(),oracle_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),injection_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),tests=rows,failures=sum(not t['pass_'] for t in rows))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(rows),'injections lecture ;',report['failures'],'échecs ;',out,flush=True)
    raise SystemExit(bool(report['failures']))
