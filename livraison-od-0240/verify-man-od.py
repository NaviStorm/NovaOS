"""Rendu des manuels originaux : contrôle documentaire, sans comparaison GNU."""
from paths import ROOT,BUILD
import hashlib,json,re,subprocess,time
out=BUILD/('od-man-'+str(time.time_ns()));out.mkdir()
rows=[]
for lang in ('fr','en'):
    source=ROOT/'livraison-od-0240'/f'man-od.{lang}.1'
    result=subprocess.run(['mandoc','-Tutf8',source],capture_output=True,check=True)
    assert not result.stderr
    plain=result.stdout.decode()
    while '\b' in plain:plain=re.sub('.\x08','',plain)
    assert all(value in plain for value in ('NovaOS 0.24.0','MIT','--traditional','--endian','--strings','--help','--version'))
    (out/(lang+'.rendered')).write_bytes(result.stdout)
    rows.append(dict(language=lang,status=result.returncode,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rendered_sha256=hashlib.sha256(result.stdout).hexdigest(),passed=True))
(out/'results.json').write_text(json.dumps(dict(tests=rows,failures=0),indent=2)+'\n')
print(out)
