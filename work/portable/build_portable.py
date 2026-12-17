"""Build macOS/Linux portable Python packages from the local anonymized data snapshot."""
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
APP = REPO/'work/installer/app'
SOURCE = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
STAGE = OUT/'stage'
OUT.mkdir(parents=True, exist_ok=True)
if STAGE.exists():
    raise SystemExit('stage already exists: '+str(STAGE))
STAGE.mkdir()


def cp(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)

# Code and web UI (skip tests and caches).
for src in sorted(APP.rglob('*')):
    rel = src.relative_to(APP)
    if rel.parts[0] in ('tests','__pycache__') or src.suffix == '.pyc':
        continue
    if src.is_file():
        cp(src, STAGE/'app'/rel)

# Portable launchers.
for name in ('start-web.sh','stop-web.sh','generate-mcp-config.sh'):
    cp(HERE/name, STAGE/name)

# Concise legal docs bundled unchanged.
for name in ('NOTICE.md','TERMS_OF_USE.md','PRIVACY.md','DATA_SOURCES.md','SECURITY.md','THIRD_PARTY_LICENSES.md','CHANGELOG.md'):
    cp(REPO/name, STAGE/'legal'/name)
for src in sorted((REPO/'THIRD_PARTY_LICENSES').rglob('*')):
    if src.is_file():
        cp(src, STAGE/'legal'/'THIRD_PARTY_LICENSES'/src.relative_to(REPO/'THIRD_PARTY_LICENSES'))

# Data snapshot and source files.
cp(SOURCE/'data/data-manifest.json', STAGE/'data/data-manifest.json')
cp(SOURCE/'data/laws.sqlite3', STAGE/'data/laws.sqlite3')
count = 0
for src in sorted((SOURCE/'sources').rglob('*')):
    if src.is_file():
        cp(src, STAGE/'sources'/src.relative_to(SOURCE/'sources')); count += 1


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8*1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


cp(HERE/'README.portable.txt', STAGE/'README.txt')
archive = OUT/'law-library-1.0.0-macos-linux-portable.tar.gz'
print('packing', archive.name, flush=True)
with tarfile.open(archive,'w:gz',compresslevel=1) as tar:
    for path in sorted(STAGE.rglob('*')):
        if path.is_file():
            tar.add(path,arcname=path.relative_to(STAGE).as_posix(),recursive=False)
archives=[{'name':archive.name,'size':archive.stat().st_size,'sha256':sha(archive)}]
print(json.dumps(archives[0]), flush=True)
(OUT/'SHA256SUMS.txt').write_text(''.join(f"{a['sha256']}  {a['name']}\n" for a in archives), encoding='utf-8')
(OUT/'portable-build.json').write_text(json.dumps({'source':str(SOURCE),'files':count,'archives':archives},indent=2),encoding='utf-8')
print('DONE',flush=True)
