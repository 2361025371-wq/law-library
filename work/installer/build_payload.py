"""Build an offline ZIP64 data payload without copying the 3.4 GB source tree."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

root = Path(__file__).resolve().parent
source = Path(sys.argv[1])
app = root/'app'
archive = root/'payload.zip'
files = [(source/'data'/'laws.sqlite3', 'data/laws.sqlite3'), (source/'data'/'data-manifest.json','data/data-manifest.json')]
files += [(p, p.relative_to(source).as_posix()) for p in sorted((source/'sources').rglob('*')) if p.is_file()]
files += [(p, p.relative_to(source).as_posix()) for p in (source/'web').iterdir() if p.is_file() and p.name != 'app-icon-source.png']
files += [(app/'config.json','config.json'), (app/'NOTICE.md','NOTICE.md'), (root/'使用说明.txt','使用说明.txt')]
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zipped:
    for number, (path, name) in enumerate(files, 1):
        zipped.write(path, name)
        if number % 5000 == 0 or number == 1:
            print(f'Packed {number}/{len(files)} files; ZIP {archive.stat().st_size/1024**2:.0f} MiB', flush=True)
info = {'files':len(files),'uncompressed_bytes':sum(p.stat().st_size for p,_ in files),'compressed_bytes':archive.stat().st_size,'database_sha256':hashlib.file_digest((source/'data'/'laws.sqlite3').open('rb'),'sha256').hexdigest()}
(root/'payload-manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print(json.dumps(info),flush=True)
