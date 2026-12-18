"""Build on the target OS using only the already published, hash-checked data."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import sysconfig
import tarfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
INSTALLER_URL = 'https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-windows-x64-installer.exe'
INSTALLER_SHA256 = '6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4'
DATABASE_SHA256 = 'cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', required=True, choices=('linux-x64', 'macos-arm64', 'macos-x64'))
    args = parser.parse_args()
    expected = {'linux-x64': ('Linux', 'x86_64'), 'macos-arm64': ('Darwin', 'arm64'), 'macos-x64': ('Darwin', 'x86_64')}
    if (platform.system(), platform.machine()) != expected[args.platform]:
        raise SystemExit('Build must run on the requested OS and architecture')
    output = REPO/'native-output'
    output.mkdir(exist_ok=True)
    scratch = REPO/'native-build'
    scratch.mkdir(exist_ok=True)
    installer = scratch/'published-installer.exe'
    print('Downloading the existing public Windows installer (data source only)', flush=True)
    with urllib.request.urlopen(INSTALLER_URL, timeout=120) as response, installer.open('wb') as stream:
        shutil.copyfileobj(response, stream, 1024*1024)
    if digest(installer) != INSTALLER_SHA256:
        raise ValueError('Published installer SHA-256 mismatch')
    sevenzip = shutil.which('7zz') or shutil.which('7z')
    if not sevenzip:
        raise ValueError('Install sevenzip or p7zip-full first')
    subprocess.run([sevenzip, 'x', str(installer), 'payload.zip', '-r', '-y', '-o'+str(scratch)], check=True)
    payload = scratch/'payload.zip'
    if not payload.is_file():
        raise ValueError('The public installer did not contain payload.zip')
    installer.unlink()
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
        '--distpath', str(scratch/'dist'), '--workpath', str(scratch/'pyi'), str(ROOT/'native.spec')], check=True)
    bundle = scratch/'dist'/'law-library'
    with zipfile.ZipFile(payload) as archive:
        for entry in archive.infolist():
            path = Path(entry.filename)
            if path.is_absolute() or '..' in path.parts or '\\' in entry.filename or ':' in entry.filename:
                raise ValueError('Unsafe payload path: '+entry.filename)
            # Only files already distributed with the public installer are reused.
            if path.parts and path.parts[0] in ('data', 'sources', 'web', 'legal'):
                archive.extract(entry, bundle)
    payload.unlink()
    database = bundle/'data'/'laws.sqlite3'
    if digest(database) != DATABASE_SHA256:
        raise ValueError('Database is different from the existing public release')
    with sqlite3.connect(database.as_uri()+'?mode=ro', uri=True) as connection:
        counts = {table: connection.execute('SELECT count(*) FROM '+table).fetchone()[0]
                  for table in ('sources', 'versions', 'units')}
        assert counts == {'sources': 32383, 'versions': 32343, 'units': 1412062}, counts
        assert connection.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        for relative, checksum in connection.execute('SELECT source_rel,sha256 FROM sources'):
            path = (bundle/'sources'/relative.replace('\\', '/')).resolve()
            if not path.is_relative_to((bundle/'sources').resolve()):
                raise ValueError('Source path is outside the bundle')
            if not path.is_file() or digest(path) != checksum:
                raise ValueError('Missing or changed indexed source: '+relative)
    print('All 32,383 indexed source files match their SHA-256; supplementary notices are retained', flush=True)
    shutil.copy2(ROOT/'app'/'config.json', bundle/'config.json')
    shutil.copytree(ROOT/'app'/'web', bundle/'web', dirs_exist_ok=True)
    for name in ('NOTICE.md', 'TERMS_OF_USE.md', 'PRIVACY.md', 'DATA_SOURCES.md', 'SECURITY.md', 'THIRD_PARTY_LICENSES.md'):
        shutil.copy2(REPO/name, bundle/'legal'/name)
    shutil.copytree(REPO/'THIRD_PARTY_LICENSES', bundle/'legal'/'THIRD_PARTY_LICENSES', dirs_exist_ok=True)
    license_candidates = [Path(sysconfig.get_path('stdlib'))/'LICENSE.txt',
        Path(sys.base_prefix)/'LICENSE.txt', Path(sys.base_prefix)/'LICENSE',
        Path(sys.base_prefix)/'share'/'doc'/'python3.13'/'copyright']
    python_license = next((p for p in license_candidates if p.is_file()), None)
    if python_license is None:
        # Some hosted CPython distributions omit the installed license file.
        version = '.'.join(map(str, sys.version_info[:3]))
        python_license = scratch/'CPYTHON-LICENSE.txt'
        with urllib.request.urlopen('https://raw.githubusercontent.com/python/cpython/v'+version+'/LICENSE', timeout=60) as response:
            python_license.write_bytes(response.read())
        if 'PYTHON SOFTWARE FOUNDATION LICENSE' not in python_license.read_text(encoding='utf-8'):
            raise ValueError('Invalid license from the matching CPython release')
    shutil.copy2(python_license, bundle/'legal'/'THIRD_PARTY_LICENSES'/'NATIVE_PYTHON_LICENSE.txt')
    (bundle/'legal'/'NATIVE_RUNTIME.txt').write_text(
        'Native platform: '+args.platform+'\nPython: '+sys.version+'\nPyInstaller: 6.20.0\n'
        'Build OS: '+platform.platform()+'\n'
        'The historical third-party inventory describes the Windows installer. '
        'This archive contains the native CPython/PyInstaller runtime; it does not contain NSIS or the Windows VC++ runtime.\n', encoding='utf-8')
    for name, option in (('Start.command', ''), ('Stop.command', '--stop')):
        (bundle/name).write_text('#!/bin/sh\ncd -- "$(dirname -- "$0")" || exit 1\nexec ./law-library '+option+'\n', encoding='utf-8')
        (bundle/name).chmod(0o755)
    (bundle/'README-zh.txt').write_text(
        '法律法规库 · '+args.platform+' 完整离线版\n\n'
        '只需下载本系统的一个压缩包，已包含数据库、原件及 Python 运行时。\n'
        '解压到你有写入权限的目录，建议保留至少 6 GiB 空间。\n'
        'macOS：双击 Start.command。Linux：终端运行 ./law-library。\n'
        '若使用终端：cd 到解压目录，再执行 ./law-library。\n'
        '停止：双击 Stop.command，或运行 ./law-library --stop。\n'
        '启动后在默认浏览器打开本机工作台。MCP 配置见生成的 mcp-config.json。\n'
        '移动整个目录后再次启动，重新复制 MCP 配置。\n'
        'macOS 包未进行 Apple Developer ID 签名或公证，系统可能阻止打开；请先核对 SHA-256，按系统提示决定是否允许。\n'
        'Linux 需要 x86_64、glibc 2.35+，例如 Ubuntu 22.04+。不适用于 Alpine/musl。\n'
        'macOS 构建在 macOS 15 验收，较旧系统未验证。\n'
        '本工具为非官方离线快照，法律声明及第三方许可见 legal/。\n', encoding='utf-8')
    subprocess.run([sys.executable, str(ROOT/'test_native.py'), str(bundle),
        str(output/f'law-library-{args.platform}-test-report.json')], check=True)
    shutil.rmtree(bundle/'runtime')
    (bundle/'mcp-config.json').unlink()
    shutil.copy2(ROOT/'app'/'config.json', bundle/'config.json')
    provenance = {'platform': args.platform, 'python': sys.version,
        'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        'dataset_source': INSTALLER_URL, 'installer_sha256': INSTALLER_SHA256,
        'database_sha256': DATABASE_SHA256, 'counts': counts}
    (bundle/'BUILD-INFO.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    archive_path = output/f'law-library-{args.platform}.tar.gz'
    print('Compressing standalone native package', flush=True)
    with tarfile.open(archive_path, 'w:gz', compresslevel=6) as archive:
        archive.add(bundle, arcname='law-library')
    (output/(archive_path.name+'.sha256')).write_text(digest(archive_path)+'  '+archive_path.name+'\n', encoding='ascii')
    print(json.dumps({'archive': str(archive_path), 'bytes': archive_path.stat().st_size, **provenance}), flush=True)


if __name__ == '__main__':
    main()
