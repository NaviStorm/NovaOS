"""Tests permanents OD indépendants des défauts de l'oracle ; comparaison E/S stricte."""
from paths import BUILD, ROOT
from exclusive import exclusive
import hashlib,json,os,pathlib,subprocess,time,shutil

with exclusive('Régressions E/S OD et descripteurs hérités'):
    out=BUILD/('od-regressions-'+str(time.time_ns()));out.mkdir()
    nova=BUILD/'od-cargo/release/od';gnu=out/'oracle'/'od';gnu.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',gnu)
    data=bytes(range(256))*128;source=out/'input';source.write_bytes(data)
    env=dict(os.environ,LC_ALL='C');rows=[]
    # La sortie sûre est dérivée des octets fictifs, jamais du tampon fautif GNU.
    p=subprocess.run([nova,'-An','-tx1','-v','-j1',out,source],capture_output=True,env=env,timeout=10)
    decoded=bytes.fromhex(p.stdout.decode('ascii'))
    rows.append(dict(name='read-error-continues-with-initialized-input',pass_=p.returncode==1 and decoded==data and b'Is a directory' in p.stderr,status=p.returncode,output_sha256=hashlib.sha256(p.stdout).hexdigest()))
    p=subprocess.run([nova,'-An','-S0','-N1'],input=b'abc\0',capture_output=True,env=env,timeout=2)
    rows.append(dict(name='zero-minimum-strings-finite-limit',pass_=p.returncode==0 and p.stdout==b'a\n' and not p.stderr,status=p.returncode,stdout=p.stdout.hex()))
    # Fichiers standard fermés AVANT exec, sans changement de la machine.
    for mask in range(1,8):
        for args in [[],['-N0'],['--help'],['--version'],['--bad-option'],[str(source)],[str(source),'-'],['-',str(source)],['-N0',str(source)],['-j1'],['-An','-tx1','-N7'],['-','-']]:
            results=[]
            for binary in [nova,gnu]:
                p=subprocess.run(['od',*args],executable=binary,input=b'abc',capture_output=True,env=env,preexec_fn=lambda mask=mask:[os.close(fd) for fd in range(3) if mask & (1<<fd)],timeout=10)
                results.append(dict(status=p.returncode,stdout=p.stdout.hex(),stderr=p.stderr.hex()))
            # L'identité et les textes documentaires sont originaux ; seules erreurs/statuts
            # de sortie sont comparables sur ces deux consultations.
            if args in [['--help'],['--version']]:
                ok=results[0]['status']==results[1]['status'] and (not mask & 2 or results[0]['stderr']==results[1]['stderr'])
            else:ok=results[0]==results[1]
            row=dict(name='closed-descriptor',closed_mask=mask,args=args,pass_=ok,nova=results[0],gnu=results[1])
            if mask in [1,5] and args==['-',str(source)]:
                rendered=bytes.fromhex(results[0]['stdout']).decode('ascii').splitlines()
                decoded=b''.join(int(word,8).to_bytes(2,'little') for line in rendered for word in line.split()[1:])
                safe=results[0]['status']==1 and decoded==data
                row.update(known_gnu_defect='uninitialized-buffer-after-read-error',nova_safety_pass=safe)
                assert safe,'OD ne restitue pas intégralement les octets initialisés après erreur'
            rows.append(row)
    report=dict(binary_sha256=hashlib.sha256(nova.read_bytes()).hexdigest(),oracle_sha256=hashlib.sha256(gnu.read_bytes()).hexdigest(),tests=rows,failures=sum(not x['pass_'] for x in rows))
    report['known_divergences']=sum(not x['pass_'] and 'known_gnu_defect' in x for x in rows)
    report['unexpected_failures']=report['failures']-report['known_divergences']
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(rows),'régressions ;',report['failures'],'échecs ;',out,flush=True)
    raise SystemExit(bool(report['failures']))
