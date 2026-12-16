"""Run NSIS with its required unquoted final directory argument."""
import argparse
import os
import json
from pathlib import Path
import shutil
import subprocess

root=Path(__file__).resolve().parent
workspace=root.parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('action',choices=['cleanup-default','install','uninstall'])
args=parser.parse_args()
if args.action=='install':
    exe=next((workspace/'outputs').glob('*安装包.exe'))
    target=root/'验收安装 中文 & 空格'
    assert target.resolve().is_relative_to(root)
    assert not target.exists()
    command='"'+str(exe)+'" /S /TESTMODE /D='+str(target)
    with (root/'install.log').open('wb') as log:
        result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=600)
    assert result.returncode==0,result.returncode
    assert (target/'.test-install').is_file()
    print('Installed successfully to '+str(target),flush=True)
else:
    target=Path(os.environ['LOCALAPPDATA'])/'Programs'/'NationalLaws' if args.action=='cleanup-default' else root/'移动后的法律库 中文 & 空格'
    if args.action=='uninstall':
        assert target.resolve().is_relative_to(root)
    else:
        assert target.resolve()==(Path(os.environ['LOCALAPPDATA'])/'Programs'/'NationalLaws').resolve()
    assert (target/'.test-install').is_file()
    assert (target/'.national-laws-install').read_text(encoding='utf-8').strip()=='2.0.3'
    if args.action=='uninstall':
        sentinel=target/'sources'/'用户新增的验收文件.txt'
        sentinel.write_text('installer-qa-owned-residue',encoding='utf-8')
    exe=target/'Uninstall.exe'
    command='"'+str(exe)+'" /S _?='+str(target)
    result=subprocess.run(command,timeout=180)
    assert result.returncode==0,result.returncode
    exe.unlink(missing_ok=True)
    print('Remaining entries after test uninstall: '+str([p.name for p in target.iterdir()] if target.exists() else []),flush=True)
    if args.action=='uninstall':
        assert sentinel.read_text(encoding='utf-8')=='installer-qa-owned-residue'
        assert not (target/'law-mcp.exe').exists()
        assert not (target/'data'/'laws.sqlite3').exists()
        report_path=workspace/'outputs'/'安装包验收报告.json'
        report=json.loads(report_path.read_text(encoding='utf-8'))
        report['checks'] += ['Silent uninstall removes bundled executables and database','Uninstall preserves a file added after installation']
        report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        assert target.resolve().is_relative_to(root.resolve())
        shutil.rmtree(target)
    if target.exists() and not any(target.iterdir()):
        target.rmdir()
    print('Uninstall test passed',flush=True)
