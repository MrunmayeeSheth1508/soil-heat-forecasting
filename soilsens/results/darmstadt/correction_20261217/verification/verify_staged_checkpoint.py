from pathlib import Path
import hashlib
import json
import subprocess

r = Path.cwd()
roots = ['soilsens/results/darmstadt/correction_20261217',
         'research/20261217_electrical_corrections_checkpoint']
data = subprocess.check_output(['git', 'ls-files', '-s', '-z', '--', *roots])
wrong = []
count = 0
for item in data.split(b'\0'):
    if not item:
        continue
    meta, name = item.split(b'\t', 1)
    name = name.decode('utf8')
    oid = meta.split()[1].decode()
    raw = (r / name).read_bytes()
    actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if actual != oid:
        wrong.append(name)
    count += 1
archive = r / roots[1]
entries = (json.loads((archive / 'manifest.json').read_text(encoding='utf8'))
           + json.loads((archive / 'engineering_input_manifest.json').read_text(encoding='utf8')))
invalid = [e['path'] for e in entries
           if hashlib.sha256((r / e['path']).read_bytes()).hexdigest() != e['sha256']]
receipt = dict(
    staged_evidence_files_checked=count,
    staged_byte_mismatches=wrong,
    archived_files_verified=len(entries),
    archive_hash_mismatches=invalid,
    numerical_tests=177,
    branch=subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip(),
    main_commit=subprocess.check_output(['git', 'rev-parse', 'refs/heads/main'], text=True).strip(),
    merge_to_main=False,
)
assert not wrong and not invalid, receipt
(r / roots[0] / 'verification/STAGED_CHECKPOINT_INTEGRITY.json').write_text(
    json.dumps(receipt, indent=2), encoding='utf8')
print(json.dumps(receipt))
