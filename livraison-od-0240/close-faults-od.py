"""Erreurs différées de fermeture : stdin, stdout et fichier effectivement lu."""
from paths import ROOT,BUILD
from exclusive import exclusive
import hashlib,json,os,shutil,subprocess,time
with exclusive('Fermetures fautives OD'):
    out=BUILD/('od-close-faults-'+str(time.time_ns()));out.mkdir()
    library=out/'close-fault.dylib'
    subprocess.run(['cc','-dynamiclib','-O2',ROOT/'livraison-od-0240/io-close-fault.c','-o',library],check=True)
    oracle=out/'oracle'/'od';oracle.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',oracle)
    data=b'abcdefghijklmnop';source=out/'input';source.write_bytes(data);large=out/'large';large.write_bytes(data*4096);rows=[]
    nova=BUILD/'od-cargo/release/od'
    for mode in ['stdout','stderr','stdin','file','skipped-file','skipped-last']:
        pair=[]
        for name,binary in [('nova',nova),('gnu',oracle)]:
            trace=out/(mode+'-'+name+'.trace')
            env=dict(os.environ,LC_ALL='C',DYLD_INSERT_LIBRARIES=str(library),OD_TEST_CLOSE_MODE=mode,OD_TEST_CLOSE_TRACE=str(trace))
            if mode in ('skipped-file','skipped-last'):env['OD_TEST_CLOSE_FILE']=str(large)
            args=['-An','-tx1','-j65537',str(large),str(source)] if mode in ('skipped-file','skipped-last') else ['-An','-tx1',*([source]if mode=='file'else[])]
            if mode=='skipped-last':args.pop()
            p=subprocess.run([binary,*args],input=data,capture_output=True,env=env,timeout=10)
            count=int(trace.read_text()) if trace.exists() else -1
            (out/(mode+'-'+name+'.stdout')).write_bytes(p.stdout);(out/(mode+'-'+name+'.stderr')).write_bytes(p.stderr)
            pair.append(dict(status=p.returncode,stdout=p.stdout.hex(),stderr=p.stderr.hex(),failures_injected=count))
        # L'absence de close explicite dans Nova est un résultat, pas une injection réussie.
        assert pair[1]['failures_injected']==1,('injection GNU inactive',mode,pair[1]['failures_injected'])
        ok=all(pair[0][key]==pair[1][key]for key in ['status','stdout','stderr'])
        rows.append(dict(mode=mode,pass_=ok,nova=pair[0],gnu=pair[1]))
    report=dict(binary_sha256=hashlib.sha256(nova.read_bytes()).hexdigest(),oracle_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),injection_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),tests=rows,failures=sum(not t['pass_']for t in rows))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(rows),'fermetures ;',report['failures'],'échecs ;',out,flush=True)
    raise SystemExit(bool(report['failures']))
