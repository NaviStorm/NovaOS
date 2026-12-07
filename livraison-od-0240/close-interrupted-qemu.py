"""Clôture différée de la campagne OD interrompue ; aucune réussite de boot inventée."""
from paths import ROOT,BUILD
from exclusive import exclusive
import hashlib,importlib.util,json,pathlib,subprocess,sys,time
spec=importlib.util.spec_from_file_location('od_qemu_lab',ROOT/'livraison-od-0240/qemu-lab.py')
lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
proof=BUILD/'od-qemu-tcg-4879391f';media=proof/'media-aarch64'
with exclusive('Clôture des seules images OD interrompues'):
    assert not (proof/'interruption-closure.json').exists()
    opened=subprocess.run(['lsof','-Fpn','+D',str(proof)],capture_output=True,text=True)
    assert opened.returncode==1 and not opened.stdout,'Un processus utilise encore cette preuve'
    old=json.loads((BUILD/'docs-1796644802936098000/aarch64/firmware.json').read_text())
    originals=old['originals'];assert all(lab.digest(pathlib.Path(p))==h for p,h in originals.items())
    bank=media/'admission.fd';raw=bank.read_bytes();state=lab.records(raw)
    assert not any(k[0] in (*lab.BASES,'SecureBootEnable','CustomMode','certdb','VendorKeysNv') or k==lab.LIMINE for k in state)
    bases={n:'absente' for n in lab.BASES};assert not lab.verifier_journal(raw,bases,lab.LIMINE)
    profiles={}
    for path in sorted(proof.glob('aarch64-*/results.json')):
        d=json.loads(path.read_text());assert all(t['pass']for t in d['tests'])
        serial=path.parent/'invite.serial'
        if d['success']:assert lab.digest(serial)==d['serial_sha256']
        profiles[path.parent.name]=dict(results_sha256=lab.digest(path),serial_sha256=lab.digest(serial),reused_cases=[t['case']for t in d['tests']],normal_shutdown_recorded=d['success'])
    paths=[media/'admission.fd',media/'boot.iso',media/'kernel-historique.elf']+[proof/'aarch64-4096'/n for n in ('disque.vmdk','identites.p9','autorite.raw')]
    removed={str(p.relative_to(proof)):dict(sha256=lab.digest(p),bytes=p.stat().st_size)for p in paths}
    report=dict(observed_ns=time.time_ns(),reason='Pause explicite, inspection finale différée ; aucun boot normal ajouté',originals=originals,originals_unchanged=True,bases_after=bases,bank_sha256=lab.digest(bank),profiles=profiles,removed=removed,temporary_removed=False)
    lab.save(proof/'interruption-closure.json',report)
    for p in paths:p.unlink()
    report['temporary_removed']=all(not p.exists()for p in paths);assert report['temporary_removed']
    lab.save(proof/'interruption-closure.json',report)
print('106 cas interrompus conservés ; firmware relu ; seules images temporaires OD retirées',flush=True)
