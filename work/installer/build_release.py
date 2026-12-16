"""Rebuild from an existing full law-search project; no downloads required."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,required=True,help='Full project containing data/laws.sqlite3 and sources/')
parser.add_argument('--legal-dir',type=Path,required=True,help='Directory containing README.md, TERMS_OF_USE.md, PRIVACY.md, DATA_SOURCES.md, THIRD_PARTY_LICENSES.md, SECURITY.md, CHANGELOG.md, NOTICE.md and THIRD_PARTY_LICENSES/')
parser.add_argument('--nsis',type=Path,required=True,help='Path to NSIS makensis.exe')
parser.add_argument('--python-license',type=Path,default=Path(sys.prefix)/'LICENSE_PYTHON.txt')
args=parser.parse_args()
workspace=root.parents[1]
(workspace/'outputs').mkdir(exist_ok=True)
def run(command):
    subprocess.run([str(c) for c in command],cwd=workspace,check=True)
run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--distpath',root/'dist','--workpath',root/'pyi-build',root/'法律法规库.spec'])
if not args.python_license.is_file():
    raise SystemExit('Pass --python-license with the license for your Python distribution')
shutil.copy2(args.python_license,root/'dist'/'NationalLaws'/'LICENSE_PYTHON.txt')
run([sys.executable,root/'build_payload.py',args.source.resolve(),'--legal-dir',args.legal_dir.resolve()])
run([sys.executable,root/'make_uninstall_manifest.py'])
script=root/'installer.nsi'
script.write_text(script.read_text(encoding='utf-8-sig'),encoding='utf-8-sig')
run([args.nsis.resolve(),'/V3',script])
print('Installer saved to '+str(workspace/'outputs'))
