from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
root=here.parents[1]
manifest=json.loads((here/'manifest.json').read_text(encoding='utf8'))
for row in manifest:
 p=root/row['path']
 assert p.is_file(),str(p)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'] or ('canonical_lf_sha256' in row and hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==row['canonical_lf_sha256']),str(p)
for row in json.loads((here/'historical_result_provenance.json').read_text(encoding='utf8')):
 data=(root/row['path']).read_bytes()
 assert hashlib.sha256(data).hexdigest()==row['sha256'] or hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()==row['canonical_lf_sha256'],row['path']
print(f'Verified {len(manifest)} checkpoint files and all inherited historical results.')
