"""Relecture stricte et réunion de cas indépendants, sans effacer une interruption."""
import argparse,hashlib,json,pathlib,re
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('proofs',nargs='+',type=pathlib.Path)
parser.add_argument('--suite',choices=('formats','pipes'),default='formats')
parser.add_argument('--reuse-completed-prefix',action='store_true',help='Réutiliser uniquement les cas achevés avant un timeout conservé avec fermeture vérifiée')
parser.add_argument('--output',type=pathlib.Path,required=True)
args=parser.parse_args();count={'formats':110,'pipes':7}[args.suite]
profiles={(arch,sector):{} for arch in ('aarch64','x86_64') for sector in (512,4096)}
identities={};sources=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for proof in args.proofs:
    oracles=json.loads((proof/'oracles.json').read_text());assert len(oracles)==count
    for path in sorted(proof.glob('*/results.json')):
        d=json.loads(path.read_text())
        if 'architecture' not in d:continue
        assert d.get('suite','formats')==args.suite
        key=(d['architecture'],d['sector']);folder=path.parent
        serial=(folder/'invite.serial').read_bytes()
        closure_path=proof/'interruption-closure.json'
        closure=json.loads(closure_path.read_text()) if closure_path.exists() else None
        if d['success']:
            assert sha(folder/'invite.serial')==d['serial_sha256']
            assert d['temporary_disks_removed']
            assert d['firmware_before']['bases']==d['firmware_after']['bases']
            assert b'absents=0x0 muets=0x0' in serial
        elif args.reuse_completed_prefix and d.get('error','').startswith('TimeoutError('):
            assert sha(folder/'invite.serial')==d['serial_sha256'] and d['temporary_disks_removed']
            assert d['firmware_before']['bases']==d['firmware_after']['bases']
            assert [t['case']for t in d['tests']]==d['selected_cases'][:len(d['tests'])]
            assert len(d['tests'])<len(d['selected_cases'])
        else:
            assert closure and closure['originals_unchanged'] and closure['temporary_removed']
            c=closure['profiles'][folder.name]
            assert c['results_sha256']==sha(path) and c['serial_sha256']==sha(folder/'invite.serial')
            assert c['reused_cases']==[t['case'] for t in d['tests']]
            assert closure['bases_after']==d['firmware_before']['bases']
        media=proof/('media-'+d['architecture'])/'firmware.json'
        if media.exists():
            fw=json.loads(media.read_text());assert fw['originals_unchanged'] and fw['temporary_removed']
        else:assert closure and closure['originals_unchanged'] and closure['temporary_removed']
        if 'fixture_input_sha256'in d:
            assert d['fixture_input_sha256']==(d['long_input_sha256']if d.get('long_pipe_source')=='single'else d['input_sha256'])
        identity=(d['kernel_sha256'],d['package_sha256'],d['input_sha256'])
        assert identities.setdefault(key,identity)==identity,'Identités différentes entre fragments'
        keys=re.findall(rb'NXFLUX pid=(\d+) fd=([12]) octets=',serial)
        assert len(keys)==len(set(keys)),'Trame agrégée dupliquée'
        selected=d.get('selected_cases',list(range(1,count+1)))
        if d['success']:assert [t['case'] for t in d['tests']]==selected
        for t in d['tests']:
            index=t['case'];assert index not in profiles[key] and 1<=index<=count
            oracle=oracles[index-1]
            assert t['expected']=={k:oracle[k] for k in ('status','stdout','stderr')}
            assert t['pass'] and t['status']==t['expected']['status']
            consumers=[f for f in t['frames'].values() if '1' in f]
            assert consumers==[{'1':t['expected']['stdout'],'2':t['expected']['stderr']}]
            assert all(not f.get('2') for f in t['frames'].values() if '1' not in f),'Erreur producteur'
            for pid,frames in t['frames'].items():
                for fd,h in frames.items():
                    marker=f'NXFLUX pid={pid} fd={fd} octets={len(bytes.fromhex(h))} prefixe={h}'.encode()
                    assert serial.count(marker+b'\r\n')+serial.count(marker+b'\n')==1,'Trame absente ou répétée'
            profiles[key][index]=str(path)
        sources.append(dict(results=str(path),sha256=sha(path),interrupted=not d['success'],failure_reason=d.get('error'),cases=[t['case']for t in d['tests']]))
rows=[]
for (arch,sector),cases in profiles.items():
    assert sorted(cases)==list(range(1,count+1)),(arch,sector,'Couverture incomplète',len(cases))
    rows.append(dict(architecture=arch,sector=sector,executed=len(cases),passed=len(cases),failures=0,distinct_boots=len(set(cases.values()))))
result=dict(state='laboratoire uniquement',suite=args.suite,profiles=rows,sources=sources,producer_stderr_verified=True)
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(rows,indent=2))
