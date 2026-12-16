"""Build an offline ZIP64 data payload without copying the 3.4 GB source tree."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('source')
parser.add_argument('--legal-dir', help='directory containing README.md, TERMS_OF_USE.md, THIRD_PARTY_LICENSES.md and THIRD_PARTY_LICENSES/')
args = parser.parse_args()
source = Path(args.source)
app = root/'app'
archive = root/'payload.zip'
files = [(source/'data'/'laws.sqlite3', 'data/laws.sqlite3'), (source/'data'/'data-manifest.json','data/data-manifest.json')]
files += [(p, p.relative_to(source).as_posix()) for p in sorted((source/'sources').rglob('*')) if p.is_file()]
files += [(p, p.relative_to(source).as_posix()) for p in (source/'web').iterdir() if p.is_file() and p.name != 'app-icon-source.png']
files += [(app/'config.json','config.json'), (app/'NOTICE.md','NOTICE.md'), (root/'使用说明.txt','使用说明.txt')]
legal_names = ('README.md','NOTICE.md','TERMS_OF_USE.md','PRIVACY.md','DATA_SOURCES.md','THIRD_PARTY_LICENSES.md','SECURITY.md','CHANGELOG.md')
legal_count = 0
if args.legal_dir:
    legal = Path(args.legal_dir)
    for name in legal_names:
        path = legal/name
        if not path.is_file(): raise SystemExit('缺少合规文件：'+str(path))
        files.append((path, 'legal/'+name)); legal_count += 1
    license_dir = legal/'THIRD_PARTY_LICENSES'
    if not license_dir.is_dir(): raise SystemExit('缺少第三方许可目录：'+str(license_dir))
    for path in sorted(license_dir.rglob('*')):
        if path.is_file():
            files.append((path, 'legal/THIRD_PARTY_LICENSES/'+path.relative_to(license_dir).as_posix())); legal_count += 1
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zipped:
    for number, (path, name) in enumerate(files, 1):
        zipped.write(path, name)
        if number % 5000 == 0 or number == 1:
            print(f'Packed {number}/{len(files)} files; ZIP {archive.stat().st_size/1024**2:.0f} MiB', flush=True)
info = {'files':len(files),'legal_files':legal_count,'uncompressed_bytes':sum(p.stat().st_size for p,_ in files),'compressed_bytes':archive.stat().st_size,'database_sha256':hashlib.file_digest((source/'data'/'laws.sqlite3').open('rb'),'sha256').hexdigest()}
(root/'payload-manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print(json.dumps(info),flush=True)
