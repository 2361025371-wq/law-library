from pathlib import Path

root = Path(SPECPATH)
a = Analysis([str(root/'app'/'desktop_entry.py')], pathex=[str(root/'app')],
    binaries=[], datas=[], hiddenimports=[], hookspath=[], hooksconfig={},
    runtime_hooks=[], excludes=['tkinter','numpy','pandas','matplotlib','scipy',
    'PIL','IPython','pytest','setuptools','pip'], noarchive=False)
pyz = PYZ(a.pure)
backend = EXE(pyz, a.scripts, [], exclude_binaries=True, name='law-mcp',
    debug=False, strip=False, upx=False, console=True)
desktop = EXE(pyz, a.scripts, [], exclude_binaries=True, name='law-library',
    debug=False, strip=False, upx=False, console=True)
coll = COLLECT(backend, desktop, a.binaries, a.datas, strip=False, upx=False,
    name='law-library')
