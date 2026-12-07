"""SIGPIPE hérité ignoré ou bloqué : statut et diagnostic sans consommateur."""
from paths import BUILD
from exclusive import exclusive
import hashlib,json,os,shutil,signal,subprocess,time
with exclusive('SIGPIPE hérité OD'):
    out=BUILD/('od-signals-'+str(time.time_ns()));out.mkdir()
    nova=BUILD/'od-cargo/release/od';gnu=out/'oracle'/'od';gnu.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',gnu)
    rows=[]
    for mode in ['default','ignored','blocked']:
        pair=[]
        for name,binary in [('nova',nova),('gnu',gnu)]:
            read,write=os.pipe();os.close(read)
            before=(lambda:signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGPIPE})) if mode=='blocked'else None
            try:p=subprocess.run([binary,'-An','-tx1','-v'],input=bytes(range(256))*16,stdout=write,stderr=subprocess.PIPE,env=dict(os.environ,LC_ALL='C'),restore_signals=mode!='ignored',preexec_fn=before,timeout=10)
            finally:os.close(write)
            pair.append(dict(status=p.returncode,stderr=p.stderr.hex()))
        rows.append(dict(mode=mode,pass_=pair[0]==pair[1],nova=pair[0],gnu=pair[1]))
    report=dict(binary_sha256=hashlib.sha256(nova.read_bytes()).hexdigest(),oracle_sha256=hashlib.sha256(gnu.read_bytes()).hexdigest(),tests=rows,failures=sum(not t['pass_']for t in rows))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(rows),'SIGPIPE ;',report['failures'],'échecs ;',out,flush=True)
    raise SystemExit(bool(report['failures']))
